"""Measures the video ideas listed in FIKIRLER.md, on the model's own trades.

    python -m research.btc_ai.ideas filters     # O1-O3 and C1-C4, 2020-2023
    python -m research.btc_ai.ideas neighbours  # O2, the only one left, with other settings and on 2024 onwards
    python -m research.btc_ai.ideas taught      # all of them at once as extra knowledge for the learner
    python -m research.btc_ai.ideas exits       # X1-X3 against the Heikin-Ashi exit, 2020-2023
    python -m research.btc_ai.ideas retest      # E1, 2020-2023
    python -m research.btc_ai.ideas messages    # fixed target and breakeven, every period
    python -m research.btc_ai.ideas relearn     # the same question for the learner itself, 2021 onwards
"""
from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .core import BAR, C, COST, DAY, H, L, MAX_DAYS, O, STOP, Market, btc, btc_2017, situations
from .flow import Flow
from .learner import CLIP, MIN_CERTAINTY, MIN_SCORE, PULL, learn, one_at_a_time
from .run import EXAM, minute, report, show

DESIGN = "2024-01-01"
KNOWN = np.isfinite


def main_trades(d: pd.DataFrame, follow: bool = True) -> pd.DataFrame:
    """With the trend, at a wick of 4+ days: following its break, or fading it."""
    return d[(d["follow"] == follow) & (d["trend"] == "with") & (d["line"] != "new")].reset_index(drop=True)


def months(m: Market, z: pd.DataFrame) -> pd.Series:
    return (m.t0 + pd.to_timedelta(z["start"], unit="min")).dt.to_period("M")


# ---------------------------------------------------------------- filters

def built(f: Flow, days: int = 3) -> np.ndarray:
    """How unusual the growth of open interest was over the days before each candle (the candle itself left out)."""
    n = days * 6
    return f.share(np.r_[np.full(n + 1, np.nan), (f.oi[n:] / f.oi[:-n] - 1)[:-1]])


def features(m: Market, f: Flow, d: pd.DataFrame) -> pd.DataFrame:
    """Yes (1), no (0) or unknown for every idea; all known at the close of the candle that swept the wick."""
    k, s = d["bar"].to_numpy(), d["dir"].to_numpy()
    since = k - np.round(d["age"].to_numpy() * 6).astype(int)              # the candle of the old wick
    moved = f.share(np.r_[np.nan, f.oi[1:] / f.oi[:-1] - 1])[k]
    day_oi = np.r_[np.full(6, np.nan), f.oi[6:] / f.oi[:-6] - 1][k]
    day_bought = s * (f.cum[k] - f.cum[k - 6])
    push = f.share(f.delta / np.maximum(f.volume, 1e-9))[k]
    level = np.where(d["swept"] == 1, m.short.b[since, H], m.short.b[since, L])
    beyond = (m.short.b[k, C] - level) * d["swept"].to_numpy() > 0
    yes = lambda v, known: np.where(KNOWN(known), v, np.nan).astype(float)
    return d.assign(
        beyond=beyond.astype(float),
        oi_drop=yes(moved <= 0.2, moved), oi_jump=yes(moved >= 0.8, moved), stuck=yes((moved >= 0.8) & ~beyond, moved),
        oi_built=yes(built(f)[k] >= 0.8, built(f)[k]),
        bought_before=(s * (f.cum[k - 1] - f.cum[k - 7]) > 0).astype(float),
        spike=yes(np.where(s > 0, push >= 0.8, push <= 0.2), push),
        tired=(s * (f.cum[k] - f.cum[since]) < 0).astype(float),
        both_up=yes((day_oi > 0) & (day_bought > 0), day_oi), covering=yes((day_oi < 0) & (day_bought > 0), day_oi))


def gap(m: Market, z: pd.DataFrame, yes: np.ndarray) -> tuple:
    """Mean result with and without the condition. Trades overlap, so the error resamples whole months, not trades."""
    ok = KNOWN(yes)
    v, r, g = yes[ok], z["r"].clip(-1.5, 8).to_numpy()[ok], pd.factorize(months(m, z)[ok])[0]
    a = np.zeros((g.max() + 1, 4))
    np.add.at(a, g, np.column_stack([v * r, v, (1 - v) * r, 1 - v]))
    s = a[np.random.default_rng(1).integers(0, len(a), (4000, len(a)))].sum(1)
    x, t = s[:, 0] / s[:, 1] - s[:, 2] / s[:, 3], a.sum(0)
    diff = t[0] / t[1] - t[2] / t[3]
    return t[0] / t[1], int(t[1]), t[2] / t[3], int(t[3]), diff, diff / np.nanstd(x)


def line(name: str, g: tuple, want: int = 1) -> None:
    print(f"{name:58} yes {g[0]:+.2f}R ({g[1]:3}) no {g[2]:+.2f}R ({g[3]:3}) | gap {g[4]:+.2f} t {g[5]:+.1f} {'as claimed' if g[4] * want > 0 else 'OPPOSITE'}")


def filters() -> None:
    m = btc(DESIGN)
    z = features(m, Flow(m), situations(m))
    go, fade = main_trades(z), main_trades(z, False)
    for name, x, col, want in (
            ("O1 stop hunt: open interest falls hard, fading is good", fade, "oi_drop", 1),
            ("O1 stop hunt: open interest falls hard, following is bad", go, "oi_drop", -1),
            ("O2 open interest built up over 3 days: good", go, "oi_built", 1),
            ("O3 open interest jumps, price does not get through: bad", go, "stuck", -1),
            ("C1 buying built up the day before: good", go, "bought_before", 1),
            ("C2 buying spikes at the break: bad", go, "spike", -1),
            ("C3 new extreme, net selling since the old one: bad", go, "tired", -1),
            ("C4 open interest and buying both up: good", go, "both_up", 1),
            ("C4 buying while open interest falls: bad", go, "covering", -1)):
        line(name, gap(m, x, x[col].to_numpy()), want)


def neighbours() -> None:
    m = btc()
    f, go = Flow(m), main_trades(situations(m))
    late = go["start"] >= minute(m, EXAM)
    for name, x in (("2020-2023", go[~late]), ("2024 onwards", go[late])):
        x = x.reset_index(drop=True)
        print("##", name)
        for days in (1, 2, 3, 5, 7):
            for top in (0.2, 0.33, 0.5):
                q = built(f, days)[x["bar"]]
                line(f"open interest growth over {days} days in its top {top:.0%}", gap(m, x, np.where(KNOWN(q), q >= 1 - top, np.nan)))


# ---------------------------------------------------------------- all of it at once, the learner decides

VIDEO = ["oi_drop", "oi_jump", "oi_built", "beyond", "bought_before", "spike", "tired", "both_up", "covering"]


def regression(z: pd.DataFrame, first: int, extra: list[str]) -> pd.DataFrame:
    """The report cards as a ridge regression, so that yes/no knowledge can be added. Same doubt, same thresholds, learns from closed trades only."""
    card = pd.get_dummies(z["trend"] + "/" + np.where(z["follow"], "follow", "fade") + "/" + z["line"])
    go = z["follow"].to_numpy(float)
    cols = [np.ones(len(z)), z["crowded"] * go, z["crowded"] * (1 - go), *card.to_numpy(float).T]
    for c in extra:
        v = np.nan_to_num(z[c].to_numpy() - 0.5)
        cols += [v * go, v * (1 - go)]
    x, y = np.column_stack(cols).astype(float), z["r"].clip(*CLIP).to_numpy()
    start, end = z["start"].to_numpy(), z["end"].to_numpy()
    closing, j, free, keep, s = np.argsort(end, kind="stable"), 0, -1, [], np.zeros(3)
    a, b = np.eye(x.shape[1]) * PULL, np.zeros(x.shape[1])
    for _, rows in z.groupby("bar", sort=True).indices.items():
        now = start[rows[0]]
        while j < len(z) and end[closing[j]] < now:
            q = closing[j]
            a, b, s, j = a + np.outer(x[q], x[q]), b + x[q] * y[q], s + (1, y[q], y[q] ** 2), j + 1
        if now < first or now <= free or s[0] < 50:
            continue
        inv, sd = np.linalg.inv(a), max(s[2] / s[0] - (s[1] / s[0]) ** 2, 0.25) ** 0.5
        p = x[rows] @ inv @ b
        i = int(np.argmax(p))
        if p[i] > MIN_SCORE and p[i] > MIN_CERTAINTY * sd * (x[rows[i]] @ inv @ x[rows[i]]) ** 0.5:
            keep.append(rows[i])
            free = end[rows[i]]
    return z.iloc[keep].reset_index(drop=True)


def taught() -> None:
    m = btc(DESIGN)
    z = features(m, Flow(m), situations(m))
    first = minute(m, "2021-01-01")
    show("report cards (now)", report(m, learn(z, first)[0]))
    show("regression", report(m, regression(z, first, [])))
    show("regression + video knowledge", report(m, regression(z, first, VIDEO)))


# ---------------------------------------------------------------- exits

def ride(m: Market, x, trail_atr=0.0, trail_pct=0.0, half_at=0.0, target=0.0, even_at=0.0, candle=True, leave=None) -> dict:
    """The model's entry and first stop with other exits. Distances in R, `candle` = leave when the daily Heikin-Ashi candle turns,
    `leave` = per direction the 4h closes at which to get out. A trade opened at another price carries it as `price`."""
    s = m.long if x.dir == 1 else m.short                                  # prices in which the trade is a short
    e, p = int(x.start), getattr(x, "price", s.b[x.bar, C])
    risk, last = STOP * s.atr[x.bar], min(e + MAX_DAYS * DAY, len(s.m1))
    goal, half, even = (p - r * risk if r else -np.inf for r in (target, half_at, even_at))
    a, stop, low, got, left, out = e, p + risk, p, 0.0, 1.0, None
    while a < last:
        b = min((a // BAR + 1) * BAR, last)
        w = s.m1[a:b]
        best = np.minimum.accumulate(np.r_[low, w[:, L]])                  # best[i] = best price before minute i
        limit = np.minimum(stop, best[:-1] + trail_pct * np.abs(best[:-1])) if trail_pct else np.full(len(w), stop)
        hit = np.flatnonzero((w[:, H] >= limit) | (w[:, L] <= max(goal, half, even)))
        if len(hit):
            i = int(hit[0])
            if w[i, H] >= limit[i]:                                        # stop and target in one minute count as the stop
                a, out = a + i, max(w[i, O], limit[i])
                break
            if w[i, L] <= goal:
                a, out = a + i, goal
                break
            if w[i, L] <= half:
                got, left, half = 0.5 * half_at, 0.5, -np.inf
            if w[i, L] <= even:
                even = -np.inf
            stop, low, a = min(stop, p), best[i + 1], a + i + 1
            if a < b:
                continue
        a, low = b, best[-1] if not len(hit) else low
        k, d = b // BAR - 1, b // DAY - 1
        if trail_atr and b % BAR == 0:
            stop = min(stop, s.b[k, C] + trail_atr * s.atr[k])
        if leave is not None and b % BAR == 0 and leave[x.dir][k]:
            a, out = b - 1, s.b[k, C]
            break
        if candle and b % DAY == 0 and b - e >= DAY and s.ha_close[d] > s.ha_open[d]:
            a, out = b - 1, s.m1[b - 1, C]
            break
    if out is None:
        a, out = last - 1, s.m1[last - 1, C]
    carry = -x.dir * (m.paid[a // 480 + 1] - m.paid[e // 480 + 1]) * abs(p)
    return {"start": e, "end": a, "r": got + left * (p - out) / risk + (carry - COST * abs(p)) / risk}


def play(m: Market, go: pd.DataFrame, **exit) -> pd.DataFrame:
    return one_at_a_time(pd.DataFrame([ride(m, x, **exit) for x in go.itertuples()]).sort_values("start", ignore_index=True))


def exits() -> None:
    m = btc(DESIGN)
    go = main_trades(situations(m))
    span = pd.period_range(m.t0, periods=48, freq="M")
    monthly = lambda t: t.groupby(months(m, t))["r"].sum().reindex(span, fill_value=0).to_numpy()
    base = play(m, go)
    show("now: daily Heikin-Ashi turns", report(m, base))
    i = np.random.default_rng(1).integers(0, 48, (5000, 48))

    def against(t: pd.DataFrame) -> None:
        x = monthly(t) - monthly(base)
        print(f"{'':34} against now {x.sum():+.0f}R, t {x.sum() / x[i].sum(1).std():+.1f}, without its best 2 months {np.sort(x)[:-2].sum():+.0f}R")

    for name, how in ([(f"X1 stop {w} ATR behind each close", {"trail_atr": w}) for w in (1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0)]
                      + [(f"X2 stop {w:.0%} behind the best price", {"trail_pct": w}) for w in (0.03, 0.05, 0.08, 0.10, 0.12, 0.15, 0.20)]):
        t = play(m, go, candle=False, **how)
        show(name, report(m, t))
        against(t)
    t = play(m, go, half_at=2.0)
    show("X3 half at 2R, rest from breakeven", report(m, t))
    against(t)


def messages() -> None:
    """What the levels wanted in the Telegram message cost: a fixed target, a stop moved to the entry."""
    m, old = btc(), btc_2017()
    go = main_trades(situations(m))
    late = go["start"] >= minute(m, EXAM)
    for name, q, z in (("2017-2019", old, main_trades(situations(old))), ("2020-2023", m, go[~late]), ("2024 onwards", m, go[late])):
        print("##", name)
        show("now: daily Heikin-Ashi turns", report(q, play(q, z)))
        for r in (1.0, 2.0, 3.0):
            show(f"  + breakeven at {r:.0f}R", report(q, play(q, z, even_at=r)))
        for r in (3.0, 4.0, 5.0, 6.0):
            show(f"target {r:.0f}R, breakeven at 2R", report(q, play(q, z, target=r, even_at=2.0, candle=False)))


EXITS = {"now: daily Heikin-Ashi turns": {}, "  + breakeven at 1R": {"even_at": 1.0}, "  + breakeven at 2R": {"even_at": 2.0},
         "target 5R, breakeven at 2R": {"target": 5.0, "even_at": 2.0, "candle": False}}


def _relearn(name: str) -> list:
    m = btc()
    d = situations(m)
    x = pd.DataFrame([ride(m, q, **EXITS[name]) for q in d.itertuples()])
    t = learn(d.assign(r=x["r"].to_numpy(), end=x["end"].to_numpy()), minute(m, "2021-01-01"))[0]
    late = t["start"] >= minute(m, EXAM)
    return [report(m, t[k].reset_index(drop=True)) for k in (~late, late)]


def relearn() -> None:
    """The learner itself, with every paper trade it learns from closed by that exit."""
    with ProcessPoolExecutor(4) as ex:
        for name, both in zip(EXITS, ex.map(_relearn, EXITS)):
            for period, s in zip(("2021-2023", "2024 on"), both):
                show(f"{name:.23} {period}", s)


# ---------------------------------------------------------------- entry

def retest() -> None:
    """Follow only after price has closed beyond the line, come back to it and closed beyond it again."""
    m = btc(DESIGN)
    go = main_trades(situations(m))
    show("now: enter at once", report(m, one_at_a_time(go)))
    for give_up in (True, False):
        for wait in (10, 30, 60):
            rows, inside = [], 0
            for x in go.itertuples():
                s = m.long if x.dir == 1 else m.short                      # beyond the line = below it
                level = s.b[x.bar - round(x.age * 6), L]
                out = s.b[x.bar, C] < level
                if give_up and not out:
                    inside += 1
                    continue
                for k in range(x.bar + 1, min(x.bar + 1 + wait, len(s.b) - 1)):
                    if give_up and s.b[k, C] >= level:
                        inside += 1
                        break
                    if out and s.b[k, C] < level and s.b[k, H] >= level - 0.25 * s.atr[k]:
                        rows.append(m.trade(k, x.dir))
                        break
                    out = out or s.b[k, C] < level
            t = pd.DataFrame([r for r in rows if r]).drop_duplicates("start").sort_values("start", ignore_index=True)
            show(f"E1 wait {wait} candles{', give up inside' if give_up else ''}", report(m, one_at_a_time(t)))
            if give_up:
                print(f"{'':34} {inside} of {len(go)} breaks had closed back inside first")


if __name__ == "__main__":
    {"filters": filters, "neighbours": neighbours, "taught": taught, "exits": exits, "messages": messages, "relearn": relearn, "retest": retest}[sys.argv[1]]()
