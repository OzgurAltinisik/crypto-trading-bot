"""Minutes as arrays: bigger candles, the price with the most volume of each day, and the market upside down.

Row i of `m1` is minute i after midnight UTC of the first day; 4h bar k covers minutes [240k, 240k+240); day d covers 4h bars
[6d, 6d+6). Code for one side of the market runs on mirrored prices (high -> -low ...) for the other, so the two cannot drift apart.
"""
from __future__ import annotations

import numpy as np

O, H, L, C, V = range(5)
B4, DAY = 240, 1440


def resample(m1: np.ndarray, n: int) -> np.ndarray:
    x = m1[: len(m1) // n * n].reshape(-1, n, 5)
    return np.stack([x[:, 0, O], x[:, :, H].max(1), x[:, :, L].min(1), x[:, -1, C], x[:, :, V].sum(1)], axis=1)


def daily_poc(m1: np.ndarray, rows: int = 24, tf: int = 30) -> np.ndarray:
    """Point of control per UTC day. Each candle's volume is spread over its range."""
    b = resample(m1, tf)
    n = DAY // tf
    out = np.empty(len(b) // n)
    for d in range(len(out)):
        x = b[d * n:(d + 1) * n]
        e = np.linspace(x[:, L].min(), x[:, H].max(), rows + 1)
        ov = np.clip(np.minimum(x[:, H, None], e[1:]) - np.maximum(x[:, L, None], e[:-1]), 0, None)
        w = ov / np.maximum(ov.sum(1, keepdims=True), 1e-9)
        i = (w * x[:, V, None]).sum(0).argmax()
        out[d] = (e[i] + e[i + 1]) / 2
    return out


def mirror(b: np.ndarray) -> np.ndarray:
    return np.stack([-b[:, O], -b[:, L], -b[:, H], -b[:, C], b[:, V]], axis=1)
