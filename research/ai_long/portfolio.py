"""Turn a list of trades into one account with limited money. Rules: PROTOKOL.md."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .dataset import FEE, SLIP, STOP_ATR

RISK, MAX_SHARE, MAX_OPEN = 0.015, 0.20, 5
DEFAULT_FUNDING = 0.0003      # per day, for days before the coin had a perpetual


def simulate(trades: pd.DataFrame, daily: dict, start, end, order: str, leverage: float = 1.0,
             funding: dict | None = None) -> tuple[pd.Series, pd.DataFrame]:
    """Daily equity (starts at 1.0) and the trades actually taken.

    Entries fill at the open, so a slot freed during day D is usable from D+1.
    `leverage` scales risk and size; with leverage > 1 longs also pay funding."""
    days = pd.date_range(start, end, freq="1D", tz="UTC")
    live = trades[(trades["entry"] >= days[0]) & (trades["entry"] <= days[-1])]
    by_entry: dict = {}
    for t in live.sort_values(order, ascending=False, kind="stable").itertuples():
        by_entry.setdefault(t.entry, []).append(t)
    coins = live["coin"].unique()
    close = {c: daily[c]["close"].reindex(days).ffill().to_numpy() for c in coins}
    opens = {c: daily[c]["open"].reindex(days).to_numpy() for c in coins}
    rates = {c: (funding or {}).get(c, pd.Series(dtype=float)).reindex(days).fillna(DEFAULT_FUNDING).to_numpy()
             for c in coins} if leverage > 1 else {}
    cash, equity, open_, taken, curve = 1.0, 1.0, {}, [], []
    for i, day in enumerate(days):
        for t in by_entry.get(day, ()):
            if len(open_) >= MAX_OPEN or t.coin in open_:
                continue
            entry = opens[t.coin][i] * (1 + SLIP)
            stop_share = STOP_ATR * t.atr / entry
            used = sum(p["size"] for p in open_.values())
            size = min(RISK * leverage * equity / stop_share, MAX_SHARE * leverage * equity, leverage * equity - used)
            if size <= 0.01 * equity or (leverage > 1 and stop_share > 0.8 / leverage):
                continue
            open_[t.coin] = {"size": size, "entry": entry, "exit": t.exit, "net": t.net, "fund": 0.0, "row": t}
        for coin in list(open_):
            p = open_[coin]
            if leverage > 1:
                p["fund"] += p["size"] * close[coin][i] / p["entry"] * rates[coin][i]
            if p["exit"] <= day:
                pnl = p["size"] * p["net"] - p["fund"]
                cash += pnl
                taken.append({"coin": coin, "entry": p["row"].entry, "exit": day, "R": p["row"].R,
                              "net": p["net"], "pnl": pnl, "reason": p["row"].reason})
                del open_[coin]
        equity = cash + sum(p["size"] * (close[c][i] / p["entry"] - 1 - FEE) - p["fund"] for c, p in open_.items())
        curve.append(equity)
    return pd.Series(curve, index=days), pd.DataFrame(taken)


def stats(eq: pd.Series) -> dict:
    eq = pd.concat([pd.Series([1.0], index=[eq.index[0] - pd.Timedelta(days=1)]), eq / 1.0])
    ret, dd = eq.iloc[-1] - 1, (eq / eq.cummax() - 1).min()
    r = eq.pct_change().dropna()
    years = len(r) / 365.25
    cagr = max(1 + ret, 1e-9) ** (1 / years) - 1
    return {"return": ret, "cagr": cagr, "max_dd": dd, "calmar": cagr / abs(dd) if dd < 0 else np.nan,
            "sharpe": r.mean() / r.std() * np.sqrt(365.25) if r.std() > 0 else np.nan}
