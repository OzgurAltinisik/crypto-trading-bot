"""USDT perpetuals, 1-minute candles since 2020, from Binance's public archive.

    python -m research.vh_lines.data BTC      # writes data/vh_lines/btc_1m.npz
"""
from __future__ import annotations

import io
import struct
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests

DIR = Path(__file__).resolve().parents[2] / "data" / "vh_lines"
COLS = ["time", "open", "high", "low", "close", "volume"]
ARCHIVE = "https://data.binance.vision/data/futures/um/monthly/klines/{0}USDT/1m/{0}USDT-1m-{1}.zip"
MIN = 60_000


def month(coin: str, m: str) -> np.ndarray | None:
    r = requests.get(ARCHIVE.format(coin, m), timeout=60)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        df = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=range(6), low_memory=False)
    if isinstance(df.iloc[0, 0], str):                     # newer files have a header row
        df = df.iloc[1:]
    a = df.to_numpy(float)
    if a[0, 0] > 1e14:                                     # microseconds in some newer files
        a[:, 0] //= 1000
    return a


def live(coin: str, start: int, end: int | None = None) -> np.ndarray:
    rows = []
    while True:
        r = requests.get("https://fapi.binance.com/fapi/v1/klines", timeout=30,
                         params={"symbol": f"{coin}USDT", "interval": "1m", "startTime": start, "limit": 1500,
                                 **({"endTime": end} if end else {})})
        r.raise_for_status()
        b = r.json()
        rows += [x[:6] for x in b]
        if len(b) < 1500:
            break
        start = b[-1][0] + MIN
    return np.array(rows if end else rows[:-1], float).reshape(-1, 6)     # the newest candle is still open


def file(coin: str) -> Path:
    return DIR / f"{coin.lower()}_1m.npz"


def download(coin: str) -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    now = pd.Timestamp.now(tz="UTC")
    months = [p.strftime("%Y-%m") for p in pd.period_range("2020-01", now.strftime("%Y-%m"), freq="M")]
    with ThreadPoolExecutor(8) as ex:
        parts = [a for a in ex.map(lambda m: month(coin, m), months) if a is not None]
    a = np.vstack(parts)
    a = np.vstack([a, live(coin, int(a[-1, 0]) + MIN)])
    a = a[np.argsort(a[:, 0], kind="stable")]
    a = a[np.r_[True, np.diff(a[:, 0]) > 0]]
    midnight = -(-a[0, 0] // (1440 * MIN)) * 1440 * MIN       # the engine counts days from midnight UTC
    a = a[a[:, 0] >= midnight]
    # a missing minute becomes a flat candle with no volume, so bar i is always minute i
    t = np.arange(a[0, 0], a[-1, 0] + MIN, MIN)
    df = pd.DataFrame(a, columns=COLS).set_index("time").reindex(t)
    gone = df.index[df["close"].isna()].to_numpy()             # days the archive lacks but the API still has
    for g in np.split(gone, np.flatnonzero(np.diff(gone) > MIN) + 1) if len(gone) else []:
        x = live(coin, int(g[0]), int(g[-1]))
        df.loc[x[:, 0], COLS[1:]] = x[:, 1:]
    missing = int(df["close"].isna().sum())
    df["close"] = df["close"].ffill()
    for c in ("open", "high", "low"):
        df[c] = df[c].fillna(df["close"])
    df["volume"] = df["volume"].fillna(0)
    np.savez(file(coin), t0=np.int64(t[0]), a=df[COLS[1:]].to_numpy())
    print(f"{coin}: {len(df):,} minutes, {len(gone)} from the API, {missing} filled flat, {pd.Timestamp(t[0], unit='ms')} -> {pd.Timestamp(t[-1], unit='ms')}")


def funding(coin: str) -> pd.Series:
    """Funding settled every 8 hours, kept in data/vh_lines/<coin>_funding.csv."""
    f = DIR / f"{coin.lower()}_funding.csv"
    if not f.exists():
        rows, start = [], 1577836800000                       # 2020-01-01
        while True:
            r = requests.get("https://fapi.binance.com/fapi/v1/fundingRate", timeout=30,
                             params={"symbol": f"{coin}USDT", "startTime": start, "limit": 1000})
            r.raise_for_status()
            b = r.json()
            rows += [(int(x["fundingTime"]) // MIN * MIN, float(x["fundingRate"])) for x in b]
            if len(b) < 1000:
                break
            start = b[-1]["fundingTime"] + 1
        pd.DataFrame(rows, columns=["time", "rate"]).to_csv(f, index=False)
    d = pd.read_csv(f)
    return pd.Series(d["rate"].to_numpy(), index=pd.to_datetime(d["time"], unit="ms"))


def load(coin: str = "BTC", mapped: bool = False) -> tuple[pd.Timestamp, np.ndarray]:
    """`mapped`: the candles stay in the file and only what is read comes into memory."""
    z = np.load(file(coin))
    return pd.Timestamp(int(z["t0"]), unit="ms"), stored(file(coin), "a.npy") if mapped else z["a"]


def stored(path: Path, name: str) -> np.ndarray:
    """An array inside an uncompressed .npz (np.savez), read-only and straight from the disk."""
    with zipfile.ZipFile(path) as z:
        info = z.getinfo(name)
        if info.compress_type != zipfile.ZIP_STORED:
            return np.load(path)[name.removesuffix(".npy")]
    with open(path, "rb") as f:
        f.seek(info.header_offset + 26)
        f.seek(info.header_offset + 30 + sum(struct.unpack("<HH", f.read(4))))       # the file name and the extra field stand before the data
        version = np.lib.format.read_magic(f)
        shape, fortran, dtype = (np.lib.format.read_array_header_1_0 if version == (1, 0) else np.lib.format.read_array_header_2_0)(f)
        return np.asarray(np.memmap(f, dtype=dtype, mode="r", offset=f.tell(), shape=shape, order="F" if fortran else "C"))


if __name__ == "__main__":
    download(sys.argv[1] if len(sys.argv) > 1 else "BTC")
