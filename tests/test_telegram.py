"""Telegram command answers, without touching the network."""
import pytest

from cryptobot.config import AppConfig, BotConfig
from cryptobot.limits import RateLimiter
from cryptobot.notifier import TelegramNotifier
from cryptobot.position import Position
from cryptobot.storage import Storage
from cryptobot import alerts
from cryptobot.telegram_bot import ALIASES, COMMANDS, PER_MINUTE, TelegramCommands, parse_command


@pytest.fixture
def bot_env(tmp_path):
    bots = [
        BotConfig(id="btc", symbol="BTC/USDT", timeframe="4h", strategy_name="donchian", params={}),
        BotConfig(id="eth", symbol="ETH/USDT", timeframe="4h", strategy_name="donchian", params={}),
        BotConfig(id="old", symbol="BTC/USDT", timeframe="1h", strategy_name="donchian", params={}, enabled=False),
    ]
    cfg = AppConfig(exchange="binance", db_path=tmp_path / "bot.db", cache_dir=tmp_path, log_dir=tmp_path,
                    tick_seconds=30, bots=bots)
    storage = Storage(cfg.db_path)
    for b in bots:
        storage.load_state(b.id, 10_000)
    cmds = TelegramCommands("tok", cfg, storage, TelegramNotifier(None, None), {"111", ""},
                            public_url="https://panel.example.com",
                            prices=lambda syms: {"BTC/USDT": 110_000.0, "ETH/USDT": 2_000.0}, public=False)
    return cmds, storage


def msg(text, chat=111, app="tr"):
    return {"update_id": 1, "message": {"chat": {"id": chat}, "from": {"id": chat, "language_code": app}, "text": text}}


def test_parse_command():
    assert parse_command("/Durum@KriptoBot extra") == "durum"
    assert parse_command("/start") == "yardim"
    assert parse_command("merhaba") is None
    assert parse_command("") is None


def test_unauthorized_chat_gets_its_id(bot_env):
    cmds, _ = bot_env
    chat, reply = cmds.handle_update(msg("/durum", chat=999))
    assert chat == "999" and "999" in reply and "iznin yok" in reply
    assert cmds.handle_update({"update_id": 2, "channel_post": {"chat": {"id": 1}, "text": "/durum"}}) is None
    assert cmds.handle_update(msg("hello")) is None


def test_one_person_in_many_groups_has_one_allowance(bot_env):
    cmds, _ = bot_env
    cmds.public = True

    def ask(group, person, **more):
        m = msg("/durum", chat=group)
        m["message"] |= {"from": {"id": person, "language_code": "tr"}, **more}
        return "Çok hızlı" not in (cmds.handle_update(m) or ("", "Çok hızlı"))[1]

    assert sum(ask(-g, 5) for g in range(1, 51)) == PER_MINUTE
    assert ask(-1, 6)                                             # the others in the group still get their answers
    hidden = [ask(-g, 1087968824, sender_chat={"id": -g}) for g in range(100, 150)]
    assert all(hidden)                                            # admins of 50 groups who hide their name are not one person


def test_the_answer_too_fast_is_given_once_in_all_groups(bot_env):
    cmds, _ = bot_env
    cmds.public = True
    said = 0
    for g in range(1, 101):
        m = msg("/durum", chat=-g)
        m["message"]["from"]["id"] = 5
        said += "Çok hızlı" in (cmds.handle_update(m) or ("", ""))[1]
    assert said == 1


def test_iptal_deletes_the_record_even_when_a_bot_was_switched_off_since(bot_env):
    cmds, storage = bot_env
    for n, (bots, text, stays) in enumerate([(["btc", "old"], "/iptal", False), (["btc", "old"], "/iptal btc", False), (["old"], "/iptal", False),
                                             (["btc", "eth", "old"], "/iptal btc", True)]):
        storage.upsert_subscriber("telegram", "111", f"t{n}", bots, "all", confirmed=True)
        cmds.handle_update(msg(text))
        left = storage.get_subscriber("telegram", "111")
        assert (left is not None) == stays, (bots, text)
    assert left["bots"] == ["eth"]


def test_prices_are_asked_for_once_in_ten_seconds(bot_env, monkeypatch):
    cmds, _ = bot_env
    now, asked = [1000.0], []
    monkeypatch.setattr("cryptobot.telegram_bot.time.monotonic", lambda: now[0])

    class Exchange:
        def fetch_tickers(self, symbols):
            asked.append(symbols)
            return {s: {"last": 100.0 + len(asked)} for s in symbols}

    cmds._exchange = Exchange()
    assert cmds._fetch_prices(["BTC/USDT"]) == {"BTC/USDT": 101.0}
    assert cmds._fetch_prices(["ETH/USDT"]) == {"ETH/USDT": 101.0} and len(asked) == 1
    assert cmds._fetch_prices(["SOL/USDT"]) == {"SOL/USDT": 102.0}      # not among the known ones
    now[0] += 11
    assert cmds._fetch_prices(["SOL/USDT"]) == {"SOL/USDT": 103.0}


def test_a_chat_that_floods_is_told_once_and_the_others_are_not_affected(bot_env, monkeypatch):
    cmds, _ = bot_env
    now = [1000.0]
    monkeypatch.setattr("cryptobot.limits.time.monotonic", lambda: now[0])
    asked = []
    cmds.prices = lambda syms: asked.append(1) or {}
    assert all("Çok hızlı" not in cmds.handle_update(msg("/durum"))[1] for _ in range(PER_MINUTE))
    assert "Çok hızlı" in cmds.handle_update(msg("/durum"))[1]
    assert cmds.handle_update(msg("/durum")) is None and len(asked) == PER_MINUTE      # the exchange is left alone
    assert "iznin yok" in cmds.handle_update(msg("/durum", chat=999))[1]
    now[0] += 61
    assert "BTC/USDT" in cmds.handle_update(msg("/durum"))[1]


def test_the_limiter_forgets_quiet_visitors(monkeypatch):
    now = [0.0]
    monkeypatch.setattr("cryptobot.limits.time.monotonic", lambda: now[0])
    limit = RateLimiter(1, 60, max_keys=3)
    assert [limit.hit(k) for k in ("a", "b", "c", "a")] == [True, True, True, False]
    now[0] = 100
    assert limit.hit("d") and set(limit.hits) == {"d"}


def test_status_positions_trades(bot_env):
    cmds, storage = bot_env
    _, reply = cmds.handle_update(msg("/durum"))
    assert "Motor henüz çalışmadı" in reply and "BTC/USDT" in reply and "ETH/USDT" in reply
    assert reply.count("Beklemede") == 2            # disabled bot not listed

    assert "Açık pozisyon yok" in cmds.respond("pozisyonlar")
    storage.heartbeat()
    pos = Position(entry_time="2026-11-01T00:00:00+00:00", entry_price=100_000.0, stop=95_000.0, initial_stop=95_000.0, qty=0.05)
    storage.save_state("btc", 10_000, pos, None)
    out = cmds.respond("pozisyonlar")
    assert "BTC/USDT" in out and "+9.89%" in out    # 110k * 0.999 / 100k - 1
    assert "Motor çalışıyor" in cmds.respond("durum")

    assert "Henüz kapanmış işlem yok" in cmds.respond("islemler")
    storage.save_trade(bot_id="btc", symbol="BTC/USDT", entry_time="a", entry_price=1, exit_time="2026-11-05T00:00:00",
                       exit_price=1, initial_stop=1, pnl_pct=4.2, pnl_usd=120, reason="SELL SIGNAL", balance_after=1)
    assert "+4.20%" in cmds.respond("islemler")
    assert "panel.example.com" in cmds.respond("panel")
    assert "/durum" in cmds.respond("yardim")
    assert "tanımıyorum" in cmds.respond("xyz")


# ------------------------------------------------------------------ languages
TURKISH = set("çğıöşüÇĞİÖŞÜ")


@pytest.fixture
def public(bot_env):
    cmds, storage = bot_env
    cmds.public = True
    return (lambda text, chat=1, app="en": cmds.handle_update(msg(text, chat, app))[1]), storage


def test_every_command_exists_in_both_languages():
    assert len(COMMANDS["tr"]) == len(COMMANDS["en"])
    pairs = {"status": "durum", "subscribe": "abone", "unsubscribe": "iptal", "subscriptions": "aboneliklerim", "positions": "pozisyonlar",
             "trades": "islemler", "bots": "botlar", "site": "panel", "lang": "dil", "help": "yardim"}
    assert {k: v for k, v in ALIASES.items() if k not in ("start", "stop")} == pairs
    for lang in COMMANDS:                                        # what Telegram accepts as a command
        assert all(c.isascii() and c.islower() and len(d) <= 256 for c, d in COMMANDS[lang])


def test_the_app_decides_until_the_chat_chooses(public):
    ask, storage = public
    storage.heartbeat()
    assert "Engine" in ask("/status") and "Motor" in ask("/durum", 2, "tr") and "Engine" in ask("/durum", 3, "de")
    assert "Engine" in ask("/status", 4, None)
    assert storage.chat_lang("1") is None                        # looking around leaves nothing behind
    assert "Türkçe" in ask("/lang tr") and "Motor" in ask("/status")
    assert "English" in ask("/dil en", 2, "tr") and "Engine" in ask("/durum", 2, "tr")
    assert "/dil tr" in ask("/lang") and "/lang en" in ask("/lang klingon")
    ask("/unsubscribe", 2)
    assert storage.chat_lang("2") is None                        # no subscription, but the choice is forgotten as well


def test_no_turkish_in_the_english_answers(public):
    ask, storage = public
    storage.heartbeat()
    pos = Position(entry_time="2026-11-01T00:00:00+00:00", entry_price=100_000.0, stop=95_000.0, initial_stop=95_000.0, qty=0.05)
    storage.save_state("btc", 10_000, pos, None)
    texts = [ask(c, chat) for chat, c in enumerate((
        "/status", "/status btc", "/status doge", "/positions", "/positions eth", "/positions doge", "/trades", "/bots", "/site", "/xyz", "/subscribe",
        "/unsubscribe", "/subscriptions", "/subscribe btc", "/unsubscribe"), 10)]
    texts += [ask("/subscribe all entry"), ask("/subscriptions"), ask("/unsubscribe doge"), ask("/unsubscribe eth"), ask("/unsubscribe")]
    storage.save_trade(bot_id="btc", symbol="BTC/USDT", entry_time="a", entry_price=1, exit_time="2026-11-05T00:00:00", exit_price=1, initial_stop=1,
                       pnl_pct=4.2, pnl_usd=120, reason="SELL SIGNAL", balance_after=1)
    texts.append(ask("/trades", 50))
    texts.append(ask("/help", 51).replace("Türkçe", ""))         # the way back to Turkish names itself
    assert [x for x in texts if TURKISH & set(x)] == []
    assert "lang=en" in ask("/site", 52)


def test_alerts_come_in_the_language_of_the_subscriber(public):
    ask, storage = public
    storage.upsert_subscriber("telegram", "7", "old", ["btc"], "all", confirmed=True)       # subscribed before there was a choice
    assert "Motor" in ask("/status", 7, "en")
    ask("/subscribe btc", 8)
    ask("/abone btc", 9, "tr")
    alerts.queue_trade_alerts(storage, "entry", "btc", "BTC/USDT", "4h", "t1", entry_price=100_000.0, stop=95_000.0, notes={"tr": ["not"], "en": ["note"]})
    alerts.queue_trade_alerts(storage, "exit", "btc", "BTC/USDT", "4h", "t2", entry_price=100_000.0, exit_price=95_000.0, pnl_pct=-5.2, reason="STOP-LOSS")
    with storage._conn() as c:
        sent = {}
        for r in c.execute("SELECT address, body_text FROM outbox ORDER BY id"):
            sent.setdefault(r["address"], []).append(r["body_text"])
    assert sent["7"] == sent["9"] and "işleme girdi" in sent["7"][0] and "\nnot\n" in sent["7"][0] and "kapattı" in sent["7"][1]
    assert "entered a trade" in sent["8"][0] and "\nnote\n" in sent["8"][0] and "Stop loss" in sent["8"][1]
    assert not TURKISH & set("".join(sent["8"]))
    ask("/unsubscribe", 8)
    assert storage.chat_lang("8") is None                        # leaving deletes everything we know about the chat
