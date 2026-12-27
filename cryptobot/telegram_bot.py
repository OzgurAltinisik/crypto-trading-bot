"""Telegram commands, answered by the engine process (long polling, no webhook).

    /durum                 engine status, price and state of every bot
    /pozisyonlar           open positions with unrealised P/L
    /islemler              last closed trades
    /abone btc [alim]      alerts when the BTC bot trades ('alim' = entries only)
    /abone ai              alerts from the bot named "BTC AI"
    /abone hepsi           alerts from every bot
    /iptal btc | /iptal    stop alerts from one bot / from all
    /aboneliklerim         current subscriptions
    /botlar                bot list
    /panel                 link to the web dashboard
    /dil en | /lang en     answers and alerts in English (or tr)
    /yardim                this list

Every command also has an English name (/status, /subscribe btc, ...). A chat is answered in the language it chose with
/lang; without a choice subscribers from before that get Turkish, and everybody else gets the language of their
Telegram app: Turkish for Turkish, English for all others.

TELEGRAM_PUBLIC=1 (default): anyone may use the bot. TELEGRAM_PUBLIC=0: only
chats in TELEGRAM_CHAT_ID / TELEGRAM_ALLOWED_CHATS; anyone else is told their
chat id, so the owner can add it.
"""
from __future__ import annotations

import html
import logging
import os
import threading
import time
from datetime import datetime, timezone
from typing import Callable, Optional

import requests

from . import alerts
from .config import AppConfig
from .limits import RateLimiter
from .notifier import TelegramNotifier
from .position import open_pnl_pct
from .storage import Storage

log = logging.getLogger(__name__)

COMMANDS = {
    "tr": [
        ("durum", "Botların durumu: /durum ya da /durum btc"),
        ("abone", "Bildirim al: /abone btc, /abone ai, /abone hepsi alim"),
        ("iptal", "Bildirimi durdur: /iptal btc, /iptal"),
        ("aboneliklerim", "Aboneliklerin"),
        ("pozisyonlar", "Açık pozisyonlar"),
        ("islemler", "Son kapanan işlemler"),
        ("botlar", "Bot listesi"),
        ("panel", "Web panelinin linki"),
        ("dil", "Dili değiştir: /dil en, /dil tr"),
        ("yardim", "Komut listesi"),
    ],
    "en": [
        ("status", "What the bots are doing: /status or /status btc"),
        ("subscribe", "Get alerts: /subscribe btc, /subscribe ai, /subscribe all entry"),
        ("unsubscribe", "Stop alerts: /unsubscribe btc, /unsubscribe"),
        ("subscriptions", "Your subscriptions"),
        ("positions", "Open positions"),
        ("trades", "Latest closed trades"),
        ("bots", "List of bots"),
        ("site", "Link to the website"),
        ("lang", "Change the language: /lang en, /lang tr"),
        ("help", "List of commands"),
    ],
}
# both lists are in the same order: the English names lead to the Turkish ones, which the code uses
ALIASES = {en: tr for (en, _), (tr, _) in zip(COMMANDS["en"], COMMANDS["tr"])} | {"start": "yardim", "stop": "iptal"}
LANGS = {"tr": "tr", "turkish": "tr", "türkçe": "tr", "turkce": "tr", "en": "en", "english": "en", "ingilizce": "en"}
PER_MINUTE = 12          # commands one chat and one person may send; /durum asks the exchange for prices
PRICES_FRESH = 10        # seconds the prices are good for
ALL_WORDS = {"hepsi", "tumu", "tümü", "tum", "tüm", "all"}
ENTRY_WORDS = {"alim", "alım", "giris", "giriş", "entry"}


def fmt_price(p: Optional[float]) -> str:
    if p is None:
        return "—"
    return f"${p:,.2f}" if p >= 100 else f"${p:,.4f}"


def say(lang: str) -> Callable[[str, str], str]:
    """Picks one of two texts: say("en")("Merhaba", "Hello")."""
    return lambda tr, en: tr if lang == "tr" else en


def ago(iso: Optional[str], lang: str = "tr") -> str:
    t = say(lang)
    if not iso:
        return t("henüz yok", "none yet")
    secs = max(0, (datetime.now(timezone.utc) - datetime.fromisoformat(iso)).total_seconds())
    n, tr, en = (int(secs // 60), "dk", "min") if secs < 3600 else (int(secs // 3600), "saat", "hour") if secs < 86400 else (int(secs // 86400), "gün", "day")
    return t(f"{n} {tr} önce", f"{n} {en}{'s' if n != 1 and en != 'min' else ''} ago")


def parse_command(text: str) -> Optional[str]:
    """'/Durum@MyBot arg' -> 'durum'; None for non-commands."""
    if not text or not text.startswith("/"):
        return None
    cmd = text.split()[0][1:].split("@")[0].lower()
    return ALIASES.get(cmd, cmd)


def parse_args(text: str) -> list[str]:
    return [a.lower() for a in text.split()[1:]]


class TelegramCommands:
    def __init__(
        self,
        token: str,
        config: AppConfig,
        storage: Storage,
        notifier: TelegramNotifier,
        allowed_chats: set[str],
        public_url: Optional[str] = None,
        prices: Optional[Callable[[list[str]], dict]] = None,
        public: bool = True,
    ):
        self.token = token
        self.config = config
        self.storage = storage
        self.notifier = notifier
        self.allowed = {c.strip() for c in allowed_chats if c and c.strip()}
        self.public_url = public_url
        self.public = public
        self.prices = prices or self._fetch_prices
        self.bots = [b for b in config.bots if b.enabled]
        self._limit = RateLimiter(PER_MINUTE, 60)
        self._told = RateLimiter(1, 60)
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._exchange = None
        self._prices: tuple[float, dict] = (0.0, {})      # when they were asked for, and the answer

    @classmethod
    def from_env(cls, config: AppConfig, storage: Storage, notifier: TelegramNotifier) -> "TelegramCommands":
        allowed = {os.getenv("TELEGRAM_CHAT_ID", "")}
        allowed |= set(os.getenv("TELEGRAM_ALLOWED_CHATS", "").split(","))
        return cls(os.getenv("TELEGRAM_TOKEN", ""), config, storage, notifier, allowed, alerts.site_url(),
                   public=os.getenv("TELEGRAM_PUBLIC", "1") != "0")

    # ---------------- answers (pure, testable) ----------------
    def lang(self, chat_id: str, app: Optional[str] = None) -> str:
        """`app`: the language of the person's Telegram app, which Telegram sends along with a message."""
        chosen = self.storage.chat_lang(chat_id)
        if chosen:
            return chosen
        if self.storage.get_subscriber("telegram", chat_id):
            return "tr"                    # subscribed before there was a choice
        return "tr" if (app or "").lower().split("-")[0] == "tr" else "en"

    def respond(self, cmd: str, args: Optional[list[str]] = None, chat_id: str = "", lang: str = "tr") -> str:
        args, t = args or [], say(lang)
        if cmd == "yardim":
            return "\n".join(
                [t("<b>Kripto Sinyal botu</b>", "<b>Kripto Sinyal bot</b>"),
                 t("Botlar işleme girince/çıkınca sana haber verebilirim.", "I can tell you when a bot enters or leaves a trade."), ""]
                + [f"/{c} — {d}" for c, d in COMMANDS[lang]]
                + ["", t("🇬🇧 English: /lang en", "🇹🇷 Türkçe: /lang tr"),
                   t("<i>Paper trading — yatırım tavsiyesi değildir.</i>", "<i>Paper trading, not investment advice.</i>")]
            )
        if cmd == "dil":
            return self._set_lang(chat_id, args, lang)
        if cmd == "abone":
            return self._subscribe(chat_id, args, lang)
        if cmd == "iptal":
            return self._unsubscribe(chat_id, args, lang)
        if cmd == "aboneliklerim":
            return self._my_subscriptions(chat_id, lang)
        if cmd == "botlar":
            return "\n".join([t("<b>Botlar</b>", "<b>Bots</b>")] + [
                f"• <b>{html.escape(b.label)}</b> — {html.escape(b.symbol)} {b.timeframe} · <code>{html.escape(b.id)}</code>"
                for b in self.bots
            ] + ["", t("Abone olmak için: /abone btc (ya da bot kodu)", "To subscribe: /subscribe btc (or the bot's code)")])
        if cmd in ("durum", "pozisyonlar"):
            bots = self._select(args)
            if bots is None:
                name = cmd if lang == "tr" else {"durum": "status", "pozisyonlar": "positions"}[cmd]
                return t(f"Bu coin için bot yok. Botlar: {self._words()}\nÖrnek: /{name} btc ya da /{name}",
                         f"There is no bot for this coin. Bots: {self._words()}\nExample: /{name} btc or /{name}")
            return self._status(bots, lang) if cmd == "durum" else self._positions(bots, lang)
        if cmd == "islemler":
            return self._trades(lang=lang)
        if cmd == "panel":
            if not self.public_url:
                return t("Panel adresi (PUBLIC_URL) ayarlanmamış.", "The address of the website (PUBLIC_URL) is not set.")
            return f'<a href="{html.escape(self.public_url + t("", "/?lang=en"))}">{t("Paneli aç", "Open the website")}</a>'
        return t("Bu komutu tanımıyorum. /yardim yaz.", "I don't know this command. Write /help.")

    def _set_lang(self, chat_id: str, args: list[str], lang: str) -> str:
        new = LANGS.get(args[0]) if args else None
        if not new:
            return "Türkçe: /dil tr\nEnglish: /lang en"
        self.storage.set_chat_lang(chat_id, new)
        return say(new)("🇹🇷 Tamam, cevaplar ve bildirimler artık Türkçe. Komutlar: /yardim",
                        "🇬🇧 Done, answers and alerts are in English from now on. Commands: /help")

    # ---------------- subscriptions ----------------
    @staticmethod
    def _coin(bot) -> str:
        return bot.symbol.split("/")[0]

    def _words(self) -> str:
        """What can follow /abone: coins, and the last word of a bot's own name."""
        return ", ".join(sorted({(b.name or self._coin(b)).split()[-1].lower() for b in self.bots}))

    @staticmethod
    def _title(bot) -> str:
        return html.escape(bot.name or bot.symbol)

    @staticmethod
    def _named(bot, word: str) -> bool:
        """'ai' finds the bot called 'BTC AI'."""
        return word in (bot.name or "").lower().split()

    def _resolve(self, words: list[str]) -> Optional[list[str]]:
        """['btc'] -> first enabled BTC bot; ['hepsi'] -> all; bot ids and names work too. None if unknown."""
        names = [w for w in words if w not in ENTRY_WORDS]
        if not names:
            return None
        if any(w in ALL_WORDS for w in names):
            return [b.id for b in self.bots]
        ids = []
        for w in names:
            bot = next((b for b in self.bots if b.id.lower() == w), None) or \
                next((b for b in self.bots if self._coin(b).lower() == w), None) or \
                next((b for b in self.bots if self._named(b, w)), None)
            if bot is None:
                return None
            ids.append(bot.id)
        return list(dict.fromkeys(ids))

    def _select(self, words: list[str]):
        """Bots to *show*: no argument or 'hepsi' -> all; 'btc' -> every BTC bot; a bot id -> that bot."""
        if not words or any(w in ALL_WORDS for w in words):
            return list(self.bots)
        picked = [b for b in self.bots if b.id.lower() in words or self._coin(b).lower() in words
                  or any(self._named(b, w) for w in words)]
        return picked or None

    def _names(self, ids: list[str]) -> str:
        by_id = {b.id: b for b in self.bots}
        return ", ".join(f"{by_id[i].label} ({by_id[i].timeframe})" for i in ids if i in by_id) or "—"

    def _subscribe(self, chat_id: str, args: list[str], lang: str) -> str:
        t, ids = say(lang), self._resolve(args)
        if ids is None:
            return t(f"Hangi bot? Örnek: /abone btc · /abone hepsi · /abone eth alim\nBotlar: {self._words()}",
                     f"Which bot? For example: /subscribe btc · /subscribe all · /subscribe eth entry\nBots: {self._words()}")
        existing = self.storage.get_subscriber("telegram", chat_id)
        bots = list(dict.fromkeys((existing["bots"] if existing else []) + ids))
        if any(a in ENTRY_WORDS for a in args):
            events = "entry"
        else:
            events = existing["events"] if existing else "all"
        self.storage.upsert_subscriber("telegram", chat_id, alerts.new_token(), bots, events, confirmed=True)
        self.storage.set_chat_lang(chat_id, lang)              # the alerts come in the language of this answer
        names = html.escape(self._names(bots))
        return t(f"✅ Abone oldun: <b>{names}</b>\nBildirim: {alerts.EVENTS[events]}\n\n"
                 "Değiştirmek için /abone eth alim, durdurmak için /iptal btc ya da /iptal",
                 f"✅ Subscribed: <b>{names}</b>\nAlerts: {alerts.EVENTS_EN[events]}\n\n"
                 "To change it: /subscribe eth entry. To stop: /unsubscribe btc or /unsubscribe")

    def _unsubscribe(self, chat_id: str, args: list[str], lang: str) -> str:
        t, existing = say(lang), self.storage.get_subscriber("telegram", chat_id)
        if not existing:
            self.storage.forget_chat_lang(chat_id)             # nothing about this chat stays behind
            return t("Zaten bir aboneliğin yok.", "You have no subscription.")
        ids = self._resolve(args) if args else [b.id for b in self.bots]
        if ids is None:
            return t("Hangi bot? Örnek: /iptal btc · tümü için sadece /iptal", "Which bot? For example: /unsubscribe btc · for all of them just /unsubscribe")
        now = {b.id for b in self.bots}                        # one that is switched off by now does not keep the record alive
        left = [i for i in existing["bots"] if i in now and i not in ids]
        if not left:
            self.storage.delete_subscriber(existing["token"])
            return t("🔕 Tüm bildirimler durduruldu. Tekrar başlamak için /abone btc", "🔕 All alerts are off. To start again: /subscribe btc")
        self.storage.update_subscriber(existing["token"], bots=left)
        names = html.escape(self._names(left))
        return t(f"🔕 Durduruldu. Kalan abonelikler: <b>{names}</b>", f"🔕 Stopped. Still subscribed: <b>{names}</b>")

    def _my_subscriptions(self, chat_id: str, lang: str) -> str:
        t, sub = say(lang), self.storage.get_subscriber("telegram", chat_id)
        if not sub:
            return t("Henüz abone değilsin. Örnek: /abone btc", "You are not subscribed yet. For example: /subscribe btc")
        names, kind = html.escape(self._names(sub["bots"])), sub["events"]
        return t(f"<b>Aboneliklerin</b>\n{names}\nBildirim: {alerts.EVENTS.get(kind, kind)}\nDil: Türkçe (/dil en)",
                 f"<b>Your subscriptions</b>\n{names}\nAlerts: {alerts.EVENTS_EN.get(kind, kind)}\nLanguage: English (/lang tr)")

    def _status(self, bots=None, lang: str = "tr") -> str:
        t = say(lang)
        bots = bots if bots is not None else self.bots
        states = self.storage.all_states()
        activity = self.storage.last_activity()
        prices = self.prices(sorted({b.symbol for b in bots}))
        hb = self.storage.last_heartbeat()
        if hb:
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(hb)).total_seconds()
            engine = t("🟢 Motor çalışıyor", "🟢 Engine running") if age < 180 else t(f"🔴 Motor {int(age // 60)} dk'dır sessiz", f"🔴 Engine silent for {int(age // 60)} min")
        else:
            engine = t("🔴 Motor henüz çalışmadı", "🔴 The engine has not run yet")
        lines = [f"<b>{engine}</b>", ""]
        for b in bots:
            st = states.get(b.id, {})
            pos = st.get("position")
            price = prices.get(b.symbol)
            bal = st.get("balance", b.initial_balance)
            ret = (bal / b.initial_balance - 1) * 100
            state = (t("Short pozisyonda", "In a short") if pos.get("side") == "short" else t("Pozisyonda", "In a trade")) if pos else t("Beklemede", "Waiting")
            if pos and price:
                state += f" ({open_pnl_pct(pos, price, b.fee):+.2f}%)"
            lines.append(f"<b>{self._title(b)}</b> {b.timeframe} · {fmt_price(price)}")
            lines.append(f"   {state} · {t('bakiye', 'balance')} ${bal:,.0f} ({ret:+.1f}%)")
            last = max(filter(None, [pos["entry_time"] if pos else None, activity.get(b.id, {}).get("last_exit")]), default=None)
            lines.append(f"   {t('Son işlem', 'Last trade')}: {ago(last, lang)}")
        if len(bots) < len(self.bots):
            lines += ["", t("Bildirim almak için: /abone ", "To get alerts: /subscribe ") + self._coin(bots[0]).lower()]
        return "\n".join(lines)

    def _positions(self, bots=None, lang: str = "tr") -> str:
        t = say(lang)
        bots = bots if bots is not None else self.bots
        states = self.storage.all_states()
        open_bots = [(b, states[b.id]["position"]) for b in bots if states.get(b.id, {}).get("position")]
        if not open_bots:
            return (t("Açık pozisyon yok. Bot sinyal bekliyor.", "No open position. The bot is waiting for a signal.") if len(bots) == 1
                    else t("Açık pozisyon yok. Botlar sinyal bekliyor.", "No open positions. The bots are waiting for a signal."))
        prices = self.prices(sorted({b.symbol for b, _ in open_bots}))
        lines = [t("<b>Açık pozisyonlar</b>", "<b>Open positions</b>")]
        for b, p in open_bots:
            price = prices.get(b.symbol)
            pnl = f"{open_pnl_pct(p, price, b.fee):+.2f}%" if price else "—"
            lines += [
                "",
                f"<b>{self._title(b)}</b> {b.timeframe} · {(p.get('side') or 'long').upper()} · {t('K/Z', 'P/L')} <b>{pnl}</b>",
                f"   {t('Giriş', 'Entry')} {fmt_price(p['entry_price'])} · {t('şimdi', 'now')} {fmt_price(price)}",
                f"   Stop {fmt_price(p['stop'])}" + (f" · {t('hedef', 'target')} {fmt_price(p['take_profit'])}" if p.get("take_profit") else ""),
                f"   {t('Açılış', 'Opened')} {p['entry_time'][:16].replace('T', ' ')} UTC",
            ]
        return "\n".join(lines)

    def _trades(self, n: int = 5, lang: str = "tr") -> str:
        say_ = say(lang)
        ids = {b.id for b in self.bots}
        rows = [t for t in self.storage.trades(limit=50) if t["bot_id"] in ids][:n]
        if not rows:
            return say_("Henüz kapanmış işlem yok.", "No trade has closed yet.")
        lines = [say_(f"<b>Son {len(rows)} işlem</b>", f"<b>Latest closed trades ({len(rows)})</b>")]
        for t in rows:
            emoji = "✅" if t["pnl_pct"] > 0 else "🔴"
            lines.append(f"{emoji} {html.escape(t['symbol'])} {t['pnl_pct']:+.2f}% (${t['pnl_usd']:+,.0f}) · {t['exit_time'][:10]}")
        return "\n".join(lines)

    def _fetch_prices(self, symbols: list[str]) -> dict:
        at, known = self._prices
        if time.monotonic() - at < PRICES_FRESH and set(symbols) <= set(known):
            return {s: known[s] for s in symbols}
        try:
            if self._exchange is None:
                from .data import make_exchange
                self._exchange = make_exchange(self.config.exchange, [b.symbol for b in self.config.bots])  # own instance: not shared across threads
            wanted = sorted({b.symbol for b in self.bots} | set(symbols))      # all of them, so that the next question is answered too
            t = self._exchange.fetch_tickers(wanted)
            known = {s: t[s]["last"] for s in wanted if s in t}
            self._prices = (time.monotonic(), known)
            return {s: known[s] for s in symbols if s in known}
        except Exception:
            log.exception("Price fetch for Telegram failed")
            return {}

    # ---------------- updates ----------------
    def handle_update(self, update: dict) -> Optional[tuple[str, str]]:
        """Returns (chat_id, reply) or None. Channel posts and non-commands are ignored."""
        msg = update.get("message") or update.get("edited_message")
        if not msg:
            return None
        text = msg.get("text", "")
        cmd = parse_command(text)
        if not cmd:
            return None
        chat_id = str(msg["chat"]["id"])
        lang = self.lang(chat_id, (msg.get("from") or {}).get("language_code"))
        t = say(lang)
        # one person can sit in many groups; admins who hide their name all have the same "from", so sender_chat comes first
        person = "from " + str((msg.get("sender_chat") or msg.get("from") or {}).get("id", chat_id))
        if not (self._limit.hit(chat_id) and self._limit.hit(person)):
            log.debug("Chat or person over the limit of %d commands a minute", PER_MINUTE)
            if not (self._told.hit(chat_id) and self._told.hit(person)):
                return None                    # said once, then silence
            return chat_id, t("Çok hızlı gidiyorsun. Bir dakika sonra tekrar dene.", "That was too fast. Try again in a minute.")
        if not self.public and chat_id not in self.allowed:
            return chat_id, t(
                f"Bu botu kullanma iznin yok.\nSohbet kimliğin: <code>{chat_id}</code>\nErişim için bu numarayı panelin sahibine gönder.",
                f"You may not use this bot.\nYour chat id: <code>{chat_id}</code>\nTo get access, send this number to the owner of the site.")
        return chat_id, self.respond(cmd, parse_args(text), chat_id, lang)

    def _api(self, method: str, **params):
        r = requests.post(f"https://api.telegram.org/bot{self.token}/{method}", json=params, timeout=40)
        r.raise_for_status()
        return r.json().get("result")

    def _loop(self) -> None:
        offset = None
        try:
            for lang, only in (("en", {}), ("tr", {"language_code": "tr"})):               # English is what every other language sees
                self._api("setMyCommands", commands=[{"command": c, "description": d} for c, d in COMMANDS[lang]], **only)
            # skip whatever was sent while the engine was down
            backlog = self._api("getUpdates", offset=-1, timeout=0) or []
            offset = backlog[-1]["update_id"] + 1 if backlog else None
        except Exception:
            log.exception("Telegram command setup failed")
        failures = 0
        while not self._stop.is_set():
            try:
                updates = self._api("getUpdates", offset=offset, timeout=25, allowed_updates=["message"]) or []
                if failures >= 3:
                    log.info("Telegram connection back after %d failed attempts", failures)
                failures = 0
                for u in updates:
                    offset = u["update_id"] + 1
                    out = self.handle_update(u)
                    if out:
                        self.notifier.send(out[1], chat_id=out[0])
            except requests.RequestException as e:
                # home internet drops long-poll connections now and then; retrying is enough.
                # Only warn when it keeps failing (~1 minute or more).
                failures += 1
                (log.warning if failures == 3 else log.debug)(
                    "Telegram connection problem (%d in a row), retrying: %s", failures, e)
                self._stop.wait(min(60, 5 * failures))
            except Exception:
                failures += 1
                log.exception("Telegram polling error")
                self._stop.wait(min(60, 5 * failures))

    def start(self) -> None:
        if not self.token:
            return
        self._thread = threading.Thread(target=self._loop, name="telegram-commands", daemon=True)
        self._thread.start()
        log.info("Telegram commands enabled (%s)", "public" if self.public else f"{len(self.allowed)} chat(s)")

    def stop(self) -> None:
        self._stop.set()
