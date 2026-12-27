from types import SimpleNamespace

import numpy as np
import pandas as pd

from research.btc_ai.core import BAR, COST, DAY, STOP, Market, Side, situations
from research.btc_ai.flow import Flow
from research.btc_ai.ideas import ride
from research.btc_ai.ideas3 import broken, halfway_trades, near_bottom, near_top, video_rule
from research.btc_ai.learner import PULL, ReportCards, learn
from research.vh_lines import data
from research.vh_lines.engine import daily_poc, mirror


def market(days=130, seed=3):
    rng = np.random.default_rng(seed)
    c = 20000 * np.exp(np.cumsum(rng.normal(0, 0.0009, days * DAY)))
    o = np.r_[20000, c[:-1]]
    wick = np.abs(rng.normal(0, 0.0004, (2, len(c))))
    m1 = np.column_stack([o, np.maximum(o, c) * (1 + wick[0]), np.minimum(o, c) * (1 - wick[1]), c, rng.uniform(1, 9, len(c))])
    t0 = pd.Timestamp("2020-01-01")
    return Market(t0, m1, pd.Series(0.0001, index=pd.date_range(t0, periods=days * 3, freq="8h")))


def test_a_few_lucky_trades_do_not_earn_a_card():
    book = ReportCards()
    for r in [1.0, -1.0] * 100:
        book.add("other/free", "other", r)
    for _ in range(3):
        book.add("good/free", "good", 2.0)
    few = book.score("good/free", "good")[0]
    for _ in range(int(PULL) * 4):
        book.add("good/free", "good", 2.0)
    assert few < 0.5 < book.score("good/free", "good")[0] < 2.0


def test_decisions_do_not_depend_on_trades_still_open():
    d = situations(market())
    assert len(d) > 100
    a = learn(d, 0)[0]
    cut = d["start"].quantile(0.7)
    b = learn(d.assign(r=np.where(d["end"] >= cut, -9.0, d["r"])), 0)[0]
    assert a.loc[a["start"] <= cut, "start"].tolist() == b.loc[b["start"] <= cut, "start"].tolist()


def test_trade_matches_a_plain_minute_by_minute_replay():
    m = market()
    for k in range(320, 700, 37):
        for direction in (1, -1):
            t = m.trade(k, direction)
            entry = m.m1[BAR * (k + 1) - 1, 3]
            stop = entry * (1 - direction * t["risk_pct"])
            i = t["start"]
            while i < t["end"]:                                    # nothing may touch the stop before the recorded end
                assert m.m1[i, 2] > stop if direction == 1 else m.m1[i, 1] < stop
                i += 1
            paid = 0.0001 * len([x for x in range(0, len(m.m1), 480) if t["start"] < x <= t["end"]])
            r = (direction * (t["exit"] / entry - 1) - COST - direction * paid) / t["risk_pct"]
            assert abs(r - t["r"]) < 1e-9


def plain(m, x, trail_atr=0.0, trail_pct=0.0, half_at=0.0, target=0.0, even_at=0.0, candle=True, leave=None):
    """The slow, obvious version of ride(): one minute after the other, in real prices."""
    up, b4, day = x.dir, m.short.b, m.short
    entry = abs(getattr(x, "price", b4[x.bar, 3]))
    risk = STOP * m.short.atr[x.bar]
    stop, best, got, left = entry - up * risk, entry, 0.0, 1.0
    for i in range(x.start, min(x.start + 60 * DAY, len(m.m1))):
        o, h, l, c = m.m1[i, :4]
        good, bad = (h, l) if up == 1 else (l, h)
        limit = stop
        if trail_pct:
            limit = max(stop, best * (1 - trail_pct)) if up == 1 else min(stop, best * (1 + trail_pct))
        out = None
        if up * (bad - limit) <= 0:
            out = min(o, limit) if up == 1 else max(o, limit)
        elif target and up * (good - entry) >= target * risk:
            out = entry + up * target * risk
        else:
            if half_at and left == 1.0 and up * (good - entry) >= half_at * risk:
                got, left, stop = 0.5 * half_at, 0.5, max(stop, entry) if up == 1 else min(stop, entry)
            if even_at and up * (good - entry) >= even_at * risk:
                stop = max(stop, entry) if up == 1 else min(stop, entry)
            best = max(best, h) if up == 1 else min(best, l)
            if trail_atr and (i + 1) % BAR == 0:
                k = (i + 1) // BAR - 1
                new = b4[k, 3] - up * trail_atr * m.short.atr[k]
                stop = max(stop, new) if up == 1 else min(stop, new)
            d = (i + 1) // DAY - 1
            if candle and (i + 1) % DAY == 0 and i + 1 - x.start >= DAY and up * (day.ha_close[d] - day.ha_open[d]) < 0:
                out = c
            if leave is not None and (i + 1) % BAR == 0 and leave[up][(i + 1) // BAR - 1]:
                out = c
        if out is not None:
            break
    else:
        out = c
    paid = 0.0001 * len([t for t in range(0, len(m.m1), 480) if x.start < t <= i])
    return got + left * up * (out - entry) / risk - (up * paid + COST) * entry / risk


def test_other_exits_match_a_plain_minute_by_minute_replay():
    m = market()
    d = situations(m)
    swings = {"leave": {1: broken(m.long, 3), -1: broken(m.short, 3)}, "candle": False}
    for x in d.iloc[5::9].itertuples():
        assert abs(ride(m, x)["r"] - x.r) < 1e-9                   # no option = the model's own exit
        assert abs(ride(m, x, **swings)["r"] - plain(m, x, **swings)) < 1e-9
        for how in ({"trail_atr": 2.5, "candle": False}, {"trail_pct": 0.05, "candle": False}, {"half_at": 1.0}, {"even_at": 1.0},
                    {"target": 3.0, "even_at": 1.0, "candle": False}):
            assert abs(ride(m, x, **how)["r"] - plain(m, x, **how)) < 1e-9, how


def test_unusual_is_judged_by_the_past_only():
    x = np.random.default_rng(1).normal(size=1500)
    a, b = Flow.share(x), Flow.share(np.r_[x[:1200], np.full(300, 99.0)])
    assert np.allclose(a[:1200], b[:1200], equal_nan=True) and np.isnan(a[179]) and not np.isnan(a[180])
    assert abs(a[1300] - (x[220:1300] < x[1300]).mean()) < 1e-12


def test_waiting_for_half_of_the_leg_fills_at_the_first_touch():
    m = market()
    go = situations(m)
    go = go[go["follow"]].iloc[::6].reset_index(drop=True)
    filled = 0
    for q, x in enumerate(go.itertuples()):
        t, gone = halfway_trades(m, go.iloc[[q]], 0.5, 12, 30)
        up, b = x.dir, m.short.b                                                # real prices, minute by minute
        begin = b[x.bar - 11: x.bar + 1, 2].min() if up == 1 else b[x.bar - 11: x.bar + 1, 1].max()
        end, want = b[x.bar, 1 if up == 1 else 2], None
        for j in range(x.bar + 1, min(x.bar + 31, len(b) - 1)):
            limit = (begin + end) / 2
            i = next((i for i in range(j * BAR, (j + 1) * BAR) if up * (m.m1[i, 2 if up == 1 else 1] - limit) <= 0), None)
            if i is not None:
                price = min(limit, m.m1[i, 0]) if up == 1 else max(limit, m.m1[i, 0])
                want = plain(m, SimpleNamespace(dir=up, bar=j - 1, start=i + 1, price=price))
                break
            end = max(end, b[j, 1]) if up == 1 else min(end, b[j, 2])
        assert gone[0] == (want is None)
        if want is not None:
            assert abs(t["r"][0] - want) < 1e-9
            filled += 1
    assert filled > 10


def test_the_new_ideas_know_nothing_of_the_future():
    m = market()
    cut = 500
    side = SimpleNamespace(b=m.short.b.copy())
    side.b[cut:] *= 3
    assert (broken(side, 5)[:cut] == broken(m.short, 5)[:cut]).all() and broken(m.short, 5).any()
    rng = np.random.default_rng(4)
    c = 100 * np.exp(np.cumsum(rng.normal(0.0005, 0.03, 900)))
    d = pd.DataFrame({"open": np.r_[100, c[:-1]], "high": c * 1.02, "low": c * 0.98, "close": c}, index=pd.date_range("2020-01-01", periods=900, freq="D"))
    later = d.copy()
    later.iloc[700:] *= 5
    for f in (near_top, near_bottom):
        assert np.allclose(f(d)[:700], f(later)[:700], equal_nan=True) and f(d).dropna().between(-1e-9, 100 + 1e-9).all()
    trades = video_rule(d)
    assert len(trades) > 3
    far = [(max(c[i - 251: i + 1]) - d["low"].iloc[i]) / max(c[i - 251: i + 1]) for i in range(251, 900)]
    for day, up, pct in trades.itertuples(index=False):                         # the same rule in plain words
        i = d.index.get_loc(day)
        year = far[i - 251 - 251: i - 251 + 1]
        assert (far[i - 251] - min(year)) / (max(year) - min(year)) <= 0.2
        assert c[i] > d["high"].iloc[i - 20: i].max() if up == 1 else c[i] < d["low"].iloc[i - 20: i].min()
        assert abs(pct - 100 * (up * (d["open"].iloc[i + 11] / d["open"].iloc[i + 1] - 1) - 0.0025)) < 1e-9


def test_the_upside_down_side_needs_no_copy_of_the_minutes():
    m = market()
    poc = daily_poc(m.m1, 24, 5)
    copy = Side(mirror(m.m1), -poc)                                           # how it was until 27 Dec 2026
    for name in ("b", "atr", "ha_open", "ha_close", "touch", "between", "wick", "m1"):
        assert getattr(m.long, name).tobytes() == getattr(copy, name).tobytes(), name
    assert m.long.minutes is m.m1 and all(np.array_equal(m.long.highs(a, a + 700), copy.m1[a:a + 700, 1]) for a in range(0, len(m.m1) - 700, 9001))


def test_minutes_are_read_straight_from_the_disk(tmp_path):
    x = np.random.default_rng(0).normal(size=(1000, 5))
    for i, a in enumerate((x, np.asfortranarray(x))):
        np.savez(tmp_path / f"{i}.npz", t0=1, a=a)
        got = data.stored(tmp_path / f"{i}.npz", "a.npy")
        assert np.array_equal(got, x) and isinstance(got.base, np.memmap)
    np.savez_compressed(tmp_path / "c.npz", t0=1, a=x)
    assert np.array_equal(data.stored(tmp_path / "c.npz", "a.npy"), x)        # a packed file still works, in memory
