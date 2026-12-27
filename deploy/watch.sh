#!/usr/bin/env bash
# Runs every 5 minutes from cron (see setup-server.sh): when the bot has stopped it says so on Telegram and restarts it once, and it
# says when the bot is back. Needs ALARM_CHAT_ID in .env; without it nothing happens.
# When the whole machine is gone nobody can tell from here, so .github/workflows/watch.yml looks from outside.
set -uo pipefail
cd "$(dirname "$0")/.."
exec 9> /run/lock/cryptobot-watch && flock -n 9 || exit 0

LATE="${LATE:-600}"                # seconds without a sign of life; the engine gives one every minute
AGAIN=43200                        # say it again after 12 hours
STATE=/var/lib/cryptobot/alarm     # when the open alarm began. Not in data/: the bot's user can write there, and this runs as root
mkdir -p /var/lib/cryptobot

value() { sed -n "s/^$1=//p" .env | tail -1; }
[ -n "$(value ALARM_CHAT_ID)" ] || exit 0
say() {                            # the token goes in through stdin, so that it does not show in the list of processes
  printf 'url = "https://api.telegram.org/bot%s/sendMessage"\n' "$(value TELEGRAM_TOKEN)" |
    curl -fsS -m 20 -o /dev/null -K - --data-urlencode "chat_id=$(value ALARM_CHAT_ID)" --data-urlencode "text=$1"
}

read -r up _ < /proc/uptime
[ "${up%.*}" -gt "$LATE" ] || exit 0          # just switched on: give the bot time to start

now=$(date +%s)
# everything that can hang gets a time limit: a watcher that waits forever tells nobody
beat=$(timeout -k 5 20 setpriv --reuid=1000 --regid=1000 --clear-groups --no-new-privs \
  sqlite3 -readonly -cmd ".timeout 5000" data/bot.db "select value from meta where key='engine_heartbeat'" 2>/dev/null | head -c 64)
age=""
if [[ "$beat" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:]{8}[+]00:00$ ]] && at=$(date -d "$beat" +%s 2>/dev/null); then
  age=$(( now - at ))
fi
stopped=""                         # no sign of life, one that cannot be read and one from the future all mean the same
if [ -z "$age" ] || [ "$age" -lt -300 ]; then
  stopped="Botun yaşam işareti okunamıyor."
elif [ "$age" -gt "$LATE" ]; then
  stopped="Bot $(( age / 60 )) dakikadır çalışmıyor."
fi
full=$(df --output=pcent . | tail -1 | tr -dc 0-9)

problem="$stopped"
[ -z "$problem" ] && [ "${full:-0}" -ge 90 ] && problem="Sunucunun diski %$full dolu."

if [ -z "$problem" ]; then
  [ -f "$STATE" ] && say "✅ Bot yeniden çalışıyor, sorun düzeldi." && rm -f "$STATE"
  exit 0
fi
if [ -f "$STATE" ]; then
  [ $(( now - $(stat -c %Y "$STATE") )) -gt "$AGAIN" ] && say "⚠️ Hâlâ düzelmedi: $problem" && touch "$STATE"
  exit 0
fi
done=""
# a bot that runs but does nothing is restarted; one that was stopped on purpose stays stopped
if [ -n "$stopped" ] && [ -n "$(timeout -k 5 60 docker compose ps -q --status running 2>/dev/null)" ]; then
  timeout -k 5 120 docker compose restart >/dev/null 2>&1 && done=" Yeniden başlattım, düzelirse haber veririm."
fi
echo "$(date -Is) $problem$done"
say "⚠️ $problem$done" && touch "$STATE"
