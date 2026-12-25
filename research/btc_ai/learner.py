"""A learner that keeps a report card for every kind of situation and only plays the ones that earned it.

A card is (with or against the trend, follow or fade the break, whose line it is, is the crowd already there).
After every paper trade that closes, its result goes on the card. Before a decision the card's average is pulled
towards its parent (the same card without the crowd question), and the parent towards zero, so a few lucky trades
are not enough. Nothing about which card is good is told to it.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

PULL = 30.0           # how many trades' worth of doubt a card starts with
MIN_SCORE = 0.10      # expected profit per trade, in units of the risked amount
MIN_CERTAINTY = 1.0   # score divided by its own uncertainty
CLIP = (-1.5, 5.0)    # one freak trade must not decide a card


def cards(d: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    parent = d["trend"] + "/" + np.where(d["follow"], "follow", "fade") + "/" + d["line"]
    return (parent + np.where(d["crowded"], "/crowded", "/free")).to_numpy(), parent.to_numpy()


class ReportCards:
    def __init__(self):
        self.n: dict[str, float] = {}
        self.sum: dict[str, float] = {}
        self.all = [0, 0.0, 0.0]

    def add(self, card: str, parent: str, r: float) -> None:
        r = min(max(r, CLIP[0]), CLIP[1])
        for key in (card, "^" + parent):
            self.n[key] = self.n.get(key, 0) + 1
            self.sum[key] = self.sum.get(key, 0.0) + r
        self.all = [self.all[0] + 1, self.all[1] + r, self.all[2] + r * r]

    def score(self, card: str, parent: str) -> tuple[float, float]:
        """Expected result and how many of its own errors it is away from zero."""
        n, up = self.n.get(card, 0), "^" + parent
        prior = self.sum.get(up, 0.0) / (self.n.get(up, 0) + PULL)
        m = (self.sum.get(card, 0.0) + PULL * prior) / (n + PULL)
        k = max(self.all[0], 1)
        sd = max(self.all[2] / k - (self.all[1] / k) ** 2, 0.25) ** 0.5
        return m, m / (sd / (n + PULL) ** 0.5)


def learn(d: pd.DataFrame, first: int) -> tuple[pd.DataFrame, ReportCards]:
    """Walk through time once. Returns the trades taken from minute `first` on, one position at a time."""
    card, parent = cards(d)
    r, start, end = d["r"].to_numpy(), d["start"].to_numpy(), d["end"].to_numpy()
    closing = np.argsort(end, kind="stable")
    book, taken, j, free = ReportCards(), [], 0, -1
    for _, rows in d.groupby("bar", sort=True).indices.items():
        now = start[rows[0]]
        while j < len(d) and end[closing[j]] < now:
            q = closing[j]
            book.add(card[q], parent[q], r[q])
            j += 1
        if now < first or now <= free:
            continue
        best = max(rows, key=lambda q: book.score(card[q], parent[q])[0])
        m, z = book.score(card[best], parent[best])
        if m > MIN_SCORE and z > MIN_CERTAINTY:
            taken.append((best, m, z))
            free = end[best]
    t = d.iloc[[q for q, _, _ in taken]].assign(card=[card[q] for q, _, _ in taken], score=[m for _, m, _ in taken])
    return t.reset_index(drop=True), book


def follow_rule(d: pd.DataFrame, first: int, crowd_filter: bool = True) -> pd.DataFrame:
    """The hand-written version of the same idea: go with the break of a 4+ day old wick, with the trend, not with the crowd."""
    ok = d["follow"] & (d["trend"] == "with") & (d["line"] != "new") & (d["start"] >= first)
    if crowd_filter:
        ok &= ~d["crowded"]
    return one_at_a_time(d[ok])


def one_at_a_time(d: pd.DataFrame) -> pd.DataFrame:
    keep, free = [], -1
    for x in d.itertuples():
        if x.start > free:
            keep.append(x.Index)
            free = x.end
    return d.loc[keep].reset_index(drop=True)
