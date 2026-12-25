"""The AI experiment is only worth something if nothing leaks from the future."""
import numpy as np
import pandas as pd
import pytest

pytest.importorskip("sklearn")

from research.ai_long import dataset as ds  # noqa: E402
from research.ai_long import model as md  # noqa: E402
from research.ai_long.portfolio import simulate, stats  # noqa: E402

COINS = ["BTC", "AAA", "BBB", "CCC"]


@pytest.fixture(scope="module")
def data():
    rng = np.random.default_rng(1)
    days = pd.date_range("2018-06-01", "2021-06-30", freq="1D", tz="UTC")
    mkt = rng.normal(0.0005, 0.025, len(days))
    daily = {}
    for i, c in enumerate(COINS):
        close = 100 * np.exp(np.cumsum(mkt + rng.normal(0, 0.03, len(days))))
        op = np.r_[100, close[:-1]]
        daily[c] = pd.DataFrame({
            "open": op, "high": np.maximum(op, close) * (1 + rng.uniform(0, 0.03, len(days))),
            "low": np.minimum(op, close) * (1 - rng.uniform(0, 0.03, len(days))), "close": close,
            "volume": 1.0, "quote_volume": rng.uniform(2e7, 9e7, len(days))}, index=days)
    s = lambda: pd.Series(rng.normal(size=len(days)), index=days)  # noqa: E731
    return {"daily": daily, "funding": {c: s() * 1e-4 for c in COINS}, "fng": s(), "mvrv": s()}


@pytest.fixture(scope="module")
def ev(data):
    return ds.build(data)


def cut(data, day):
    return {k: ({c: d[:day] for c, d in v.items()} if isinstance(v, dict) else v[:day]) for k, v in data.items()}


def test_features_do_not_see_the_future(data, ev):
    day = pd.Timestamp("2020-09-15", tz="UTC")
    short = ds.build(cut(data, day)).set_index(["date", "coin"])[ds.ALL_FEATURES]
    full = ev[ev["date"] < day].set_index(["date", "coin"])[ds.ALL_FEATURES]
    assert len(full) > 100
    pd.testing.assert_frame_equal(short.loc[full.index], full)


def test_scores_do_not_depend_on_unknown_results(ev):
    month = pd.Timestamp("2020-10-01", tz="UTC")
    changed = ev.copy()
    later = changed["exit"] >= month
    changed.loc[later, "R"] = -changed.loc[later, "R"] * 3
    a = md.walk_forward(ev, "blend_all", "2020-11-01")
    b = md.walk_forward(changed, "blend_all", "2020-11-01")
    keep = (a["date"] < "2020-11-01") & (a["date"] >= month)
    assert keep.sum() > 5
    np.testing.assert_array_equal(a.loc[keep, "p"], b.loc[keep, "p"])
    assert (md.known_before(ev, month)["exit"] < month).all()


def test_threshold_uses_only_past_scores():
    n = 400
    s = pd.DataFrame({"date": pd.date_range("2020-01-01", periods=n, tz="UTC"), "breakeven": 0.3,
                      "p": np.random.default_rng(0).uniform(0, 1, n)})
    first = md.select(s)
    s2 = s.copy()
    s2.loc[300:, "p"] = 0.99
    np.testing.assert_array_equal(first[:300], md.select(s2)[:300])
    assert not first[:50].any()                       # no history yet: no signal


def run_outcome(bars, atr=4.0):
    o, h, l, c = (np.array(x, float) for x in zip(*bars))
    return ds.outcome(o, h, l, c, 0, atr)


def test_outcomes():
    sig, flat = (100, 101, 99, 100), (100, 101, 99, 100)
    # entry 100.1, stop 90.1, target 120.1
    k, net, R, why, done = run_outcome([sig, flat, (100, 130, 80, 110)])
    assert (k, why, done) == (2, "stop", True) and R < -1      # both touched: stop, and costs on top
    assert run_outcome([sig, flat, (100, 121, 99, 120)])[3] == "target"
    gap = run_outcome([sig, flat, (70, 75, 60, 72)])
    assert gap[1] < -0.29                                      # fills at the gap, not at the stop
    assert run_outcome([sig, flat, flat])[3:] == ("time", False)
    assert run_outcome([sig] + [flat] * 70)[:1] == (60,)
    assert run_outcome([sig]) is None


def test_portfolio_accounting(data):
    d = data["daily"]
    day = pd.Timestamp("2020-02-03", tz="UTC")
    rows = []
    for i, c in enumerate(COINS):
        for k in range(2):                                     # second one: coin already held
            en = day + pd.Timedelta(days=k)
            rows.append({"coin": c, "entry": en, "exit": day + pd.Timedelta(days=10), "atr": d[c].at[day, "open"] * 0.05,
                         "net": 0.10, "R": 0.8, "reason": "time", "p": i / 10})
    t = pd.DataFrame(rows)
    eq, taken = simulate(t, d, "2020-02-01", "2020-03-01", "p")
    assert len(taken) == 4 and eq.iloc[0] == 1.0
    size = 0.015 / (0.125 / 1.001)
    assert eq.iloc[-1] == pytest.approx(1 + 4 * size * 0.10, rel=1e-6)
    eq2, _ = simulate(t, d, "2020-02-01", "2020-03-01", "p", leverage=2.0,
                      funding={c: pd.Series(0.001, index=d[c].index) for c in COINS})
    assert 1 + 4 * size * 0.10 < eq2.iloc[-1] < 1 + 8 * size * 0.10   # doubled, minus funding
    assert stats(pd.Series([1.1, 0.88], index=eq.index[:2]))["max_dd"] == pytest.approx(-0.2)


def test_overlapping_trades_weigh_less():
    d = pd.Timestamp("2020-01-01", tz="UTC")
    t = pd.DataFrame({"entry": [d, d, d + pd.Timedelta(days=50)], "exit": [d + pd.Timedelta(days=9)] * 2 + [d + pd.Timedelta(days=59)]})
    w = md.uniqueness(t)
    assert w[0] == pytest.approx(w[1]) and w[2] == pytest.approx(2 * w[0])
