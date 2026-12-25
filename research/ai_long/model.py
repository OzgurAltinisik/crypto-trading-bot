"""Monthly walk-forward scoring of the candidates. Rules are fixed in PROTOKOL.md."""
from __future__ import annotations

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .dataset import ALL_FEATURES, PRICE_ONLY

FIRST_MONTH = "2020-01-01"     # a year before the first scored trade: fills the score history
MIN_TRAIN = 100
TOP_SHARE, SCORE_DAYS = 0.20, 365

VARIANTS = {f"{m}_{f}": (m, cols)
            for m in ("logit", "boost", "blend")
            for f, cols in (("price", PRICE_ONLY), ("all", ALL_FEATURES))}


def uniqueness(train: pd.DataFrame) -> np.ndarray:
    """Weight = how little a trade overlaps others. Coins move together, so 30 trades
    opened in the same week are closer to one observation than to 30."""
    day0 = train["entry"].min()
    a = (train["entry"] - day0).dt.days.to_numpy()
    b = (train["exit"] - day0).dt.days.to_numpy()
    n = np.zeros(b.max() + 2)
    np.add.at(n, a, 1)
    np.add.at(n, b + 1, -1)
    inv = np.r_[0, np.cumsum(1 / np.maximum(np.cumsum(n)[:-1], 1))]
    w = (inv[b + 1] - inv[a]) / (b - a + 1)
    return w / w.mean()


def _logit():
    return make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler(),
                         LogisticRegression(C=0.05, max_iter=2000))


def _boost():
    return HistGradientBoostingClassifier(max_iter=150, learning_rate=0.03, max_depth=3, min_samples_leaf=50,
                                          l2_regularization=10.0, early_stopping=False, random_state=0)


def fit_predict(kind: str, cols: list[str], train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
    y, w = (train["R"] > 0).astype(int).to_numpy(), uniqueness(train)
    out = []
    if kind in ("logit", "blend"):
        m = _logit().fit(train[cols], y, logisticregression__sample_weight=w)
        out.append(m.predict_proba(test[cols])[:, 1])
    if kind in ("boost", "blend"):
        m = _boost().fit(train[cols], y, sample_weight=w)
        out.append(m.predict_proba(test[cols])[:, 1])
    return np.mean(out, axis=0)


def known_before(ev: pd.DataFrame, when: pd.Timestamp) -> pd.DataFrame:
    """Only trades whose result was already known on the morning of `when`."""
    return ev[ev["done"] & (ev["exit"] < when)]


def _month(ev, kind, cols, start, end):
    test = ev[(ev["date"] >= start) & (ev["date"] < end)]
    train = known_before(ev, start)
    if test.empty or len(train) < MIN_TRAIN:
        return None
    win, loss = train.loc[train["R"] > 0, "R"].mean(), -train.loc[train["R"] <= 0, "R"].mean()
    return pd.DataFrame({"p": fit_predict(kind, cols, train, test), "breakeven": loss / (win + loss),
                         "n_train": len(train)}, index=test.index)


def walk_forward(ev: pd.DataFrame, variant: str, end: str | pd.Timestamp) -> pd.DataFrame:
    """Out-of-sample score for every candidate before `end`, plus `selected`."""
    kind, cols = VARIANTS[variant]
    end = pd.Timestamp(end)
    end = end.tz_localize("UTC") if end.tzinfo is None else end
    ev = ev[ev["date"] < end]
    months = pd.date_range(pd.Timestamp(FIRST_MONTH, tz="UTC"), end, freq="MS")
    parts = Parallel(n_jobs=6)(delayed(_month)(ev, kind, cols, m, min(m + pd.offsets.MonthBegin(), end))
                               for m in months if m < end)
    out = ev.join(pd.concat([p for p in parts if p is not None]), how="inner").sort_values(["date", "coin"])
    out["selected"] = select(out)
    return out


def select(scored: pd.DataFrame) -> np.ndarray:
    """Top 20% against the candidates of the *previous* 365 days, and better than break-even."""
    dates, p = scored["date"].dt.tz_convert(None).to_numpy(), scored["p"].to_numpy()
    lo = np.searchsorted(dates, dates - np.timedelta64(SCORE_DAYS, "D"), "left")
    hi = np.searchsorted(dates, dates, "left")
    cut = np.array([np.quantile(p[a:b], 1 - TOP_SHARE) if b - a >= 50 else np.inf for a, b in zip(lo, hi)])
    return (p > cut) & (p > scored["breakeven"].to_numpy())
