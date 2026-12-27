"""BTC only: every old wick that price trades through is a situation the learner can study.

A "line" is the tip of a 4h wick that nobody has traded through yet .
When a 4h candle trades through one, both directions are tried on paper from that candle's close, so the
learner sees what going with the break and what fading it would have earned.

Highs are handled in normal prices; lows run the same code on mirrored prices.
"""
from __future__ import annotations

import io
import zipfile
from concurrent.futures import ThreadPoolExecutor
from functools import cached_property

import numpy as np
import pandas as pd
import requests

from research.vh_lines.data import DIR, funding, load
from research.vh_lines.engine import C, DAY, H, L, O, V, daily_poc, mirror, resample
from research.vh_lines.engine2 import heikin_ashi, next_touch, second_wick

BAR = 240
MA = (120, 300, 600, 1200)            # 20, 50, 100 and 200 days of 4h closes
COST = 0.0010                         # round trip, both sides paid as taker
STOP = 2.0                            # stop distance in 4h ATR
MAX_DAYS = 60


def atr(b: np.ndarray, n: int = 14) -> np.ndarray:
    prev = np.r_[b[0, C], b[:-1, C]]
    tr = np.maximum(b[:, H], prev) - np.minimum(b[:, L], prev)
    out = tr.copy()
    for i in range(1, len(b)):
        out[i] = out[i - 1] + (tr[i] - out[i - 1]) / n
    return out


class Side:
    """One direction of the market, in prices where the swept wicks are highs and the trade is a short.

    `minutes` are the real ones for both sides; `up` = -1 turns the market upside down."""

    def __init__(self, minutes: np.ndarray, poc: np.ndarray, up: int = 1):
        self.minutes, self.up = minutes, up
        turn = (lambda x: x) if up == 1 else mirror
        self.b = turn(resample(minutes, BAR))
        self.atr = atr(self.b)
        self.ha_open, self.ha_close = heikin_ashi(turn(resample(minutes, DAY)))
        h = self.b[:, H]
        self.touch = next_touch(h)
        day = np.minimum(np.arange(len(h)) // 6, len(poc) - 1)
        a, b = poc[np.maximum(day - 1, 0)], poc[day]
        self.between = (h > np.minimum(a, b)) & (h < np.maximum(a, b)) & (day > 0)
        self.wick = (h - np.maximum(self.b[:, O], self.b[:, C])) / np.abs(h)

    @cached_property
    def m1(self) -> np.ndarray:
        """Every minute in the prices of this side. 150 MB for the mirrored one, so the live bot does without it."""
        return self.minutes if self.up == 1 else mirror(self.minutes)

    def highs(self, a: int, b: int) -> np.ndarray:
        return self.minutes[a:b, H] if self.up == 1 else -self.minutes[a:b, L]

    def paired(self, i: int, k: int) -> bool:
        """Does wick i lie between two daily volume points, with a second wick close to it, and is it four days old at bar k?"""
        if not self.between[i] or self.wick[i] <= 0.0002 or k // 6 - i // 6 < 4:
            return False
        second = second_wick(self.b[:, H], i, self.touch[i], 0.003)
        return second is not None and second < k


class Market:
    def __init__(self, t0: pd.Timestamp, m1: np.ndarray, rates: pd.Series):
        self.t0, self.m1 = t0, m1
        poc = daily_poc(m1, 24, 5)
        self.short, self.long = Side(m1, poc), Side(m1, -poc, -1)
        slots = pd.date_range(t0, periods=len(m1) // 480 + 2, freq="8h")
        self.rate = rates.reindex(slots, method="ffill").fillna(0).to_numpy()      # rate settled at minute 480 * i
        self.paid = np.r_[0, np.cumsum(self.rate)]
        c = self.short.b[:, C]
        self.votes = sum((c > pd.Series(c).rolling(w, min_periods=min(w, 300)).mean().to_numpy()).astype(int) for w in MA)
        settled = self.rate[(np.arange(len(c)) + 1) // 2]                          # known at the close of each 4h bar
        self.crowd = pd.Series(settled).rolling(18, min_periods=1).mean().to_numpy()

    def trade(self, k: int, direction: int) -> dict | None:
        """Enter at the close of 4h bar k; leave at the stop, or when the daily Heikin-Ashi candle turns."""
        s = self.long if direction == 1 else self.short
        e = BAR * (k + 1)
        if e >= len(self.m1):
            return None
        price = s.b[k, C]
        risk = STOP * s.atr[k]
        stop, last = price + risk, min(e + MAX_DAYS * DAY, len(self.m1))
        a, out, why = e, None, "time"
        while a < last:
            b = min((a // DAY + 1) * DAY, last)
            hit = np.flatnonzero(s.highs(a, b) >= stop)
            if len(hit):
                a, why = a + int(hit[0]), "stop"
                out = max(s.up * self.m1[a, O], stop)
                break
            d = b // DAY - 1
            if b % DAY == 0 and b - e >= DAY and s.ha_close[d] > s.ha_open[d]:
                a, out, why = b - 1, s.up * self.m1[b - 1, C], "heikin-ashi"
                break
            a = b
        if out is None:
            a, out = last - 1, s.up * self.m1[last - 1, C]
            why = "open" if last == len(self.m1) else why
        carry = -direction * (self.paid[a // 480 + 1] - self.paid[e // 480 + 1]) * abs(price)
        return {"start": e, "end": a, "entry": abs(price), "exit": abs(out), "why": why, "risk_pct": risk / abs(price),
                "r": (price - out + carry - COST * abs(price)) / risk}


def situations(m: Market, min_age: int = 6, first: int = 300) -> pd.DataFrame:
    """One row per (candle that swept old wicks, direction of the trade). Everything but the result is known at its close."""
    rows = []
    for side, swept in ((m.short, 1), (m.long, -1)):                 # swept = 1: an old high was traded through
        by: dict[int, list] = {}
        for i in np.flatnonzero(side.touch < len(side.b)):
            k = int(side.touch[i])
            if k - i >= min_age and k >= first:
                by.setdefault(k, []).append(int(i))
        for k, wicks in by.items():
            age = max(k - i for i in wicks) / 6
            line = "paired" if any(side.paired(i, k) for i in wicks) else "old" if age >= 4 else "new"
            for d in (1, -1):
                v = d * (m.votes[k] - 2)
                t = m.trade(k, d)
                if t:
                    rows.append({"bar": k, "swept": swept, "dir": d, "follow": d == swept, "line": line, "age": age,
                                 "trend": "with" if v >= 1 else "against" if v <= -1 else "none",
                                 "crowded": d * m.crowd[k] > 0.0001} | t)
    return pd.DataFrame(rows).sort_values(["bar", "swept", "dir"], ignore_index=True)


def btc(until: str | None = None) -> Market:
    t0, m1 = load("BTC")
    if until:
        m1 = m1[: int((pd.Timestamp(until) - t0) / pd.Timedelta(minutes=1))]
    return Market(t0, m1, funding("BTC"))


SPOT = "https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-{}.zip"


def _spot_month(m: str) -> np.ndarray:
    r = requests.get(SPOT.format(m), timeout=60)
    r.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        return pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=range(6)).to_numpy(float)


def btc_2017() -> Market:
    """Binance spot, 18 Aug 2017 - 31 Dec 2019. Funding is unknown for those years, so the usual 0.01% per 8h is charged."""
    f = DIR / "btc_spot_2017.npz"
    if not f.exists():
        with ThreadPoolExecutor(8) as ex:
            a = np.vstack(list(ex.map(_spot_month, [str(p) for p in pd.period_range("2017-08", "2019-12", freq="M")])))
        a = a[np.unique(a[:, 0], return_index=True)[1]]
        t = np.arange(pd.Timestamp("2017-08-18").value // 10**6, pd.Timestamp("2020-01-01").value // 10**6, 60_000)
        d = pd.DataFrame(a[:, 1:], index=a[:, 0].astype("int64"), columns=list("ohlcv")).reindex(t)
        print("missing minutes filled flat:", int(d["c"].isna().sum()))
        d["c"] = d["c"].ffill()
        for c in "ohl":
            d[c] = d[c].fillna(d["c"])
        np.savez(f, a=d.fillna({"v": 0}).to_numpy())
    t0 = pd.Timestamp("2017-08-18")
    m1 = np.load(f)["a"]
    return Market(t0, m1, pd.Series(0.0001, index=pd.date_range(t0, periods=len(m1) // 480 + 2, freq="8h")))
