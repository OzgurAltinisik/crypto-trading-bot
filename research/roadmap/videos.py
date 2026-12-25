"""What happened to the claims of the videos after they were published? Plan: PLAN.md, part A.

    python -m research.roadmap.videos chandelier | oi | live
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from cryptobot.exams import chandelier
from research.noise.data import load
from research.noise.signals import FEE, OWN, donchian

BARS = 365.25 * 6


def donchian_state(df: pd.DataFrame) -> np.ndarray:
    """The live rule with the whole balance, for a fair comparison (2 ATR stop included)."""
    buy, sell, dist = (x.to_numpy() for x in donchian(df))
    c, low, held, stop, out = df["close"].to_numpy(), df["low"].to_numpy(), False, 0.0, np.zeros(len(df))
    for i in range(len(c)):
        if held and (low[i] <= stop or sell[i]):
            held = False
        elif not held and buy[i]:
            held, stop = True, c[i] * (1 + FEE) - dist[i]
        out[i] = held
    return out


def account(df: pd.DataFrame, state: np.ndarray, start: str, end: str | None = None) -> dict:
    """Whole balance in or out at the close, 0.1% per side."""
    r = df["close"].pct_change().fillna(0).to_numpy() * np.r_[0, state[:-1]]
    r = pd.Series(r - np.abs(np.diff(np.r_[0, state])) * FEE, index=df.index)[start:end]
    eq = (1 + r).cumprod()
    hold = df["close"][start:end]
    years = len(r) / BARS
    return {"times": eq.iloc[-1], "a_year": eq.iloc[-1] ** (1 / years) - 1, "fall": (eq / eq.cummax() - 1).min(), "sharpe": r.mean() / r.std() * BARS ** 0.5 if r.std() else np.nan,
            "hold": hold.iloc[-1] / hold.iloc[0], "hold_fall": (hold / hold.cummax() - 1).min(), "r": r}


def show_chandelier() -> None:
    data = load()
    text = lambda a: f"x{a['times']:.2f} ({a['a_year']:+.0%} a year), fall {a['fall']:.0%}, sharpe {a['sharpe']:.2f}"
    for period, (s, e) in {"in the video (06.2018 - 01.2025)": ("2018-06-01", "2025-01-31"), "after the video (02.2025 - today)": ("2025-02-01", None)}.items():
        print(f"\n## {period}")
        for coin in OWN:
            df = data[coin]
            a, d = account(df, chandelier(df), s, e), account(df, donchian_state(df), s, e)
            print(f"{coin}: chandelier 20/5 {text(a)} | our Donchian, whole balance {text(d)} | holding x{a['hold']:.2f}, fall {a['hold_fall']:.0%} | together move {a['r'].resample('W').sum().corr(d['r'].resample('W').sum()):.2f}")
        near = [(n, m, account(data["BTC"], chandelier(data["BTC"], n, m), s, e)) for n in (10, 15, 20, 25, 30) for m in (3.0, 4.0, 5.0, 6.0)]
        x = sorted(a["times"] for *_, a in near)
        rest = [account(df, chandelier(df), s, e) for c, df in data.items() if df.index[-1] > pd.Timestamp("2026-12-01", tz="UTC") and df.index[0] < pd.Timestamp(s, tz="UTC") + pd.Timedelta(days=900)]
        print(f"BTC, 20 settings around it: x{x[0]:.2f} - x{x[-1]:.2f}, median x{np.median(x):.2f} | {len(rest)} coins with 20/5: median x{np.median([a['times'] for a in rest]):.2f}, made money on {np.mean([a['times'] > 1 for a in rest]):.0%}")


def show_oi() -> None:
    """The three patterns of the playlist on BTC, 4h candles, Binance open interest in coins (his advice)."""
    from research.btc_ai.core import btc
    from research.btc_ai.flow import Flow
    m = btc()
    f, b = Flow(m), m.short.b
    o, h, l, c = b.T[:4]
    t = m.t0 + pd.to_timedelta((np.arange(len(c)) + 1) * 4, unit="h")
    s = lambda x: pd.Series(x)
    oi4 = f.share(np.r_[np.nan, f.oi[1:] / f.oi[:-1] - 1])
    oi24, oi5d = (f.share(np.r_[np.full(n, np.nan), f.oi[n:] / f.oi[:-n] - 1]) for n in (6, 30))
    push = f.share(f.delta / np.maximum(f.volume, 1e-9))
    top, bottom = s(h).rolling(30).max().shift(1).to_numpy(), s(l).rolling(30).min().shift(1).to_numpy()        # five-day range before the candle
    move24, width = f.share(np.r_[np.full(6, np.nan), np.abs(c[6:] / c[:-6] - 1)]), f.share(((s(h).rolling(30).max() - s(l).rolling(30).min()) / s(c)).to_numpy())
    place = (c - s(l).rolling(42).min().to_numpy()) / (s(h).rolling(42).max() - s(l).rolling(42).min()).to_numpy()
    ma = s(c).rolling(300).mean().to_numpy()
    patterns = {                                                     # (+1 long, -1 short)
        "stop hunt: range low taken, open interest and delta collapse -> long": np.where((l < bottom) & (oi4 <= .05) & (push <= .1), 1, 0),
        "   the same in an uptrend (his favourite)": np.where((l < bottom) & (oi4 <= .05) & (push <= .1) & (c > ma), 1, 0),
        "stop hunt mirrored: range high taken, open interest collapses -> short": np.where((h > top) & (oi4 <= .05) & (push >= .9), -1, 0),
        "trap at the top: open interest jumps in a day, price stands still -> short": np.where((oi24 >= .9) & (move24 <= .4) & (place >= .75), -1, 0),
        "trap at the bottom: the same -> long": np.where((oi24 >= .9) & (move24 <= .4) & (place <= .25), 1, 0),
        "breakout: narrow range, open interest built up, close outside -> follow": np.where((np.r_[np.nan, width[:-1]] <= .3) & (np.r_[np.nan, oi5d[:-1]] >= .7), np.where(c > top, 1, np.where(c < bottom, -1, 0)), 0)}
    first = int(np.argmax(np.isfinite(oi4)))
    new = np.asarray(t >= pd.Timestamp("2024-01-01"))
    for name, d in patterns.items():
        hits, last = [], -99
        for k in np.flatnonzero(d):
            if k >= first and k - last >= 6 and k + 30 < len(c):      # one signal a day at most
                hits.append(k)
                last = k
        hits = np.array(hits)
        line = [f"{name:78} {len(hits):3} times"]
        for days in (1, 3, 5):
            n = days * 6
            fwd = lambda k, sg: sg * (c[k + n] / c[k] - 1) * 100
            usual = np.array([fwd(np.arange(first, len(c) - n), 1).mean() * np.sign(d[hits].sum() or 1)])
            r = fwd(hits, d[hits])
            line.append(f"{days}d {r.mean():+.1f}% (usually {usual[0]:+.1f}), right {np.mean(r > 0):.0%}, t {r.mean() / (r.std() / len(r) ** .5):+.1f}, 20-23 {r[~new[hits]].mean():+.1f} 24-26 {r[new[hits]].mean():+.1f}")
        print(" | ".join(line))
    big = np.flatnonzero((oi24 >= .95) & (width <= .4))
    big = big[(big >= first) & (big + 24 < len(c))]
    size = lambda k: np.array([(h[i + 1:i + 25].max() - l[i + 1:i + 25].min()) / c[i] * 100 for i in k])
    calm = np.flatnonzero((oi24 < .95) & (width <= .4))
    calm = calm[(calm >= first) & (calm + 24 < len(c))]
    print(f"'open interest jumps in a quiet range, so a big move is coming': range of the next 4 days {size(big).mean():.1f}% after {len(big)} such candles, {size(calm).mean():.1f}% after other quiet candles")


def show_live() -> None:
    import requests
    for sym, note in (("ALGOUSDT", "long, 5x"), ("ENAUSDT", "long, 5x"), ("BTCUSDT", "long")):
        r = requests.get("https://api.binance.com/api/v3/klines", params={"symbol": sym, "interval": "1h", "startTime": int(pd.Timestamp("2026-12-11 01:00", tz="UTC").timestamp() * 1000), "limit": 1000}, timeout=20).json()
        a = np.array([x[1:5] for x in r], float)
        p = a[0, 0]
        print(f"{sym} {note}: {p:g} during the stream, now {a[-1, 3]:g} ({a[-1, 3] / p - 1:+.1%}); on the way at worst {a[:, 2].min() / p - 1:+.1%}, at best {a[:, 1].max() / p - 1:+.1%}")


if __name__ == "__main__":
    {"chandelier": show_chandelier, "oi": show_oi, "live": show_live}[sys.argv[1]]()
