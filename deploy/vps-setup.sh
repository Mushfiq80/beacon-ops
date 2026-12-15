#!/usr/bin/env bash
# One-time preparation of the VPS for Beacon Ops. After this, every `git push` to main deploys automatically
# (.github/workflows/deploy.yml builds the images on GitHub; the VPS only pulls them).
#
#   sudo bash deploy/vps-setup.sh beacon.latelightlabs.com you@example.com
#
# Safe on a server that already runs other sites: it only adds one nginx site file and uses
# 127.0.0.1 ports 3100/8100/8101 (change WEB_PORT/API_PORT/MCP_PORT in .env if taken).
set -euo pipefail
DOMAIN="${1:-beacon.latelightlabs.com}"
EMAIL="${2:-}"
cd "$(dirname "$0")/.."
[ "$(pwd)" = "/opt/beacon-ops" ] || echo "!! Note: CI/CD deploys to /opt/beacon-ops. Clone the repo there."

command -v docker >/dev/null || curl -fsSL https://get.docker.com | sh
docker compose version >/dev/null

# 1) .env with random keys (secrets stay on the server, never in git)
if [ ! -f .env ]; then
  cp .env.example .env
  sed -i "s#^DOMAIN=.*#DOMAIN=${DOMAIN}#" .env
  sed -i "s#^CORS_ORIGINS=.*#CORS_ORIGINS=https://${DOMAIN},http://localhost:3000#" .env
  sed -i "s#^ADMIN_API_KEY=.*#ADMIN_API_KEY=$(openssl rand -hex 24)#" .env
  sed -i "s#^MCP_TOKEN=.*#MCP_TOKEN=$(openssl rand -hex 24)#" .env
  chmod 600 .env
  echo ">> .env created with random keys."
  echo ">> Now: nano .env  -> put the Supabase 'Session pooler' URI in DATABASE_URL, then run this script again."
  exit 0
fi
grep -q "<project-ref>" .env && { echo "!! DATABASE_URL in .env is still the template. Edit it first: nano .env"; exit 1; }
set -a; . ./.env; set +a

# 2) ports must be free (or already ours)
for p in "${WEB_PORT:-3100}" "${API_PORT:-8100}" "${MCP_PORT:-8101}"; do
  if ss -ltn "( sport = :$p )" | grep -q LISTEN && ! docker compose ps --format '{{.Ports}}' 2>/dev/null | grep -q ":$p->"; then
    echo "!! Port $p is used by another program. Change WEB_PORT/API_PORT/MCP_PORT in .env."; exit 1
  fi
done

# 3) nginx site (only this file is added; other sites are untouched)
CONF=/etc/nginx/sites-available/beacon
sed -e "s#server_name DOMAIN;#server_name ${DOMAIN};#" -e "s#Bearer MCP_TOKEN#Bearer ${MCP_TOKEN}#" \
    -e "s#127.0.0.1:MCP_PORT#127.0.0.1:${MCP_PORT:-8101}#" -e "s#127.0.0.1:API_PORT#127.0.0.1:${API_PORT:-8100}#" \
    -e "s#127.0.0.1:WEB_PORT#127.0.0.1:${WEB_PORT:-3100}#" deploy/nginx-beacon.conf > "$CONF"
ln -sf "$CONF" /etc/nginx/sites-enabled/beacon
nginx -t && systemctl reload nginx
echo ">> nginx site for ${DOMAIN} installed."

# 4) HTTPS certificate, only once DNS points at this server
MYIP=$(curl -fsS -4 https://api.ipify.org || hostname -I | awk '{print $1}')
DNSIP=$(getent ahostsv4 "$DOMAIN" | awk 'NR==1{print $1}')
if [ "$DNSIP" = "$MYIP" ]; then
  command -v certbot >/dev/null || (apt-get update && apt-get install -y certbot python3-certbot-nginx)
  if [ -n "$EMAIL" ]; then certbot --nginx -d "$DOMAIN" --non-interactive --agree-tos -m "$EMAIL" --redirect
  else certbot --nginx -d "$DOMAIN" --redirect; fi
else
  echo ">> DNS for ${DOMAIN} points to '${DNSIP:-nothing}', not ${MYIP}. Skipping HTTPS for now; run this script again after DNS is set."
fi

echo ">> Server ready. Deploy by pushing to main, or GitHub -> Actions -> 'Test, build and deploy' -> Run workflow."
