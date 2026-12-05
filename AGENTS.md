# claude-commander: notes for agents

See README.md for what it does.

- 2026-12-05: Jeff's instance runs on innoflow1 (this laptop) behind telegram-bot-router
  (`~/Documents/repo/telegram-bot-router`), on @FlameAI_bot shared with other bots: `/switchbot`
  picks Claude Commander. Started by `run-routed.sh` (systemd user unit
  `claude-commander-routed`, file in `systemd/`): token gopass `telegram-flameai-bot`, router
  secret gopass `telegram-flameai-router-secret`, port 8782, `USE_SUBSCRIPTION=true` (Jeff's
  Claude login, no API key). With `ROUTED_PORT` set it takes updates from the router instead of
  polling; `routed.py` is a copy of the router's.
- httpx logging is kept at WARNING: its INFO lines carry the bot token in the URL.
- On every start with no projects registered it sends the onboarding message with scan buttons.
