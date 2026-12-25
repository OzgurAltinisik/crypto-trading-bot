"""The "60% in one trade" video shows the best rows of a list of hundreds of coins and timeframes. The same rules on the same rows, before and after it.

    python -m research.roadmap.best_of_list
"""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import requests

from cryptobot import indicators as ind
from research.noise.data import DIR as NOISE

DIR = NOISE.parent / "roadmap"

# first rows of the list in the video (4 December 2024): coin, minutes, net profit % and trades as shown
ROWS = [("ORDI", 45, 218, 106), ("ZRX", 60, 208, 167), ("BICO", 120, 204, 88), ("ILV", 120, 202, 93), ("FTM", 60, 198, 162), ("C98", 60, 197, 172),
        ("GRT", 120, 194, 92), ("CORE", 60, 192, 78), ("AAVE", 120, 189, 78), ("CHR", 60, 188, 167), ("DUSK", 120, 185, 91), ("SOL", 120, 182, 87)]
START, VIDEO = pd.Timestamp("2023-05-01", tz="UTC"), pd.Timestamp("2024-12-04", tz="UTC")
SIZE, FEE = 10_000.0, 0.0006                                   # fixed position and commission, as in the video


def candles(coin: str, minutes: int) -> pd.DataFrame | None:
    step = 15 if minutes == 45 else minutes
    f = DIR / f"{coin}_{step}.npy"
    if f.exists():
        rows = np.load(f)
    else:
        rows = download(coin, step)
        DIR.mkdir(parents=True, exist_ok=True)
        np.save(f, rows)
    if not len(rows):                                          # delisted since
        return None
    df = pd.DataFrame(rows[:, 1:], index=pd.to_datetime(rows[:, 0], unit="ms", utc=True), columns=["open", "high", "low", "close", "volume"])[START:]
    df = df[~df.index.duplicated()]
    return df if step == minutes else df.resample(f"{minutes}min").agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna()


def download(coin: str, step: int) -> np.ndarray:
    rows, end = [], int(time.time() * 1000)
    while end > START.timestamp() * 1000:
        r = requests.get("https://api.bybit.com/v5/market/kline", timeout=30,
                         params={"category": "linear", "symbol": f"{coin}USDT", "interval": step, "limit": 1000, "end": end}).json()
        if r.get("retCode"):                                   # too many requests: wait, or the list would end here
            if "symbol" in r.get("retMsg", "").lower():
                break
            time.sleep(1.5)
            continue
        b = r["result"]["list"]
        rows += b
        if len(b) < 1000:
            break
        end = int(b[-1][0]) - 1
    return np.array([x[:6] for x in rows], float)[::-1]


def alma(x: pd.Series, n: int = 20, offset: float = 0.85, sigma: float = 6.0) -> pd.Series:
    w = np.exp(-((np.arange(n) - offset * (n - 1)) ** 2) / (2 * (n / sigma) ** 2))
    return pd.Series(np.convolve(x.to_numpy(), (w / w.sum())[::-1], "full")[: len(x)], index=x.index).where(np.arange(len(x)) >= n)


def trades(df: pd.DataFrame) -> pd.DataFrame:
    """EMA 12/26 cross with volume above average, close beyond ALMA 20, ADX above 20; stop 3 ATR, target twice that, long and short."""
    c = df["close"]
    gap = ind.ema(c, 12) - ind.ema(c, 26)
    ok = (ind.adx(df) > 20) & (df["volume"] > df["volume"].rolling(6).mean())
    long = ((gap > 0) & (gap.shift(1) <= 0) & (c > alma(c)) & ok).to_numpy()
    short = ((gap < 0) & (gap.shift(1) >= 0) & (c < alma(c)) & ok).to_numpy()
    p, h, l, atr, free, out = c.to_numpy(), df["high"].to_numpy(), df["low"].to_numpy(), ind.atr(df).to_numpy(), -1, []
    for i in np.flatnonzero(long | short):
        if i <= free or i < 60:
            continue
        d, risk = (1 if long[i] else -1), 3 * atr[i]
        lost, won = (l[i + 1:] <= p[i] - risk, h[i + 1:] >= p[i] + 2 * risk) if d == 1 else (h[i + 1:] >= p[i] + risk, l[i + 1:] <= p[i] - 2 * risk)
        a, b = (int(np.argmax(x)) if x.any() else 1 << 30 for x in (lost, won))
        if min(a, b) == 1 << 30:
            break
        free = i + 1 + min(a, b)
        out.append((df.index[i], (-risk if a <= b else 2 * risk) / p[i] - 2 * FEE))
    return pd.DataFrame(out, columns=["time", "gain"])


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as ex:
        data = list(ex.map(lambda x: candles(*x[:2]), ROWS))
    tot = []
    for (coin, minutes, shown, n), df in zip(ROWS, data):
        if df is None:
            print(f"{coin:5} {minutes:3}m | list says {shown:+}% in {n} trades | no longer traded on the exchange")
            continue
        t = trades(df)
        a, b = t[t["time"] < VIDEO]["gain"], t[t["time"] >= VIDEO]["gain"]
        tot.append((a.sum(), b.sum(), len(b)))
        print(f"{coin:5} {minutes:3}m | list says {shown:+}% in {n} trades | my copy of the rules until the video {a.sum():+.0%} in {len(a):3} ({(a > 0).mean():.0%} won) | after it {b.sum():+.0%} in {len(b):3} trades"
              f"{f' ({(b > 0).mean():.0%} won)' if len(b) else ''} | data {df.index[0]:%m.%Y} - {df.index[-1]:%m.%Y}")
    a = np.array(tot)
    print(f"average of the {len(a)} rows: until the video {a[:, 0].mean():+.0%}, after it {a[a[:, 2] > 20, 1].mean():+.0%}; rows that made money after it: {(a[a[:, 2] > 20, 1] > 0).sum()} of {(a[:, 2] > 20).sum()}")
