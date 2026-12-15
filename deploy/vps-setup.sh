#!/usr/bin/env bash
# One-shot setup of the whole Beacon Ops platform on a VPS that already runs nginx for other sites.
# Usage (from the repo root):  sudo bash deploy/vps-setup.sh beacon.excapscpsc.com you@example.com
set -euo pipefail
DOMAIN="${1:-beacon.excapscpsc.com}"
EMAIL="${2:-}"
cd "$(dirname "$0")/.."

command -v docker >/dev/null || curl -fsSL https://get.docker.com | sh
docker compose version >/dev/null

if [ ! -f .env ]; then
  cp .env.example .env
  sed -i "s#^DOMAIN=.*#DOMAIN=${DOMAIN}#" .env
  sed -i "s#^CORS_ORIGINS=.*#CORS_ORIGINS=https://${DOMAIN},http://localhost:3000#" .env
  sed -i "s#^ADMIN_API_KEY=.*#ADMIN_API_KEY=$(openssl rand -hex 24)#" .env
  sed -i "s#^MCP_TOKEN=.*#MCP_TOKEN=$(openssl rand -hex 24)#" .env
  echo ">> .env created with random keys. Put your Supabase Session-pooler URI in DATABASE_URL (nano .env), then run this script again."
  exit 0
fi
grep -q "<project-ref>" .env && { echo "!! DATABASE_URL in .env is still the template. Edit it first (nano .env)."; exit 1; }
set -a; . ./.env; set +a

for p in "${WEB_PORT:-3100}" "${API_PORT:-8100}" "${MCP_PORT:-8101}"; do
  if ss -ltn "( sport = :$p )" | grep -q LISTEN && ! docker compose ps --format '{{.Ports}}' | grep -q ":$p->"; then
    echo "!! Port $p is already used by another program. Change WEB_PORT/API_PORT/MCP_PORT in .env."; exit 1
  fi
done

docker compose up -d --build api worker mcp web

CONF=/etc/nginx/sites-available/beacon
sed -e "s#server_name DOMAIN;#server_name ${DOMAIN};#" -e "s#Bearer MCP_TOKEN#Bearer ${MCP_TOKEN}#" \
    -e "s#127.0.0.1:MCP_PORT#127.0.0.1:${MCP_PORT:-8101}#" -e "s#127.0.0.1:API_PORT#127.0.0.1:${API_PORT:-8100}#" \
    -e "s#127.0.0.1:WEB_PORT#127.0.0.1:${WEB_PORT:-3100}#" deploy/nginx-beacon.conf > "$CONF"
ln -sf "$CONF" /etc/nginx/sites-enabled/beacon
nginx -t && systemctl reload nginx

command -v certbot >/dev/null || (apt-get update && apt-get install -y certbot python3-certbot-nginx)
if [ -n "$EMAIL" ]; then
  certbot --nginx -d "$DOMAIN" --non-interactive --agree-tos -m "$EMAIL" --redirect
else
  certbot --nginx -d "$DOMAIN" --redirect
fi

sleep 5
curl -fsS "https://${DOMAIN}/health" && echo
echo ">> Beacon Ops is live:  https://${DOMAIN}   (API docs: https://${DOMAIN}/v1/docs)"
echo ">> First scan of 64 districts:  docker compose logs -f worker"
