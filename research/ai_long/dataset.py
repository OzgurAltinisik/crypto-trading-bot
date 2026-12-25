"""Candidates, features and outcomes. Rules are fixed in PROTOKOL.md.

Timing: everything in a row dated T is known at the close of day T; the trade
opens at the open of T+1. `test_ai_research.py` checks that by cutting the
history at T and comparing.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from cryptobot import indicators as ind

STOP_ATR, TARGET_ATR, MAX_DAYS = 2.5, 5.0, 60
FEE, SLIP, STOP_SLIP = 0.001, 0.001, 0.003
MIN_HISTORY, MIN_VOLUME = 200, 10e6

EVENTS = ["breakout", "reclaim", "pullback", "oversold"]
PRICE = ["ret7", "ret30", "ret90", "ret180", "dist50", "dist200", "atr_pct", "vol_ratio", "rsi", "adx",
         "dd365", "pos55", "volu_z", "log_volume"]
MARKET = ["btc_ret30", "btc_ret90", "btc_dist200", "btc_dd365", "btc_vol30", "breadth", "rel30", "rank90"]
EXTRA = ["fng", "fng_chg7", "mvrv", "btc_fund7", "coin_fund7"]
PRICE_ONLY = EVENTS + PRICE + MARKET
ALL_FEATURES = PRICE_ONLY + EXTRA


def coin_features(d: pd.DataFrame) -> pd.DataFrame:
    c = d["close"]
    ret = np.log(c).diff()
    atr = ind.atr(d, 14)
    e50, e200 = ind.ema(c, 50), ind.ema(c, 200)
    rsi = ind.rsi(c, 14)
    hi20 = d["high"].rolling(20).max().shift()
    hi55, lo55 = d["high"].rolling(55).max(), d["low"].rolling(55).min()
    lv = np.log(d["quote_volume"].clip(lower=1))
    f = pd.DataFrame(index=d.index)
    for n in (7, 30, 90, 180):
        f[f"ret{n}"] = np.log(c / c.shift(n))
    f["dist50"], f["dist200"] = (c - e50) / atr, (c - e200) / atr
    f["atr_pct"] = atr / c
    f["vol30"] = ret.rolling(30).std()
    f["vol_ratio"] = ret.rolling(7).std() / f["vol30"]
    f["rsi"], f["adx"] = rsi, ind.adx(d, 14)
    f["dd365"] = c / c.rolling(365, min_periods=MIN_HISTORY).max() - 1
    f["pos55"] = (c - lo55) / (hi55 - lo55)
    f["volu_z"] = (lv.rolling(7).mean() - lv.rolling(90).mean()) / lv.rolling(90).std()
    f["log_volume"] = lv.rolling(30).median()

    above = c > hi20
    f["breakout"] = above & ~above.shift(fill_value=False)
    f["reclaim"] = (c > e50) & (c.shift() <= e50.shift())
    f["pullback"] = (c > e200) & (rsi > 45) & (rsi.shift() <= 45)
    f["oversold"] = (rsi > 30) & (rsi.shift() <= 30)
    f["atr"], f["above100"] = atr, (c > ind.ema(c, 100)).astype(float)
    f["ok"] = ((np.arange(len(d)) >= MIN_HISTORY - 1)
               & (d["quote_volume"].rolling(30).median() >= MIN_VOLUME))
    return f


def outcome(o, h, l, c, i: int, atr: float) -> tuple[int, float, float, str, bool] | None:
    """Trade opened at the open of bar i+1. Returns (exit bar, net return, R, reason, finished).

    R = net return / risk to the stop. A gap through the stop fills at the open.
    `finished` is False when the history simply ends while the trade is open."""
    if i + 1 >= len(o):
        return None
    entry = o[i + 1] * (1 + SLIP)
    stop, target = entry - STOP_ATR * atr, entry + TARGET_ATR * atr
    if stop <= 0:
        return None
    last = min(i + MAX_DAYS, len(o) - 1)
    k, px, why = last, c[last] * (1 - SLIP), "time"
    done = last == i + MAX_DAYS
    for j in range(i + 1, last + 1):
        if l[j] <= stop:
            k, px, why, done = j, min(o[j], stop) * (1 - SLIP - STOP_SLIP), "stop", True
            break
        if h[j] >= target:
            k, px, why, done = j, max(o[j], target) * (1 - SLIP), "target", True
            break
    net = px * (1 - FEE) / (entry * (1 + FEE)) - 1
    return k, net, net / (1 - stop / entry), why, done


def build(data: dict) -> pd.DataFrame:
    feats = {k: coin_features(d) for k, d in data["daily"].items()}
    btc = feats["BTC"]
    ok = pd.DataFrame({k: f["ok"] for k, f in feats.items()}).fillna(False).astype(bool)
    above = pd.DataFrame({k: f["above100"] for k, f in feats.items()}).where(ok)
    r90 = pd.DataFrame({k: f["ret90"] for k, f in feats.items()}).where(ok)
    breadth, rank90 = above.mean(axis=1), r90.rank(axis=1, pct=True)
    fng = data["fng"]
    mvrv = data["mvrv"].shift(2, freq="D")            # published late and revised: use it 2 days old
    fund7 = {k: s.rolling(7).mean() for k, s in data["funding"].items()}
    last_day = max(d.index[-1] for d in data["daily"].values())

    parts = []
    for coin, d in data["daily"].items():
        f = feats[coin]
        e = f[f["ok"] & f[EVENTS].any(axis=1)].copy()
        if e.empty:
            continue
        e["btc_ret30"], e["btc_ret90"] = btc["ret30"], btc["ret90"]
        e["btc_dist200"], e["btc_dd365"], e["btc_vol30"] = btc["dist200"], btc["dd365"], btc["vol30"]
        e["breadth"], e["rel30"], e["rank90"] = breadth, e["ret30"] - btc["ret30"], rank90[coin]
        e["fng"], e["fng_chg7"] = fng.reindex(e.index), (fng - fng.shift(7)).reindex(e.index)
        e["mvrv"] = mvrv.reindex(e.index)
        e["btc_fund7"], e["coin_fund7"] = fund7["BTC"].reindex(e.index), fund7[coin].reindex(e.index)

        o, h, l, c = (d[x].to_numpy() for x in ("open", "high", "low", "close"))
        pos = d.index.get_indexer(e.index)
        res = [outcome(o, h, l, c, i, a) for i, a in zip(pos, e["atr"])]
        keep = [r is not None for r in res]
        e, pos, res = e[keep], pos[keep], [r for r in res if r]
        e["exit"] = d.index[[r[0] for r in res]]
        e["net"], e["R"] = [r[1] for r in res], [r[2] for r in res]
        e["reason"] = [r[3] for r in res]
        # a coin that disappears closes the trade; only the live edge of the data is unfinished
        e["done"] = [r[4] or d.index[-1] < last_day for r in res]
        e["coin"], e["entry"] = coin, d.index[pos + 1]
        parts.append(e)
    ev = pd.concat(parts)
    ev.index.name = "date"
    ev[EVENTS] = ev[EVENTS].astype(float)
    return ev.reset_index().sort_values(["date", "coin"], ignore_index=True)
