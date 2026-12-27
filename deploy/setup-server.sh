#!/usr/bin/env bash
# One-time setup of a fresh Ubuntu 24.04 server (Hetzner, or Oracle's free one: docs/ORACLE.md).
#
#   ssh root@SERVER_IP
#   curl -fsSLO https://raw.githubusercontent.com/OzgurAltinisik/crypto-trading-bot/main/deploy/setup-server.sh
#   less setup-server.sh            # read it first
#   bash setup-server.sh
#
# Installs Docker (official apt repo), enables the firewall (SSH, 80, 443; on Oracle its own rules stay),
# adds 2 GB swap, clones the repo to /opt/cryptobot, creates .env, a daily
# database backup and a watch that reports a stopped bot. Safe to run again.
set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/OzgurAltinisik/crypto-trading-bot.git}"
BRANCH="${BRANCH:-main}"
APP_DIR="${APP_DIR:-/opt/cryptobot}"
ORACLE=""
if grep -qi oraclecloud /sys/class/dmi/id/chassis_asset_tag 2>/dev/null; then ORACLE=1; fi

if [ "$(id -u)" -ne 0 ]; then
  echo "root olarak çalıştır: sudo bash $0" >&2
  exit 1
fi

echo "==> Sistem güncelleniyor"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get upgrade -yq
apt-get install -yq ca-certificates curl git unattended-upgrades sqlite3

echo "==> Docker kuruluyor"
if ! command -v docker >/dev/null; then
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  chmod a+r /etc/apt/keyrings/docker.asc
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
    > /etc/apt/sources.list.d/docker.list
  apt-get update -q
  apt-get install -yq docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi
systemctl enable --now docker

if [ -n "$ORACLE" ]; then
  # Oracle advises against ufw on its Ubuntu images: the machine may not boot again. Its own rules already let in SSH only.
  echo "==> Güvenlik duvarı: Oracle'ın kendi kuralları kalıyor (yalnız SSH açık)"
else
  echo "==> Güvenlik duvarı: SSH, 80, 443"
  apt-get install -yq ufw
  ufw allow OpenSSH
  ufw allow 80/tcp
  ufw allow 443/tcp
  ufw allow 443/udp
  ufw --force enable
fi

echo "==> Swap (küçük sunucuda arayüz derlemesi için)"
if ! swapon --show | grep -q .; then
  fallocate -l 2G /swapfile
  chmod 600 /swapfile
  mkswap /swapfile
  swapon /swapfile
  echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

echo "==> Kod: $REPO_URL ($BRANCH) -> $APP_DIR"
if [ ! -d "$APP_DIR/.git" ]; then
  git clone --branch "$BRANCH" "$REPO_URL" "$APP_DIR"
fi
cd "$APP_DIR"
mkdir -p data/backups
chown -R -h 1000:1000 data         # the container runs as uid 1000
# Oracle's Ubuntu has an unused account with that number; nobody should be able to log in as the bot
if [ "$(id -u opc 2>/dev/null)" = 1000 ] && [ "${SUDO_USER:-}" != opc ]; then usermod --expiredate 1 opc; fi

if [ ! -f .env ]; then
  cp .env.example .env
  chmod 600 .env
  echo "    .env oluşturuldu (site herkese açık; davet linki istersen DASHBOARD_KEY doldur)"
fi

echo "==> Günlük veritabanı yedeği (03:15) ve nöbetçi (5 dakikada bir, .env'de ALARM_CHAT_ID varsa)"
chmod +x deploy/*.sh
ln -sf "$APP_DIR/deploy/renew-token.sh" /usr/local/bin/anahtar-yenile
cat > /etc/cron.d/cryptobot-watch <<EOF
*/5 * * * * root $APP_DIR/deploy/watch.sh >> /var/log/cryptobot-watch.log 2>&1
EOF
cat > /etc/cron.d/cryptobot-backup <<EOF
15 3 * * * root $APP_DIR/deploy/backup.sh >> /var/log/cryptobot-backup.log 2>&1
EOF

IP=$(curl -fsS https://api.ipify.org || hostname -I | awk '{print $1}')
cat <<EOF

Kurulum tamam. Kalan adımlar:

  1. nano $APP_DIR/.env
       TELEGRAM_TOKEN=...  TELEGRAM_BOT_USERNAME=...

       Site Vercel'deyse (docs/ORACLE.md):
         SITE_URL=...  SITE_KEY=...
         COMPOSE_FILE=docker-compose.vercel.yml

       Site bu sunucudaysa (docs/KURULUM.md):
         DOMAIN=$IP.sslip.io                  (ya da kendi domainin)
         PUBLIC_URL=https://<DOMAIN>
         SMTP_* ve MAIL_FROM                  (e-posta bildirimleri)

  2. cd $APP_DIR && docker compose up -d --build

EOF
