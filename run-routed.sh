#!/usr/bin/env bash
# Run Claude Commander behind telegram-bot-router (@FlameAI_bot, /switchbot), on innoflow1.
# Secrets come from gopass, never from a file in this folder.
set -euo pipefail
cd "$(dirname "$0")"
GOPASS="${GOPASS:-$HOME/go/bin/gopass}"
# After a reboot the GPG key stays locked until Jeff unlocks it: wait, instead of starting with an
# empty token (export X="$(...)" does not stop on a failed gopass, even with set -e).
# Checked without gopass itself, which could pop up a passphrase dialog.
said=
until gpg-key-cached; do   # ~/.local/bin, from telegram-bot-router/bin; never prompts
  [[ -n "$said" ]] || { echo "waiting for gopass: GPG key locked"; said=1; }
  sleep 20
done
export TELEGRAM_BOT_TOKEN="$("$GOPASS" show -o "${TOKEN_ENTRY:-telegram-flameai-bot}")"
export ROUTER_SECRET="$("$GOPASS" show -o "${SECRET_ENTRY:-telegram-flameai-router-secret}")"
export ROUTED_PORT="${ROUTED_PORT:-8782}"
export ADMIN_CHAT_ID="${ADMIN_CHAT_ID:-111799408}"
export USE_SUBSCRIPTION="${USE_SUBSCRIPTION:-true}"   # Jeff's Claude login, not an API key
exec uv run python bot.py
