"""Heikin-Ashi candles, the first later touch of every high, and whether a high has a second one close to it."""
from __future__ import annotations

import numpy as np

from .engine import C, O


def heikin_ashi(d: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Open and close. The open is known one day ahead, so it has one more entry."""
    close = d[:, :4].mean(1)
    open_ = np.empty(len(d) + 1)
    open_[0] = (d[0, O] + d[0, C]) / 2
    for i in range(len(d)):
        open_[i + 1] = (open_[i] + close[i]) / 2
    return open_, close


def next_touch(h: np.ndarray) -> np.ndarray:
    """First later bar whose high reaches the high of bar i."""
    out = np.full(len(h), len(h))
    open_ = []
    for k, x in enumerate(h):
        while open_ and h[open_[-1]] <= x:
            out[open_.pop()] = k
        open_.append(k)
    return out


def second_wick(h: np.ndarray, i: int, end: int, tol: float, back: int = 0) -> int | None:
    """Bar at which the line at h[i] has its second wick: i itself if an earlier one is already there."""
    gap = tol * abs(h[i])
    for j in range(i - 1, max(-1, i // 6 * 6 - 2 - back), -1):     # back to the last bar of the previous day
        if abs(h[j] - h[i]) <= gap:
            return i
        if h[j] > h[i]:
            break
    x = np.flatnonzero(h[i + 1:end] >= h[i] - gap)
    return i + 1 + int(x[0]) if len(x) else None
