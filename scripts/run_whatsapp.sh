#!/usr/bin/env bash
# Starts the WhatsApp side of Pesha on this machine: GoWA (a WhatsApp Web client, in Docker) and the bot
# (scripts/whatsapp_bot.py). GoWA is unofficial: WhatsApp may ban a number that uses it, so use a spare number.
#
# First run creates .gowa.env (git-ignored) with a random GoWA login and webhook secret. Then open
# http://localhost:3010 (GOWA_PORT), sign in with GOWA_BASIC_AUTH from .gowa.env, add a device and scan its QR code with the
# spare phone (WhatsApp > Linked devices). Stop with: docker stop pesha-gowa, and Ctrl-C for the bot.
#
# PESHA_URL (default http://localhost:7860) is the Pesha service the bot asks; PUBLIC_URL is the address put in
# slip links (default PESHA_URL; set it to the deployed site so links work on phones).
set -euo pipefail
cd "$(dirname "$0")/.."

IMAGE="aldinokemal2104/go-whatsapp-web-multidevice:latest"
BOT_PORT="${BOT_PORT:-8765}"
GOWA_PORT="${GOWA_PORT:-3010}"

if [[ ! -f .gowa.env ]]; then
  umask 077
  {
    echo "GOWA_BASIC_AUTH=pesha:$(openssl rand -hex 12)"
    echo "GOWA_WEBHOOK_SECRET=$(openssl rand -hex 24)"
  } > .gowa.env
  echo "created .gowa.env (git-ignored)"
fi
set -a; source .gowa.env; set +a

if ! docker ps --format '{{.Names}}' | grep -qx pesha-gowa; then
  docker rm -f pesha-gowa >/dev/null 2>&1 || true
  docker run -d --name pesha-gowa --restart unless-stopped -p "127.0.0.1:${GOWA_PORT}:3000" \
    -v pesha-gowa-storages:/app/storages \
    -e APP_BASIC_AUTH="$GOWA_BASIC_AUTH" \
    -e WHATSAPP_WEBHOOK="http://host.docker.internal:${BOT_PORT}/webhook" \
    -e WHATSAPP_WEBHOOK_SECRET="$GOWA_WEBHOOK_SECRET" \
    -e WHATSAPP_WEBHOOK_EVENTS=message \
    -e WHATSAPP_AUTO_REJECT_CALL=true \
    "$IMAGE" rest >/dev/null
  echo "GoWA started on http://localhost:${GOWA_PORT} (sign in with GOWA_BASIC_AUTH from .gowa.env, then scan the QR code)"
fi

export GOWA_URL="${GOWA_URL:-http://localhost:${GOWA_PORT}}" BOT_PORT
exec "${PY:-.venv/bin/python}" scripts/whatsapp_bot.py
