"""Who was in a hurry (taker buys minus taker sells) and how many contracts are open, per 4h bar.

    python -m research.btc_ai.flow            # downloads both once into data/vh_lines
"""
from __future__ import annotations

import io
import zipfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import requests

from research.vh_lines.data import DIR
from research.vh_lines.engine import V

from .core import BAR, Market

ARCHIVE = "https://data.binance.vision/data/"


def _csv(url: str, **kw) -> pd.DataFrame | None:
    r = requests.get(ARCHIVE + url, timeout=60)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        return pd.read_csv(z.open(z.namelist()[0]), low_memory=False, **kw)


def _taker(url: str) -> np.ndarray | None:
    x = _csv(url, header=None, usecols=[0, 9])
    if x is None:
        return None
    if isinstance(x.iloc[0, 0], str):                              # newer files have a header row
        x = x.iloc[1:]
    a = x.to_numpy(float)
    if a[0, 0] > 1e14:
        a[:, 0] //= 1000
    return a


def _aligned(parts: list, t0: pd.Timestamp, n: int) -> np.ndarray:
    a = np.vstack([p for p in parts if p is not None])
    i = ((a[:, 0] - t0.value // 10**6) // 60_000).astype(int)
    ok = (i >= 0) & (i < n)
    out = np.zeros(n, np.float32)
    out[i[ok]] = a[ok, 1]
    return out


def download(m: Market, spot: bool = False) -> None:
    last = m.t0 + pd.Timedelta(minutes=len(m.m1))
    f = DIR / ("btc_taker_2017.npy" if spot else "btc_taker.npy")
    if not f.exists():
        folder = "spot" if spot else "futures/um"
        months = pd.period_range(m.t0.strftime("%Y-%m"), "2019-12" if spot else last.to_period("M") - 1, freq="M")
        urls = [f"{folder}/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-{p}.zip" for p in months]
        if not spot:
            urls += [f"{folder}/daily/klines/BTCUSDT/1m/BTCUSDT-1m-{d:%Y-%m-%d}.zip" for d in pd.date_range(last.replace(day=1).normalize(), last)]
        with ThreadPoolExecutor(12) as ex:
            np.save(f, _aligned(list(ex.map(_taker, urls)), m.t0, len(m.m1)))
    if spot:
        return
    for a, b in (("2020-09-01", "2022-06-30"), ("2022-07-01", "2024-06-30"), ("2024-07-01", f"{last:%Y-%m-%d}")):
        g = DIR / f"btc_oi_{a[:4]}.csv"
        if not g.exists():
            days = [f"futures/um/daily/metrics/BTCUSDT/BTCUSDT-metrics-{d:%Y-%m-%d}.zip" for d in pd.date_range(a, b)]
            with ThreadPoolExecutor(24) as ex:
                x = pd.concat([p for p in ex.map(_csv, days) if p is not None])
            x["create_time"] = pd.to_datetime(x["create_time"])
            x.drop_duplicates("create_time").sort_values("create_time")[["create_time", "sum_open_interest", "count_long_short_ratio"]].to_csv(g, index=False)


class Flow:
    """Per 4h bar, known at its close. Positive numbers are buying."""

    def __init__(self, m: Market, spot: bool = False):
        n = len(m.short.b)
        taker = np.load(DIR / ("btc_taker_2017.npy" if spot else "btc_taker.npy"))[: n * BAR].astype(float)
        bought = np.pad(taker, (0, n * BAR - len(taker))).reshape(n, BAR).sum(1)
        self.volume = m.short.b[:, V]
        self.delta = 2 * bought - self.volume                      # market buys minus market sells
        self.delta[bought == 0] = 0.0                              # days the archive does not have yet
        self.cum = np.cumsum(self.delta)
        self.oi = np.full(n, np.nan)
        if not spot:
            x = pd.concat([pd.read_csv(f, parse_dates=["create_time"]) for f in sorted(DIR.glob("btc_oi_*.csv"))])
            s = x[x["sum_open_interest"] > 0].drop_duplicates("create_time").set_index("create_time")["sum_open_interest"].sort_index()
            close = m.t0 + pd.to_timedelta(np.arange(1, n + 1) * BAR, unit="min")
            self.oi = s.reindex(close, method="ffill", tolerance=pd.Timedelta("2h")).to_numpy()

    @staticmethod
    def share(x: np.ndarray, window: int = 1080) -> np.ndarray:
        """Share of the 180 days before each bar that was below x: 0.9 means higher than 90% of them."""
        w = pd.Series(x).rolling(window + 1, min_periods=181)
        return ((w.rank(method="min") - 1) / (w.count() - 1)).to_numpy()


if __name__ == "__main__":
    from .core import btc, btc_2017
    download(btc())
    download(btc_2017(), spot=True)
