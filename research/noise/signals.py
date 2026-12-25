"""Every signal of the live rule bots on any coin, with the result it would have had and what was known at its close."""
from __future__ import annotations

import numpy as np
import pandas as pd

from cryptobot import indicators as ind

FEE = 0.001                # per side, as in the live bots
WARMUP = 800               # 4h candles before the slowest average has settled
OWN = ["BTC", "ETH", "SOL"]


def donchian(df: pd.DataFrame, margin: float = 0.0, closes: int = 1, n: int = 55) -> tuple[pd.Series, pd.Series, pd.Series]:
    """(buy, sell, stop distance) of the 55/50 breakout above EMA200 with a 2 ATR stop."""
    c, atr = df["close"], ind.atr(df)
    line = df["high"].rolling(n).max().shift(1)
    above = c > line + margin * atr
    buy = above & ~above.shift(1, fill_value=False)
    if closes == 2:                                            # the next candle must close above the same line too
        buy = buy.shift(1, fill_value=False) & (c > line.shift(1))
    return buy & (c > ind.ema(c, 200)), c < df["low"].rolling(round(n * 50 / 55)).min().shift(1), 2 * atr


def ema_cross(df: pd.DataFrame, margin: float = 0.0, closes: int = 1) -> tuple[pd.Series, pd.Series, pd.Series]:
    """(buy, sell, stop distance) of the EMA 50/200 cross with RSI < 70 and an 8% stop."""
    c = df["close"]
    gap = ind.ema(c, 50) - ind.ema(c, 200)
    up = gap > margin * ind.atr(df) if margin else gap > 0
    buy = up & ~up.shift(1, fill_value=False)
    if closes == 2:
        buy = buy.shift(1, fill_value=False) & up
    return buy & (ind.rsi(c) < 70), (gap < 0) & (gap.shift(1) >= 0), 0.08 * c * (1 + FEE)


def outcomes(df: pd.DataFrame, rule, even_at: float = 0.0, **kw) -> pd.DataFrame:
    """One row per signal: the bar it came on, the bar it would have ended on and its result in R after fees."""
    buy, sell, dist = rule(df, **kw)
    o, h, l, c = (df[k].to_numpy() for k in ("open", "high", "low", "close"))
    sell, dist, rows = sell.to_numpy(), dist.to_numpy(), []
    for i in np.flatnonzero(buy.to_numpy()):
        if i < WARMUP or i + 1 >= len(c):
            continue
        entry, risk = c[i] * (1 + FEE), dist[i]
        stop, a, why = entry - risk, i + 1, "open"
        moved, end = not even_at, len(c) - 1
        while a < len(c):
            b = min(a + 400, len(c))
            hit = np.flatnonzero((l[a:b] <= stop) | sell[a:b] | (~np.array(moved) & (h[a:b] >= entry + even_at * risk)))
            if not len(hit):
                a = b
                continue
            k = a + int(hit[0])
            if l[k] <= stop:
                end, price, why = k, min(o[k], stop), "stop"
                break
            if not moved and h[k] >= entry + even_at * risk:   # as in the live account: moves at the close, counts from the next candle
                stop, moved = max(stop, entry / (1 - FEE)), True
            if sell[k]:
                end, price, why = k, c[k], "signal"
                break
            a = k + 1
        if why == "open":
            price = c[-1]
        rows.append((i, end, (price * (1 - FEE) - entry) / risk, why, risk / entry))
    return pd.DataFrame(rows, columns=["bar", "end", "r", "why", "risk"])


def play(t: pd.DataFrame, keep=None, cool: int = 0) -> np.ndarray:
    """Rows of one coin's signals that a bot holding one position at a time would really take."""
    bar, end, stopped = t["bar"].to_numpy(), t["end"].to_numpy(), (t["why"] == "stop").to_numpy()
    keep = np.ones(len(t), bool) if keep is None else np.asarray(keep, bool)
    free, taken = -1, []
    for q in range(len(t)):
        if bar[q] > free and keep[q]:
            taken.append(q)
            free = end[q] + (cool if stopped[q] else 0)
    return np.array(taken, int)


def known(df: pd.DataFrame) -> pd.DataFrame:
    """What can be said about each candle at its close."""
    c, h, l, atr = df["close"], df["high"], df["low"], ind.atr(df)
    tr, e200, line = ind.true_range(df), ind.ema(c, 200), h.rolling(55).max().shift(1)
    day = c.resample("1D").last()
    done = lambda s: s.set_axis(s.index + pd.Timedelta(days=1)).reindex(df.index + pd.Timedelta(hours=4), method="ffill").to_numpy()   # finished days only
    d50, d100, d200 = (ind.ema(day, n) for n in (50, 100, 200))
    share = atr / c
    return pd.DataFrame({
        "day_vs_ema50": done(day / d50 - 1), "day_vs_ema100": done(day / d100 - 1), "day_vs_ema200": done(day / d200 - 1),
        "day_ema50_slope": done(d50 / d50.shift(10) - 1),
        "adx": ind.adx(df), "chop": 100 * np.log10(tr.rolling(14).sum() / (h.rolling(14).max() - l.rolling(14).min())) / np.log10(14),
        "atr_rank": share.rolling(1080, min_periods=300).rank(pct=True), "atr_share": share,
        "volume": df["volume"] / df["volume"].rolling(20).mean().shift(1),
        "path": (c - c.shift(55)).abs() / c.diff().abs().rolling(55).sum(),
        "over_line": (c - line) / atr, "channel": (line - l.rolling(50).min().shift(1)) / atr, "over_ema200": (c - e200) / atr,
        "ema200_slope": (e200 - e200.shift(30)) / atr, "rsi": ind.rsi(c), "week": c / c.shift(42) - 1, "month": c / c.shift(180) - 1,
        "body": (c - df["open"]) / (h - l).replace(0, np.nan), "hour": df.index.hour.to_numpy(), "weekday": df.index.dayofweek.to_numpy()}, index=df.index)
