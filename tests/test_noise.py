"""The filter study must judge the trades the live bots make."""
import numpy as np
import pandas as pd
import pytest

from cryptobot.backtest import run_backtest
from cryptobot.config import BotConfig
from research.noise.run import signals
from research.noise.signals import WARMUP, donchian, ema_cross, known, outcomes, play


def candles(n=5000, seed=4):
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(rng.normal(0.0002, 0.012, n) + 0.002 * np.sin(np.arange(n) / 180)))
    o = np.r_[100, c[:-1]]
    w = np.abs(rng.normal(0, 0.005, (2, n)))
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) * (1 + w[0]), "low": np.minimum(o, c) * (1 - w[1]), "close": c, "volume": rng.uniform(1, 9, n)},
                        index=pd.date_range("2020-01-01", periods=n, freq="4h", tz="UTC"))


@pytest.mark.parametrize("rule,strategy,params,kw", [
    (donchian, "donchian", dict(entry_period=55, exit_period=50, trend=200), {}),
    (donchian, "donchian", dict(entry_period=55, exit_period=50, trend=200, take_profit_atr=10_000.0, breakeven_at=2 / 10_000), {"even_at": 1.0}),
    (ema_cross, "ema_cross", dict(fast=50, slow=200, rsi_buy_max=70, stop_type="pct", stop_value=0.08), {}),
])
def test_same_trades_as_the_projects_backtester(rule, strategy, params, kw):
    df = candles(16_000)
    r = run_backtest(BotConfig(id="t", symbol="X/USDT", timeframe="4h", strategy_name=strategy, params=params), df.index[WARMUP], candles=df)
    t = outcomes(df, rule, **kw)
    t = t.iloc[play(t)]
    t = t[t["why"] != "open"]
    assert len(t) >= 8
    assert [x.entry_time for x in r.trades] == [df.index[i].isoformat() for i in t["bar"]]
    assert [x.exit_time for x in r.trades] == [df.index[i].isoformat() for i in t["end"]]
    assert [x.pnl_pct / 100 / (1 - x.initial_stop / x.entry_price) for x in r.trades] == pytest.approx(t["r"].tolist())


def test_nothing_from_the_future_is_known():
    df = candles()
    a, b = known(df), known(df.iloc[:3001])
    pd.testing.assert_frame_equal(a.iloc[:3001], b)


def test_a_skipped_signal_frees_the_bot_for_the_next_one():
    t = pd.DataFrame({"bar": [1, 5, 9, 30], "end": [20, 8, 12, 40], "why": ["stop", "stop", "signal", "stop"]})
    assert play(t).tolist() == [0, 3]
    assert play(t, [False, True, True, True]).tolist() == [1, 2, 3]
    assert play(t, [False, True, True, True], cool=3).tolist() == [1, 3]
    assert len(signals({"X": candles()}, donchian)) > 8


def test_news_windows_follow_new_york_time():
    from research.noise.news import CPI, FOMC, calendar, fake, windows
    ev = calendar("both")
    assert len(calendar("CPI")) == 107 and len(calendar("FOMC")) == sum(len(x.split()) for x in FOMC.values()) == 71
    assert len(CPI) == 9 and ev.is_monotonic_increasing and ev.is_unique
    # 13 February 2024, 08:30 in New York is 13:30 UTC in winter; 12 June 2024 is 12:30 UTC, with the Fed at 18:00 UTC
    at = pd.Series(pd.to_datetime(["2024-02-12 12:00", "2024-02-12 16:00", "2024-02-13 12:00", "2024-02-13 16:00", "2024-02-13 20:00", "2024-02-14 12:00", "2024-02-14 16:00"], utc=True))
    w = windows(at, calendar("CPI"))
    assert w["24h before"].tolist() == [False, True, True, False, False, False, False]
    assert w["first 4h close after"].tolist() == [False, False, False, True, False, False, False]
    assert w["4-24h after"].tolist() == [False, False, False, False, True, True, False]
    assert w["on the day"].tolist() == [False, False, True, True, True, False, False]
    june = windows(pd.Series(pd.to_datetime(["2024-06-12 16:00", "2024-06-12 20:00"], utc=True)), calendar("FOMC"))
    assert june["first 4h close after"].tolist() == [False, True] and june["24h before"].tolist() == [True, False]
    f = fake(ev, set(ev.date), np.random.default_rng(0))
    assert not set(f.date) & set(ev.date) and (f.dayofweek == ev.dayofweek).all() and (f.hour == ev.hour).all()
