"""The portfolio account of the roadmap study must agree with the project's backtester, and the Chandelier Exit must not look ahead."""
import numpy as np
import pytest

from cryptobot.account import Sizing
from cryptobot.backtest import run_backtest
from cryptobot.config import BotConfig
from research.noise.signals import WARMUP, donchian, outcomes
from research.roadmap.breadth import account, steps
from research.roadmap.videos import chandelier
from tests.test_noise import candles


def test_one_coin_portfolio_matches_the_backtester():
    df = candles(6000)
    bot = BotConfig(id="t", symbol="X/USDT", timeframe="4h", strategy_name="donchian", params=dict(entry_period=55, exit_period=50, trend=200), sizing=Sizing(risk_per_trade=0.01))
    r = run_backtest(bot, df.index[WARMUP], candles=df)
    assert len(r.trades) > 10 and max(t.position_pct for t in r.trades) < 100
    a, b = steps(df, outcomes(df, donchian))
    e = account(a.to_frame("X"), b.to_frame("X"), 0.01)
    # the live bots also count the exit fee at the stop when sizing, so their positions are 2-4% smaller
    assert e.iloc[-1] == pytest.approx(r.equity.iloc[-1] / 10_000, rel=0.05)


def test_chandelier_only_knows_the_past():
    df = candles(1500)
    a, b = chandelier(df), chandelier(df.iloc[:900])
    assert np.array_equal(a[:900], b) and 0.2 < a.mean() < 0.9
