#!/bin/bash
# Puts a new Telegram token into .env and restarts the bot. The token is typed or pasted here and shown nowhere.
#   On the server: sudo anahtar-yenile      (setup-server.sh links that name to this file)
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Başına sudo yaz."; exit 1; }
cd "$(dirname "$(readlink -f "$0")")/.."
no() {                             # whoever pasted BotFather's whole message: the rest must not end up in the shell
  while read -rs -t 0.3 _; do :; done
  echo "$1 Hiçbir şey değişmedi."
  exit 1
}
echo "BotFather'ın verdiği yeni anahtarı yapıştır ve Enter'a bas. Yazarken ekranda görünmez, bu normal."
read -rs token; echo
token=$(printf %s "$token" | tr -d '[:space:]')
[[ "$token" =~ ^[0-9]{6,12}:[A-Za-z0-9_-]{30,}$ ]] || no "Bu bir Telegram anahtarına benzemiyor. Yalnız anahtarı kopyalayıp komutu yeniden çalıştır."
ask() { printf 'url = "https://api.telegram.org/bot%s/%s"\n' "$token" "$1" | curl -fsS -m 20 -K - "${@:2}" 2>/dev/null; }
who=$(ask getMe | grep -o '"username":"[^"]*"' | cut -d'"' -f4) || true
[ -n "$who" ] || no "Telegram bu anahtarı kabul etmedi. Yeniden kopyalayıp dene."
want=$(sed -n 's/^TELEGRAM_BOT_USERNAME=//p' .env | tr -d '@\r' | tail -1)
[ -z "$want" ] || [ "${want,,}" = "${who,,}" ] || no "Bu anahtar @$who botunun, senin botun @$want."
umask 077
new=$(mktemp .env.XXXXXX)
trap 'rm -f "$new"' EXIT           # interrupted half-way: no copy of the secrets stays behind
{ grep -v '^TELEGRAM_TOKEN=' .env || true; printf 'TELEGRAM_TOKEN=%s\n' "$token"; } > "$new"
chown --reference=.env "$new"; chmod 600 "$new"; mv "$new" .env
docker compose up -d --force-recreate 2>&1 | tail -1
chat=$(sed -n 's/^ALARM_CHAT_ID=//p' .env | tail -1)
[ -n "${SESSIZ:-}" ] || [ -z "$chat" ] || ask sendMessage -o /dev/null --data-urlencode "chat_id=$chat" --data-urlencode "text=✅ Yeni anahtar takıldı, bot çalışıyor." || true
echo "Tamam: @$who yeni anahtarla çalışıyor."
