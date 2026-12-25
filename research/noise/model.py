"""The helper AI (meta-labeling): the rule finds the signal, the model says take it or leave it.

At the start of every year it is trained on the signals of all coins whose trades were over by then, and scores the year ahead.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .signals import known

TREES = dict(max_depth=3, learning_rate=0.05, max_iter=120, min_samples_leaf=40, l2_regularization=1.0, random_state=0)
MODELS = {
    "logistic": (lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.05, max_iter=2000)), lambda r: (r > 0).astype(int)),
    "trees, chance of a win": (lambda: HistGradientBoostingClassifier(**TREES), lambda r: (r > 0).astype(int)),
    "trees, size of the result": (lambda: HistGradientBoostingRegressor(**TREES), lambda r: r.clip(-1.5, 8)),
}


def inputs(data: dict, t: pd.DataFrame) -> pd.DataFrame:
    """What was known at each signal: the coin itself, bitcoin, the whole market, and how the coin's last signals went."""
    k = {c: known(df) for c, df in data.items()}
    x = pd.concat([k[c].iloc[s["bar"]].set_axis(s.index) for c, s in t.groupby("coin", sort=False)]).loc[t.index]
    btc = k["BTC"].reindex(t["time"])
    for col in ("over_ema200", "day_vs_ema200", "month", "adx"):
        x["btc_" + col] = btc[col].to_numpy()
    above = pd.DataFrame({c: f["over_ema200"] for c, f in k.items()})
    x["market_above"] = ((above > 0).sum(axis=1) / above.notna().sum(axis=1)).reindex(t["time"]).to_numpy()
    x["signals_30d"] = [((t["time"] < a) & (t["time"] >= a - pd.Timedelta(days=30))).sum() for a in t["time"]]
    last_r, since = np.full(len(t), np.nan), np.full(len(t), np.nan)
    for _, s in t.groupby("coin", sort=False):
        end, r, bar = s["end"].to_numpy(), s["r"].to_numpy(), s["bar"].to_numpy()
        for q, i in enumerate(t.index.get_indexer(s.index)):
            over = np.flatnonzero(end[:q] <= bar[q])                            # only trades that had already ended
            if len(over):
                j = over[np.argmax(end[over])]
                last_r[i], since[i] = r[j].clip(-1.5, 8), bar[q] - end[j]
    x["last_result"], x["since_last"] = last_r, since
    return x.astype(float)


def walk(t: pd.DataFrame, x: pd.DataFrame, years: list[int], name: str, shuffle: bool = False) -> pd.DataFrame:
    """Score of every signal in `years`, and the scores below which a fifth, a third or half of unseen signals fell in training."""
    make, target = MODELS[name]
    out = []
    for y in years:
        start = pd.Timestamp(f"{y}-01-01", tz="UTC")
        old = ((t["out"] < start) & (t["why"] != "open")).to_numpy()
        new = (t["time"].dt.year == y).to_numpy()
        lo, hi, mid = x[old].quantile(0.01), x[old].quantile(0.99), x[old].median()
        clean = lambda f: f.clip(lo, hi, axis=1).fillna(mid).to_numpy()
        a, r = clean(x[old]), t.loc[old, "r"].to_numpy()
        if shuffle:
            r = np.random.default_rng(y).permutation(r)
        g = pd.factorize(t.loc[old, "time"].dt.strftime("%Y%m"))[0]
        predict = lambda m, f: m.predict_proba(f)[:, 1] if hasattr(m, "predict_proba") else m.predict(f)
        fair = np.empty(len(r))
        for i, j in GroupKFold(5).split(a, r, g):                               # scores of signals the model has not seen, to set the bar
            fair[j] = predict(make().fit(a[i], target(r[i])), a[j])
        s = predict(make().fit(a, target(r)), clean(x[new]))
        out.append(pd.DataFrame({"score": s, **{f"cut{int(q * 100)}": np.quantile(fair, q) for q in (0.2, 0.33, 0.5)}}, index=t.index[new]))
    return pd.concat(out)


def auc(t: pd.DataFrame, s: pd.DataFrame) -> float:
    """Chance that a winner is scored above a loser of the same year: 0.50 is a coin toss. Each year has its own model, so
    scores of different years are not comparable."""
    won, year = t.loc[s.index, "r"] > 0, t.loc[s.index, "time"].dt.year
    parts = [(roc_auc_score(won[year == y], s.loc[year == y, "score"]), won[year == y].sum() * (~won[year == y]).sum()) for y in sorted(set(year)) if won[year == y].nunique() == 2]
    return float(np.average([a for a, _ in parts], weights=[w for _, w in parts]))
