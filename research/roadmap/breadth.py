"""Does trend following get calmer with more markets? Plan: PLAN.md, part B. No settings are searched.

    python -m research.roadmap.breadth
"""
from __future__ import annotations

import time

import numpy as np
import pandas as pd
import requests

from research.noise.data import load
from research.noise.signals import FEE, OWN, donchian, outcomes

from .best_of_list import DIR

ETF = {"GLD": "altın", "SLV": "gümüş", "CPER": "bakır", "USO": "petrol", "UNG": "doğalgaz", "CORN": "mısır", "WEAT": "buğday", "SOYB": "soya", "SPY": "S&P 500", "QQQ": "Nasdaq",
       "EWJ": "Japonya", "EWG": "Almanya", "IEF": "ABD tahvili", "FXE": "EUR/USD", "FXY": "JPY/USD", "FXB": "GBP/USD"}
BUDGET = 0.015                                                 # each live bot risks 1.5% of its own third of the money


def steps(df: pd.DataFrame, t: pd.DataFrame, allowed=None) -> tuple[pd.Series, pd.Series]:
    """Result in R per 4h candle, marked to market, for the signals the bot takes (one position at a time), and where trades begin."""
    c, out, free = df["close"].to_numpy(), np.zeros(len(df)), -1
    begin = np.zeros(len(df), bool)
    for x in t.itertuples():
        if x.bar <= free or (allowed is not None and not allowed[x.bar]):
            continue
        free, entry = x.end, c[x.bar] * (1 + FEE)
        risk = entry * x.risk
        path = (c[x.bar:x.end + 1] - entry) / risk
        path[-1] = x.r                                         # the last step lands on the real exit, fees included
        out[x.bar:x.end + 1] += np.diff(np.r_[0.0, path])
        begin[x.bar] = True
    return pd.Series(out, index=df.index), pd.Series(begin, index=df.index)


def account(r: pd.DataFrame, begin: pd.DataFrame, share: float) -> pd.Series:
    """Daily value of one account that puts `share` of what it has at that moment at risk whenever a trade begins."""
    x, b = r.fillna(0).to_numpy(), begin.reindex(r.index).fillna(False).to_numpy(bool)
    value, unit, out = 1.0, np.zeros(x.shape[1]), np.empty(len(x))
    for i in range(len(x)):
        if b[i].any():
            unit[b[i]] = share * value
        value += unit @ x[i]
        out[i] = value
    return pd.Series(out, index=r.index).resample("1D").last().ffill()


def tell(eq: pd.Series) -> dict:
    years = (eq.index[-1] - eq.index[0]).days / 365.25
    a, dd = (eq.iloc[-1] / eq.iloc[0]) ** (1 / years) - 1, (eq / eq.cummax() - 1).min()
    return {"a": a, "dd": dd, "ratio": a / -dd}


def crypto(n: int, data: dict, sig: dict, rank: pd.DataFrame) -> pd.Series:
    """The live Donchian rule on the `n` coins with the most trading of the last 90 days, known at that moment. Same total risk for every n."""
    parts = {c: steps(df, sig[c], (rank[c].reindex(df.index).to_numpy() <= n) if n else np.full(len(df), c in OWN)) for c, df in data.items()}
    return account(pd.concat({c: a for c, (a, _) in parts.items()}, axis=1), pd.concat({c: b for c, (_, b) in parts.items()}, axis=1), BUDGET / (n or 3))


def fund(sym: str) -> pd.DataFrame:
    f = DIR / f"{sym}.csv"
    if not f.exists():
        r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", headers={"User-Agent": "Mozilla/5.0 (research script)"}, timeout=30,
                         params={"period1": 1230768000, "period2": int(time.time()), "interval": "1d"}).json()["chart"]["result"][0]
        q, adj = pd.DataFrame(r["indicators"]["quote"][0]), np.array(r["indicators"]["adjclose"][0]["adjclose"], float)
        q.index = pd.to_datetime(r["timestamp"], unit="s", utc=True).normalize()
        q[["open", "high", "low", "close"]] = q[["open", "high", "low", "close"]].mul(adj / q["close"].to_numpy(float), axis=0)      # dividends and splits included
        DIR.mkdir(parents=True, exist_ok=True)
        q[["open", "high", "low", "close"]].dropna().to_csv(f)
        time.sleep(0.3)
    return pd.read_csv(f, index_col=0, parse_dates=True)


def turtle(df: pd.DataFrame, cost: float = 0.05) -> tuple[pd.Series, pd.Series]:
    """55-day breakout, 20-day exit, 2 ATR stop, long and short; result in R per day, and where trades begin."""
    o, h, l, c = (df[k].to_numpy() for k in ("open", "high", "low", "close"))
    prev = np.r_[c[0], c[:-1]]
    atr = pd.Series(np.maximum(h, prev) - np.minimum(l, prev)).ewm(alpha=1 / 20, adjust=False).mean().to_numpy()
    roll = lambda x, n, f: getattr(pd.Series(x).rolling(n), f)().shift(1).to_numpy()
    hi, lo, xl, xh = roll(h, 55, "max"), roll(l, 55, "min"), roll(l, 20, "min"), roll(h, 20, "max")
    side, out, begin = 0, np.zeros(len(c)), np.zeros(len(c), bool)
    for i in range(60, len(c)):
        if side:
            risk, stop = 2 * at, entry - side * 2 * at
            hit = l[i] <= stop if side == 1 else h[i] >= stop
            leave = c[i] < xl[i] if side == 1 else c[i] > xh[i]
            price = (min(o[i], stop) if side == 1 else max(o[i], stop)) if hit else c[i]
            out[i] = side * (price - c[i - 1]) / risk
            if hit or leave:
                out[i] -= cost / 2
                side = 0
        if not side and (c[i] > hi[i] or c[i] < lo[i]):
            side, entry, at = (1 if c[i] > hi[i] else -1), c[i], atr[i]
            out[i] -= cost / 2
            begin[i] = True
    return pd.Series(out, index=df.index), pd.Series(begin, index=df.index)


def main() -> None:
    data = load()
    sig = {c: outcomes(df, donchian) for c, df in data.items()}
    money = pd.concat({c: (df["close"] * df["volume"]).rolling(540, min_periods=180).mean() for c, df in data.items()}, axis=1)
    rank = money.rank(axis=1, ascending=False)
    spans = {"2019-2023": ("2019-01-01", "2023-12-31"), "2024-2026": ("2024-01-01", "2026-12-22")}
    say = lambda r: " | ".join(f"{k}: {t['a']:+5.1%} a year, fall {t['dd']:.0%}, ratio {t['ratio']:.2f}" for k, (s, e) in spans.items() for t in [tell(r[s:e])])
    base = crypto(0, data, sig, rank)
    print("## more coins, same total risk")
    print(f"{'BTC+ETH+SOL (live)':34} {say(base)}")
    for n in (3, 5, 10, 20):
        print(f"{f'the {n} most traded coins':34} {say(crypto(n, data, sig, rank))}")
    t = {s: turtle(fund(s)) for s in ETF}
    r = pd.concat({s: a for s, (a, _) in t.items()}, axis=1).fillna(0)["2010-01-01":]
    begin = pd.concat({s: b for s, (_, b) in t.items()}, axis=1).reindex(r.index)
    print("\n## outside crypto, 55/20 rule, 16 markets")
    for s in ETF:
        x = r[s]
        print(f"{ETF[s]:12} 2010-2018 {x[:'2018'].sum():+6.1f}R | 2019-2023 {x['2019':'2023'].sum():+6.1f}R | 2024-2026 {x['2024':].sum():+6.1f}R")
    other = account(r, begin, 0.0025)
    old = tell(other["2010-01-01":"2018-12-31"])
    print(f"{'all 16, 0.25% risk each':34} 2010-2018: {old['a']:+5.1%} a year, fall {old['dd']:.0%}, ratio {old['ratio']:.2f} | {say(other)}")
    day = pd.concat([base, other], axis=1).ffill().pct_change().fillna(0)["2019":]
    print("weekly correlation with the crypto bots:", round(day.resample("W").sum().corr().iloc[0, 1], 2))
    print(f"{'crypto bots alone':34} {say((1 + day.iloc[:, 0]).cumprod())}")
    print(f"{'half crypto + half the others':34} {say((1 + day.mean(axis=1)).cumprod())}")
    print(f"{'both at full size':34} {say((1 + day.sum(axis=1)).cumprod())}")


if __name__ == "__main__":
    main()
