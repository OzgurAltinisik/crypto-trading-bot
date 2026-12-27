#!/usr/bin/env bash
# Runs every 5 minutes from cron (see setup-server.sh): when the bot has stopped it says so on Telegram and restarts it once, and it
# says when the bot is back. Needs ALARM_CHAT_ID in .env; without it nothing happens.
# When the whole machine is gone nobody can tell from here, so .github/workflows/watch.yml looks from outside.
set -uo pipefail
cd "$(dirname "$0")/.."
exec 9> /run/lock/cryptobot-watch && flock -n 9 || exit 0

LATE="${LATE:-600}"                # seconds without a sign of life; the engine gives one every minute
AGAIN=43200                        # say it again after 12 hours
STATE=data/alarm                   # when the open alarm began

value() { sed -n "s/^$1=//p" .env | tail -1; }
[ -n "$(value ALARM_CHAT_ID)" ] || exit 0
say() {                            # the token goes in through stdin, so that it does not show in the list of processes
  printf 'url = "https://api.telegram.org/bot%s/sendMessage"\n' "$(value TELEGRAM_TOKEN)" |
    curl -fsS -m 20 -o /dev/null -K - --data-urlencode "chat_id=$(value ALARM_CHAT_ID)" --data-urlencode "text=$1"
}

read -r up _ < /proc/uptime
[ "${up%.*}" -gt "$LATE" ] || exit 0          # just switched on: give the bot time to start

now=$(date +%s)
beat=$(sqlite3 -readonly data/bot.db "select value from meta where key='engine_heartbeat'" 2>/dev/null)
age=$(( now - $(date -d "${beat:-1970-01-01}" +%s) ))
full=$(df --output=pcent . | tail -1 | tr -dc 0-9)

problem=""
if [ "$age" -gt "$LATE" ]; then
  problem="Bot $(( age / 60 )) dakikadır çalışmıyor."
elif [ "$full" -ge 90 ]; then
  problem="Sunucunun diski %$full dolu."
fi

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
if [ "$age" -gt "$LATE" ] && [ -n "$(docker compose ps -q --status running 2>/dev/null)" ]; then
  docker compose restart >/dev/null 2>&1 && done=" Yeniden başlattım, düzelirse haber veririm."
fi
echo "$(date -Is) $problem$done"
say "⚠️ $problem$done" && touch "$STATE"
