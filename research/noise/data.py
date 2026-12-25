"""4h spot candles of 41 coins since 2017, the collapsed and delisted ones included, into data/noise/.

    python -m research.noise.data
"""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from research.ai_long.data import COINS, LAST_DAY, _get

DIR = Path(__file__).resolve().parents[2] / "data" / "noise"
H4 = 4 * 3_600_000


def fetch(coin: str) -> np.ndarray:
    rows, start = [], 0
    while True:
        b = _get("https://api.binance.com/api/v3/klines", {"symbol": f"{coin}USDT", "interval": "4h", "startTime": start, "limit": 1000})
        rows += [r[:6] for r in b if r[6] < time.time() * 1000]                # the candle still forming is dropped
        if len(b) < 1000:
            break
        start = b[-1][0] + H4
    a = np.array(rows, float)
    if coin in LAST_DAY:                                                        # the ticker was reused by something else later
        a = a[a[:, 0] < pd.Timestamp(LAST_DAY[coin], tz="UTC").timestamp() * 1000]
    return a


def load() -> dict[str, pd.DataFrame]:
    out = {}
    for c in COINS:
        a = np.load(DIR / f"{c}.npy")
        out[c] = pd.DataFrame(a[:, 1:], index=pd.to_datetime(a[:, 0], unit="ms", utc=True), columns=["open", "high", "low", "close", "volume"])
    return out


if __name__ == "__main__":
    DIR.mkdir(parents=True, exist_ok=True)
    todo = [c for c in COINS if not (DIR / f"{c}.npy").exists()]
    with ThreadPoolExecutor(6) as ex:
        for c, a in zip(todo, ex.map(fetch, todo)):
            np.save(DIR / f"{c}.npy", a)
    d = load()
    print(len(d), "coins,", sum(map(len, d.values())), "candles,", min(x.index[0] for x in d.values()), "to", max(x.index[-1] for x in d.values()))
