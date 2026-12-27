"""The AI bot live: minute by minute, with the computer off now and then, it must make the trades the model makes in one go."""
import numpy as np
import pandas as pd
import pytest

from cryptobot.account import Sizing
from cryptobot.ai_bot import AiBot, Feed, backtest
from cryptobot.config import AppConfig, BotConfig
from cryptobot.notifier import TelegramNotifier
from cryptobot.position import Position, open_pnl_pct
from cryptobot.storage import Storage
from cryptobot.telegram_bot import TelegramCommands
from research.btc_ai import learner
from research.btc_ai.core import BAR, situations
from tests.test_btc_ai import market

START = 60 * 1440 + 100


class Replay(Feed):
    """The exchange as it stood at minute `now`. The first `known` minutes are the downloaded history."""

    def __init__(self, folder, m, known=50 * 1440):
        self.m, self.known, self.now = m, known, known
        super().__init__(folder)

    def history(self):
        return self.m.t0, self.m.m1[:self.known]

    def fetch(self, minute):
        t = np.arange(minute, self.now)
        return np.column_stack([(self.epoch + t) * 60_000.0, self.m.m1[minute:self.now]])

    def rates(self):
        return pd.Series(0.0001, index=pd.date_range(self.t0, periods=self.now // 480 + 1, freq="8h"))


class Pc:
    """The bot on a computer whose clock we move."""

    def __init__(self, folder, m, now=START):
        self.folder, self.m, self.now, self.sent = folder, m, now, []
        self.storage = Storage(folder / "bot.db")
        self.cfg = BotConfig(id="btc_ai", symbol="BTC/USDT", timeframe="4h", strategy_name="btc_ai", params={}, name="BTC AI",
                             sizing=Sizing(risk_per_trade=0.01))
        self.boot()

    def boot(self):
        self.bot = AiBot(self.cfg, self, self.storage, self)
        self.bot.feed = Replay(self.folder, self.m)

    def milliseconds(self):
        return (self.bot.feed.epoch + self.now) * 60_000 + 6_000

    def send(self, text):
        self.sent.append(text)

    def at(self, now):
        self.now = self.bot.feed.now = int(now)
        self.bot.tick()

    def trades(self):
        return self.storage.trades("btc_ai")[::-1]


@pytest.fixture
def eager(monkeypatch):
    """Coin-toss prices teach nothing, so let the model trade whatever scores best."""
    monkeypatch.setattr(learner, "MIN_SCORE", -9.0)
    monkeypatch.setattr(learner, "MIN_CERTAINTY", -9.0)


def expected(m, first=START // BAR * BAR + 1):
    return learner.learn(situations(m), first)[0]


def test_live_trades_are_the_models_trades_even_when_the_computer_is_off(tmp_path, eager):
    m, rng = market(), np.random.default_rng(5)
    pc, now = Pc(tmp_path, m), START
    while now < len(m.m1):
        pc.at(now)
        now += int(rng.choice([1, 45, 240, 1100, 4000], p=[0.2, 0.2, 0.2, 0.3, 0.1]))
        if rng.random() < 0.1:
            pc.boot()                                              # restart: everything must come back from the disk
    pc.at(len(m.m1))
    want = expected(m)
    done = want[want["why"] != "open"]
    got = pc.trades()
    assert len(done) > 15 and len(got) == len(done) and {t["side"] for t in got} == {"long", "short"}
    for t, w in zip(got, done.itertuples()):
        assert t["entry_time"] == pc.bot.feed.iso(w.start) and t["entry_price"] == w.entry and t["side"] == ("long" if w.dir == 1 else "short")
        assert t["exit_price"] == pytest.approx(w.exit) and t["pnl_pct"] == pytest.approx(w.r * w.risk_pct * 100)
    assert pc.bot.account.balance == pytest.approx(10_000 * (1 + 0.01 * done["r"]).prod())
    assert (pc.bot.account.position is not None) == (want["why"].iloc[-1] == "open")
    r = backtest(pc.cfg, pc.bot.feed.iso(START // BAR * BAR + BAR), feed=pc.bot.feed)      # the panel's backtest tells the same story
    assert [t.pnl_usd for t in r.trades] == pytest.approx([t["pnl_usd"] for t in got]) and r.metrics()["trades"] == len(got)


def test_messages_come_in_time_and_say_when_they_are_late(tmp_path, eager):
    m = market()
    w = next(t for t in expected(m).itertuples() if t.end - t.start > BAR and t.why == "stop")
    pc = Pc(tmp_path, m, w.start - BAR + 30)
    pc.at(pc.now)
    pc.at(w.start)                                                 # the candle has closed, its next minute has not
    assert not pc.sent
    pc.at(w.start + 1)
    side = "LONG" if w.dir == 1 else "SHORT"
    assert len(pc.sent) == 1 and f"BTC AI: {side} açıldı" in pc.sent[0] and "Take profit" in pc.sent[0] and "Geç haber" not in pc.sent[0]
    pc.at(w.end)
    assert len(pc.sent) == 1
    pc.at(w.end + 1)                                               # the minute that touched the stop is over
    assert len(pc.sent) == 2 and f"{side} kapandı" in pc.sent[1] and "Stop-loss" in pc.sent[1] and "❌" in pc.sent[1]
    assert "Geç haber" not in pc.sent[1]

    (tmp_path / "b").mkdir()
    off = Pc(tmp_path / "b", m, w.start - BAR + 30)
    off.at(off.now)
    off.at(w.end + 100)                                            # opened and closed while the computer was off
    assert len(off.sent) >= 1 and "kapandı" in off.sent[0] and "Geç haber" in off.sent[0]


def test_first_start_does_not_trade_a_candle_that_has_already_closed(tmp_path, eager):
    m = market()
    w = expected(m).iloc[0]
    pc = Pc(tmp_path, m, w["start"] + 60)
    pc.at(pc.now)
    pc.at(pc.now + 5)
    assert pc.bot.account.position is None and not pc.trades() and pc.storage.load_state("btc_ai", 0)["last_candle"]


def test_missing_minutes_become_flat_candles(tmp_path):
    m = market()
    f = Replay(tmp_path, m)
    whole = f.fetch
    f.fetch = lambda minute: np.delete(whole(minute), [3, 4], axis=0)
    f.now = f.known + 10
    f.update()
    assert f.n == f.known + 10 and (f.tail[3:5, :4] == f.tail[2, 3]).all() and (f.tail[3:5, 4] == 0).all()
    f.save()
    g = Replay(tmp_path, m)
    assert np.array_equal(g.tail, f.tail)
    g = Replay(tmp_path, m, f.known + 6)                           # the history file was downloaded again: only the rest is kept
    assert g.n == f.n and np.array_equal(g.tail, f.tail[6:])


def test_shorts_and_names_in_telegram_and_percentages(tmp_path):
    short = Position("2026-12-24T08:00:00+00:00", 100.0, 104.0, 104.0, side="short").to_dict()
    assert open_pnl_pct(short, 90.0, 0.001) == pytest.approx(9.91) and open_pnl_pct({"entry_price": 100.0}, 110.0, 0.0) == pytest.approx(10)
    bots = [BotConfig(id="btc_d", symbol="BTC/USDT", timeframe="4h", strategy_name="donchian", params={}),
            BotConfig(id="btc_ai", symbol="BTC/USDT", timeframe="4h", strategy_name="btc_ai", params={}, name="BTC AI")]
    cfg = AppConfig("binance", tmp_path / "bot.db", tmp_path, tmp_path, 30, bots)
    storage = Storage(cfg.db_path)
    storage.load_state("btc_ai", 10_000)
    storage.save_state("btc_ai", 10_000, Position("2026-12-24T08:00:00+00:00", 100.0, 104.0, 104.0, side="short"), None)
    t = TelegramCommands("tok", cfg, storage, TelegramNotifier(None, None), set(), prices=lambda s: {"BTC/USDT": 90.0})
    assert "BTC AI (4h)" in t.respond("abone", ["ai"], "7") and storage.get_subscriber("telegram", "7")["bots"] == ["btc_ai"]
    assert t._resolve(["btc"]) == ["btc_d"]
    assert "SHORT" in t.respond("pozisyonlar", ["ai"]) and "+9.91%" in t.respond("durum", ["ai"])


def test_the_reason_and_the_notes_exist_in_english(tmp_path, eager):
    from cryptobot.ai_bot import reason
    m = market()
    w = next(t for t in expected(m).itertuples() if t.end - t.start > BAR and t.why == "stop")
    pc = Pc(tmp_path, m, w.start - BAR + 30)
    pc.at(pc.now)
    pc.storage.upsert_subscriber("telegram", "5", "tok", ["btc_ai"], "all", confirmed=True)
    pc.storage.set_chat_lang("5", "en")
    pc.at(w.start + 1)
    pc.at(w.end + 200)
    with pc.storage._conn() as c:
        sent = [r["body_text"] for r in c.execute("SELECT body_text FROM outbox ORDER BY id")]
    assert "opened" in sent[0] and "Why: a " in sent[0] and "If the stop is hit" in sent[0] and "closed" in sent[1] and "Late news" in sent[1]
    assert not set("\u00e7\u011f\u0131\u00f6\u015f\u00fc\u0130") & set("".join(sent))
    row = {"age": 5.4, "swept": 1, "trend": "none", "follow": False}
    assert reason(row, "en") == "a 5-day-old high was broken, bets on a turn back; no clear trend"


def test_the_minutes_on_the_disk_are_the_history_and_everything_since(tmp_path):
    m = market()
    feed = Replay(tmp_path, m)
    assert np.array_equal(feed.minutes(), m.m1[:feed.old])
    for now in (feed.old + 7, feed.old + 7, feed.old + 5000):                 # nothing new in between: nothing is written twice
        feed.now = now
        feed.update()
        before = feed.minutes()
        assert np.array_equal(before, m.m1[:now]) and isinstance(before.base, np.memmap)
    other = Replay(tmp_path, m)                                               # the website asks at the same time, with a file of its own
    assert np.array_equal(other.minutes(), m.m1[:other.n]) and np.array_equal(before, m.m1[:now])
