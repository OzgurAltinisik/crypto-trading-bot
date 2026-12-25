"""Download the research data (public endpoints, no API key) into data/ai_long/.

    python -m research.ai_long.data          # fetch what is missing
    python -m research.ai_long.data --refresh

Kept apart from the bot's own candle cache, which is never touched.
"""
from __future__ import annotations

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "ai_long"

LISTED = ("BTC ETH BNB SOL XRP ADA DOGE TRX LINK LTC BCH AVAX DOT ATOM XLM ETC UNI AAVE NEAR FIL "
          "HBAR ALGO VET ICP SUI").split()
# Well known in their day; since collapsed, delisted or faded. Leaving them out would
# teach the model that every crash recovers (survivorship bias).
FADED = "LUNA FTT SRM EOS WAVES XMR MATIC FTM OMG NEO IOTA DASH ZEC XTZ THETA MKR".split()
COINS = LISTED + FADED
# The ticker was later reused by, or relisted as, something else: keep the first life only.
LAST_DAY = {"LUNA": "2022-05-12", "FTT": "2022-11-14"}

DAY = 86_400_000


def _get(url: str, params: dict, tries: int = 5):
    for i in range(tries):
        try:
            r = requests.get(url, params=params, timeout=30)
            if r.status_code in (418, 429):          # rate limited: wait as told
                time.sleep(int(r.headers.get("Retry-After", 10)) + 1)
                continue
            r.raise_for_status()
            return r.json()
        except requests.RequestException:
            if i == tries - 1:
                raise
            time.sleep(2 ** i)
    raise RuntimeError(f"still rate limited: {url}")


def fetch_daily(coin: str) -> pd.DataFrame:
    rows, start = [], 0
    while True:
        batch = _get("https://api.binance.com/api/v3/klines",
                     {"symbol": f"{coin}USDT", "interval": "1d", "startTime": start, "limit": 1000})
        rows += batch
        if len(batch) < 1000:
            break
        start = batch[-1][0] + DAY
    df = pd.DataFrame([r[:6] + [r[6], r[7]] for r in rows],
                      columns=["time", "open", "high", "low", "close", "volume", "close_time", "quote_volume"])
    df = df[df["close_time"] < time.time() * 1000]    # drop the candle still forming
    df["time"] = pd.to_datetime(df["time"], unit="ms", utc=True)
    df = df.set_index("time").drop(columns="close_time").astype(float)
    if coin in LAST_DAY:
        df = df[: pd.Timestamp(LAST_DAY[coin], tz="UTC")]
    return df


def fetch_funding(coin: str) -> pd.Series:
    """Daily sum of funding paid by longs. Empty if there is no perpetual."""
    rows, start = [], 1_567_296_000_000
    while True:
        try:
            batch = _get("https://fapi.binance.com/fapi/v1/fundingRate",
                         {"symbol": f"{coin}USDT", "startTime": start, "limit": 1000}, tries=3)
        except requests.HTTPError:                    # unknown symbol
            break
        rows += batch
        if len(batch) < 1000:
            break
        start = batch[-1]["fundingTime"] + 1
        time.sleep(0.5)
    if not rows:
        return pd.Series(dtype=float, name="funding")
    s = pd.Series([float(r["fundingRate"]) for r in rows],
                  index=pd.to_datetime([r["fundingTime"] for r in rows], unit="ms", utc=True))
    return s.resample("1D").sum().rename("funding")


def fetch_fear_greed() -> pd.Series:
    d = _get("https://api.alternative.me/fng/", {"limit": 0})["data"]
    s = pd.Series([float(x["value"]) for x in d],
                  index=pd.to_datetime([int(x["timestamp"]) for x in d], unit="s", utc=True).normalize())
    return s[~s.index.duplicated()].sort_index().rename("fng")


def fetch_mvrv() -> pd.Series:
    out, url = [], "https://community-api.coinmetrics.io/v4/timeseries/asset-metrics"
    params = {"assets": "btc", "metrics": "CapMVRVCur", "frequency": "1d", "page_size": 10000,
              "start_time": "2017-01-01"}
    d = _get(url, params)
    out += d["data"]
    s = pd.Series([float(x["CapMVRVCur"]) for x in out], index=pd.to_datetime([x["time"] for x in out], utc=True))
    return s.sort_index().rename("mvrv")


def _save(name: str, fn, refresh: bool) -> str:
    f = DATA / f"{name}.csv"
    if f.exists() and not refresh:
        return f"{name}: cached"
    fn().to_csv(f)
    return f"{name}: ok"


def download(refresh: bool = False) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    jobs = [(f"day_{c}", lambda c=c: fetch_daily(c)) for c in COINS]
    jobs += [("fng", fetch_fear_greed), ("mvrv", fetch_mvrv)]
    with ThreadPoolExecutor(6) as ex:
        for msg in ex.map(lambda j: _save(*j, refresh), jobs):
            print(msg, flush=True)
    # the funding endpoint allows 500 calls / 5 min per IP: fewer workers
    with ThreadPoolExecutor(3) as ex:
        for msg in ex.map(lambda c: _save(f"fund_{c}", lambda: fetch_funding(c), refresh), COINS):
            print(msg, flush=True)


def _read(name: str) -> pd.DataFrame:
    df = pd.read_csv(DATA / f"{name}.csv", index_col=0)
    df.index = pd.to_datetime(df.index, utc=True)
    return df


def load() -> dict:
    return {
        "daily": {c: _read(f"day_{c}") for c in COINS},
        "funding": {c: _read(f"fund_{c}").iloc[:, 0].astype(float) for c in COINS},
        "fng": _read("fng").iloc[:, 0],
        "mvrv": _read("mvrv").iloc[:, 0],
    }


if __name__ == "__main__":
    download("--refresh" in sys.argv)
