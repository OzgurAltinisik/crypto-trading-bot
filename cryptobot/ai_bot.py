"""The self-learning BTC model (research/btc_ai) as a live paper-trading bot.

When a 4h candle closes, the code that sat the exam runs again over every candle since 2020: it finds the situations,
fills in the report cards and says whether this one is worth a trade. Nothing is re-implemented here, so a live trade
is the trade the exam would have made. This file keeps the candles fresh, remembers the open trade, does the paper
accounting and writes the messages.

While the computer is off nothing is lost: at the next start the missed candles are worked through in order, each with
only what was known at its close, and the messages say that they are late.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from research.btc_ai.core import BAR, C, H, L, Market, situations
from research.btc_ai.learner import learn
from research.vh_lines import data

from .account import Event, Trade
from .alerts import queue_trade_alerts, render_trade_alert
from .backtest import BacktestResult
from .config import ROOT, BotConfig
from .engine import CANDLE_CLOSE_GRACE_MS, LiveBot
from .position import Position

REASON = {"stop": "STOP-LOSS", "heikin-ashi": "DAILY CANDLE", "time": "TIME LIMIT"}
LATE_MINUTES = 15
FUNDING_URL = "https://fapi.binance.com/fapi/v1/fundingRate"


def _naive(t) -> pd.Timestamp:
    """The research code counts in UTC without saying so."""
    t = pd.Timestamp(t)
    return t if t.tzinfo is None else t.tz_convert("UTC").tz_localize(None)


class Feed:
    """BTCUSDT futures by the minute: the downloaded history plus a small file with everything since.

    Minutes are counted from `t0`; `n` of them are known."""

    def __init__(self, folder: Path = ROOT / "data" / "btc_ai"):
        self.file = folder / "since.npz"
        self.t0, a = self.history()
        self.epoch = int(self.t0.timestamp()) // 60
        self.old, self.last_close = len(a), float(a[-1, C])
        self.disk, self.written = None, 0
        self.tail = np.empty((0, 5))
        if self.file.exists():
            with np.load(self.file) as z:
                first, tail = int(z["first"]), z["a"]
            if first <= self.old < first + len(tail):          # the history may have been downloaded again since
                self.tail = tail[self.old - first:]

    # --- where the numbers come from (replaced in tests) ---
    def history(self) -> tuple[pd.Timestamp, np.ndarray]:
        if not data.file("BTC").exists():
            data.download("BTC")                               # a new machine: takes a couple of minutes
        return data.load("BTC", mapped=True)

    def fetch(self, minute: int) -> np.ndarray:
        """Closed candles from `minute` on: time in ms, open, high, low, close, volume."""
        return data.live("BTC", (self.epoch + minute) * 60_000)

    def rates(self) -> pd.Series:
        """Funding settled every 8 hours, the newest from the exchange."""
        old = data.funding("BTC")
        rows, start = [], int(old.index[-1].timestamp() * 1000) + 60_000
        while True:
            r = requests.get(FUNDING_URL, params={"symbol": "BTCUSDT", "startTime": start, "limit": 1000}, timeout=30)
            r.raise_for_status()
            b = r.json()
            rows += b
            if len(b) < 1000:
                break
            start = b[-1]["fundingTime"] + 1
        if not rows:
            return old
        times = pd.to_datetime([x["fundingTime"] // 60_000 * 60_000 for x in rows], unit="ms")
        return pd.concat([old, pd.Series([float(x["fundingRate"]) for x in rows], index=times)])

    # --- use ---
    @property
    def n(self) -> int:
        return self.old + len(self.tail)

    def update(self) -> None:
        """Add the minutes that closed since the last call; one the exchange skipped becomes a flat candle, as in the history."""
        new = self.fetch(self.n)
        if not len(new):
            return
        x = pd.DataFrame(new[:, 1:], index=(new[:, 0] // 60_000).astype(int) - self.epoch, columns=list("ohlcv"))
        x = x[~x.index.duplicated()].reindex(range(self.n, int(x.index.max()) + 1))
        x["c"] = x["c"].ffill().fillna(self.last_close)
        for col in "ohl":
            x[col] = x[col].fillna(x["c"])
        self.tail = np.vstack([self.tail, x.fillna({"v": 0.0}).to_numpy()])
        self.last_close = float(self.tail[-1, C])

    def save(self) -> None:
        self.file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.file.with_name("since.tmp.npz")
        np.savez(tmp, first=self.old, a=self.tail)
        os.replace(tmp, self.file)

    def since(self, minute: int) -> np.ndarray:
        return self.tail[max(0, minute - self.old):]

    def minutes(self) -> np.ndarray:
        """Everything since 2020 in one piece. It lies in a temporary file and takes disk cache instead of 150 MB of memory."""
        if self.disk is None:
            here = self.file.parent                            # /tmp can lie in memory on Linux; on Windows the data folder may be OneDrive's
            here.mkdir(parents=True, exist_ok=True)
            self.disk = tempfile.TemporaryFile(prefix="cryptobot-", dir=None if os.name == "nt" else here)
            a = self.history()[1]
            for i in range(0, len(a), 100_000):
                np.ascontiguousarray(a[i:i + 100_000], float).tofile(self.disk)
            self.written = self.old
        self.disk.seek(0, os.SEEK_END)
        self.tail[self.written - self.old:].tofile(self.disk)
        self.disk.flush()
        self.written = self.n
        return np.asarray(np.memmap(self.disk, dtype=float, mode="r", shape=(self.n, 5)))

    def market(self, rates: pd.Series, until: int | None = None) -> Market:
        return Market(self.t0, self.minutes()[:until], rates)

    def minute(self, t) -> int:
        return int((_naive(t) - self.t0) / pd.Timedelta(minutes=1))

    def iso(self, minute: int) -> str:
        return (self.t0 + pd.Timedelta(minutes=int(minute))).tz_localize("UTC").isoformat()


def reason(t: dict, lang: str = "tr") -> str:
    """Why the model took this trade, in words."""
    if lang == "en":
        line = f"a {t['age']:.0f}-day-old {'high' if t['swept'] == 1 else 'low'} was broken"
        trend = {"with": "the trend points the same way", "against": "the trend points the other way", "none": "no clear trend"}[t["trend"]]
        return f"{line}, bets on {'the move going on' if t['follow'] else 'a turn back'}; {trend}"
    line = f"{t['age']:.0f} günlük {'tepe aşıldı' if t['swept'] == 1 else 'dip kırıldı'}"
    trend = {"with": "trend aynı yönde", "against": "trend ters yönde", "none": "trend kararsız"}[t["trend"]]
    return f"{line}, {'devamına' if t['follow'] else 'dönüşüne'} oynuyor; {trend}"


def turkish_time(iso: str) -> str:
    return (_naive(iso) + pd.Timedelta(hours=3)).strftime("%d.%m %H:%M")


def utc_time(iso: str) -> str:
    return _naive(iso).strftime("%d %b %H:%M")


class AiBot(LiveBot):
    """`last_candle` is the newest 4h candle the model has decided on; the next decision needs one more minute after a close."""

    feed: Feed | None = None        # opened on the first tick: a problem here must not stop the other bots
    failures = 0
    why = {"tr": "", "en": ""}

    @property
    def decided(self) -> int:
        """Close of that candle, in minutes."""
        return self.feed.minute(self.last_candle) + BAR

    def tick(self) -> None:
        try:
            self.feed = self.feed or Feed()
            over = (self.exchange.milliseconds() - CANDLE_CLOSE_GRACE_MS) // 60_000 - self.feed.epoch       # minutes gone by
            if self.last_candle is None:                       # first start: a candle that has already closed is not traded
                self.last_candle = self.feed.iso(over // BAR * BAR - BAR)
                self.persist()
                self.log.info("Paper trial starts; first decision after the candle that closes %s", self.feed.iso(self.decided + BAR))
            if over <= self.feed.n or not (self.account.position or over > self.decided + BAR):
                return
            self.feed.update()
            if self.feed.n > self.decided + BAR or self.stop_touched():
                self.step()
            self.failures = 0
        except requests.RequestException as e:                 # home internet: the next tick simply tries again
            self.failures += 1
            (self.log.warning if self.failures == 5 else self.log.debug)("Binance futures not reachable (%d in a row): %s", self.failures, e)

    def stop_touched(self) -> bool:
        p = self.account.position
        w = self.feed.since(self.feed.minute(p.entry_time)) if p else ()
        return len(w) > 0 and bool(w[:, H].max() >= p.stop if p.side == "short" else w[:, L].min() <= p.stop)

    def step(self) -> None:
        """Settle the open trade, then ask the model about every candle that has closed since the last one it saw."""
        f = self.feed
        rates, newest = f.rates(), (f.n - 1) // BAR * BAR      # close of the newest candle with a minute after it
        if newest % 480 == 0 and f.minute(rates.index[-1]) < newest and f.n < newest + 15:
            return                                             # the funding settled at this close is not published yet
        try:
            f.save()
        except OSError as e:                                   # e.g. OneDrive holds the file; it can be fetched again
            self.log.warning("Could not save the newest candles: %s", e)
        m = f.market(rates)
        pos = self.account.position
        if pos:
            t = m.trade(f.minute(pos.entry_time) // BAR - 1, -1 if pos.side == "short" else 1)
            if t["why"] != "open":
                self.handle([self.leave(t)])
        lines = None
        if self.account.position is None:
            d = situations(m)
            lines = int((d["bar"] == newest // BAR - 1).sum())
            for t in learn(d, self.decided + 1)[0].to_dict("records"):
                opened = self.enter(t)
                self.handle([opened] if t["why"] == "open" else [self.leave(t)])      # over already: one message is enough
        self.last_candle = f.iso(newest - BAR)
        self.persist()
        p = self.account.position
        state = f"{p.side.upper()} since {p.entry_time[:16]}" if p else "no trade" + (" (an old line was crossed)" if lines else "")
        self.log.info("%s close $%s | %s", f.iso(newest)[:16], f"{m.short.b[newest // BAR - 1, C]:,.1f}", state)

    # --- paper accounting: the exam's result in R, turned into money ---
    def enter(self, t: dict) -> Event:
        price, size = t["entry"], self.cfg.sizing
        stop = price * (1 - t["dir"] * t["risk_pct"])
        share = min(size.max_position, (size.risk_per_trade or size.max_position) / t["risk_pct"])
        pos = Position(entry_time=self.feed.iso(t["start"]), entry_price=price, stop=stop, initial_stop=stop,
                       qty=self.account.balance * share / price, side="long" if t["dir"] == 1 else "short")
        self.account.position, self.why = pos, {k: reason(t, k) for k in ("tr", "en")}
        self.last_candle = self.feed.iso(t["start"] - BAR)
        self.storage.save_signal(self.cfg.id, self.cfg.symbol, self.last_candle, "BUY" if t["dir"] == 1 else "SELL", price, True)
        return Event("open", position=pos)

    def leave(self, t: dict) -> Event:
        pos, before = self.account.position, self.account.balance
        won = t["r"] * abs(pos.entry_price - pos.initial_stop)                         # per coin, after costs and funding
        self.account.balance += pos.qty * won
        self.account.position = None
        self.last_candle = self.feed.iso(max(self.decided, t["end"] // BAR * BAR) - BAR)
        return Event("close", position=pos, trade=Trade(
            entry_time=pos.entry_time, entry_price=pos.entry_price, exit_time=self.feed.iso(t["end"] + (t["why"] != "stop")),
            exit_price=float(t["exit"]), initial_stop=pos.initial_stop, pnl_pct=won / pos.entry_price * 100, pnl_usd=pos.qty * won,
            reason=REASON[t["why"]], balance_after=self.account.balance, qty=pos.qty,
            position_pct=pos.qty * pos.entry_price / before * 100, side=pos.side))

    # --- messages ---
    def alert(self, e: Event) -> tuple[str, str, dict]:
        """(kind, time of the event, details for the shared template)."""
        if e.kind == "open":
            p, at = e.position, e.position.entry_time
            risk = abs(p.entry_price - p.stop) * p.qty
            details = {"entry_price": p.entry_price, "stop": p.stop, "side": p.side}
            share = risk / self.account.balance * 100
            notes = {"tr": ["Take profit: sabit hedef yok, günlük mum ters dönünce çıkar",
                            f"Stop olursa: -${risk:,.0f} (sanal bakiyenin %{share:.1f}'i)", f"Neden: {self.why['tr']}"],
                     "en": ["Take profit: no fixed target, it leaves when the daily candle turns",
                            f"If the stop is hit: -${risk:,.0f} ({share:.1f}% of the virtual balance)", f"Why: {self.why['en']}"]}
        else:
            t, at = e.trade, e.trade.exit_time
            s = self.storage.trade_summary(self.cfg.id)
            details = {"entry_price": t.entry_price, "exit_price": t.exit_price, "pnl_pct": t.pnl_pct, "reason": t.reason, "side": t.side}
            money = f"{'-' if t.pnl_usd < 0 else '+'}${abs(t.pnl_usd):,.0f}"
            notes = {"tr": [f"Kâr/zarar: {money} · sanal bakiye ${t.balance_after:,.0f}", f"Şimdiye kadar {s['n']} işlem, {s['wins']} kazanç"],
                     "en": [f"Profit/loss: {money} · virtual balance ${t.balance_after:,.0f}", f"So far {s['n']} trade{'' if s['n'] == 1 else 's'}, {s['wins']} won"]}
        if self.exchange.milliseconds() / 60_000 - self.feed.epoch - self.feed.minute(at) > LATE_MINUTES:
            def when(show) -> str:
                return show(at) if e.kind == "open" else f"{show(e.trade.entry_time)} - {show(at)}"
            notes["tr"].append(f"⏰ Geç haber: {when(turkish_time)} (bilgisayar ya da internet kapalıydı)")
            notes["en"].append(f"⏰ Late news: {when(utc_time)} UTC (the computer or its connection was off)")
        return ("entry" if e.kind == "open" else "exit"), at, details | {"name": self.cfg.label, "notes": notes}

    def message(self, e: Event) -> str:
        kind, _, details = self.alert(e)
        return render_trade_alert(kind, self.cfg.symbol, self.cfg.timeframe, self.cfg.id, **details).telegram

    def queue_alerts(self, e: Event) -> None:
        try:
            kind, at, details = self.alert(e)
            queue_trade_alerts(self.storage, kind, self.cfg.id, self.cfg.symbol, self.cfg.timeframe, at, **details)
        except Exception:
            self.log.exception("Queueing subscriber alerts failed")


def backtest(bot: BotConfig, start, end=None, feed: Feed | None = None) -> BacktestResult:
    """The model's own trades since `start`, still learning as it goes. 2024 onwards is the exam in research/btc_ai/SONUC.md."""
    feed = feed or Feed()
    m = feed.market(feed.rates(), feed.minute(end) if end is not None else None)
    first = feed.minute(start) // BAR
    b, size, balance = m.short.b, bot.sizing, bot.initial_balance
    equity, held, trades, done = np.empty(len(b)), np.zeros(len(b), bool), [], first
    for t in learn(situations(m), first * BAR)[0].itertuples():
        i, j = t.start // BAR, (t.end + 1) // BAR                          # 4h candles that close while the trade is open
        equity[done:i] = balance
        value = balance * min(size.max_position, (size.risk_per_trade or size.max_position) / t.risk_pct)
        equity[i:j] = balance + value * t.dir * (b[i:j, C] / t.entry - 1)
        held[i:j], done = True, max(i, j)
        if t.why == "open":
            break
        usd = value * t.r * t.risk_pct
        trades.append(Trade(entry_time=feed.iso(t.start), entry_price=t.entry, exit_time=feed.iso(t.end + (t.why != "stop")), exit_price=t.exit,
                            initial_stop=t.entry * (1 - t.dir * t.risk_pct), pnl_pct=t.r * t.risk_pct * 100, pnl_usd=usd, reason=REASON[t.why],
                            balance_after=balance + usd, qty=value / t.entry, position_pct=value / balance * 100,
                            side="long" if t.dir == 1 else "short"))
        balance += usd
    equity[done:] = balance
    index = pd.date_range(feed.t0, periods=len(b), freq="4h", tz="UTC")[first:]
    prices = pd.DataFrame(b[first:, :4], index=index, columns=["open", "high", "low", "close"]).assign(in_position=held[first:])
    return BacktestResult(bot.id, index[0], index[-1], trades, pd.Series(equity[first:], index=index, name="equity"), prices, bot.initial_balance)
