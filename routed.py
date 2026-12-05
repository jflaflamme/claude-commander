"""Run a python-telegram-bot Application behind telegram-bot-router instead of polling Telegram.

Canonical copy: telegram-bot-router/routed.py. Each routed bot keeps a copy next to its bot.py
(like tg_format.py), so it has no dependency beyond python-telegram-bot and the standard library.

    app = Application.builder().token(token).updater(None).build()
    ... add handlers ...
    routed.run(app, port=8781, secret=os.environ["ROUTER_SECRET"], commands=[("new", "Start an idea"), ...])

The router POSTs each Telegram update as JSON to http://127.0.0.1:<port>/update and reads the
bot's command list from GET /commands, both with the header X-Router-Secret. Requests without
the right secret are refused even though the server only listens on 127.0.0.1: a local address
proves nothing about who is calling.
"""

from __future__ import annotations

import asyncio
import hmac
import json
import logging
import signal
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from telegram import Update
from telegram.ext import Application

log = logging.getLogger("routed")
MAX_BODY = 5 * 1024 * 1024


def run(app: Application, *, port: int, secret: str, commands: list[tuple[str, str]],
        host: str = "127.0.0.1") -> None:
    if not secret:
        raise SystemExit("ROUTER_SECRET is empty: refusing to accept updates without it")
    asyncio.run(_serve(app, host, port, secret, commands))


async def _serve(app: Application, host: str, port: int, secret: str, commands: list[tuple[str, str]]) -> None:
    loop = asyncio.get_running_loop()
    menu = json.dumps([{"command": c, "description": d[:256]} for c, d in commands]).encode()

    class Handler(BaseHTTPRequestHandler):
        def _authorised(self) -> bool:
            if hmac.compare_digest(self.headers.get("X-Router-Secret", ""), secret):
                return True
            self.send_response(403)
            self.end_headers()
            return False

        def _reply(self, code: int, body: bytes = b"") -> None:
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if not self._authorised():
                return
            self._reply(200, menu) if self.path == "/commands" else self._reply(404)

        def do_POST(self) -> None:
            if not self._authorised():
                return
            size = int(self.headers.get("Content-Length") or 0)
            if self.path != "/update" or not 0 < size <= MAX_BODY:
                return self._reply(400)
            try:
                update = Update.de_json(json.loads(self.rfile.read(size)), app.bot)
            except Exception as e:
                log.warning("bad update: %s", e)
                return self._reply(400)
            asyncio.run_coroutine_threadsafe(app.update_queue.put(update), loop).result(timeout=10)
            self._reply(200, b"{}")

        def log_message(self, *args) -> None:   # no access log per update
            pass

    server = ThreadingHTTPServer((host, port), Handler)
    stop = asyncio.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop.set)
    await app.initialize()
    if app.post_init:
        await app.post_init(app)
    await app.start()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    log.info("taking routed updates on %s:%s", host, port)
    try:
        await stop.wait()
    finally:
        server.shutdown()
        await app.stop()
        if app.post_stop:
            await app.post_stop(app)
        await app.shutdown()
        if app.post_shutdown:
            await app.post_shutdown(app)
