"""Strategies from videos, judged by what they did after the video was published (the /sinav page).

A strategy with a `rule` is recomputed from live candles, so its page keeps updating by itself. The others were measured
once; their numbers come from research/roadmap/SONUC.md and research/btc_ai/FIKIRLER.md.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

import numpy as np
import pandas as pd

from . import indicators as ind

FEE = 0.001                # per side
START = "2018-06-01"
WAITING_DAYS = 180         # younger than this: the exam is still running


def chandelier(df: pd.DataFrame, length: int = 20, mult: float = 5.0) -> np.ndarray:
    """In the market while the Chandelier Exit points up (TradingView rules, on closes). Known at each close."""
    c, a = df["close"].to_numpy(), (mult * ind.atr(df, length)).to_numpy()
    up, down = df["close"].rolling(length, min_periods=1).max().to_numpy() - a, df["close"].rolling(length, min_periods=1).min().to_numpy() + a
    side, out = 1, np.zeros(len(c), bool)
    for i in range(1, len(c)):
        if c[i - 1] > up[i - 1]:
            up[i] = max(up[i], up[i - 1])
        if c[i - 1] < down[i - 1]:
            down[i] = min(down[i], down[i - 1])
        side = 1 if c[i] > down[i - 1] else -1 if c[i] < up[i - 1] else side
        out[i] = side == 1
    return out


def trailing_10(df: pd.DataFrame) -> np.ndarray:
    """Buy the highest daily close of the last 30 days, sell on a daily close 10% under the best close since."""
    day = df["close"].resample("1D").last()
    c, held, top, state = day.to_numpy(), False, 0.0, np.zeros(len(day), bool)
    for i in range(30, len(c)):
        if held:
            top = max(top, c[i])
            held = c[i] > top * 0.9
        elif c[i] >= c[i - 30:i].max():
            held, top = True, c[i]
        state[i] = held
    known = pd.Series(state, index=day.index + pd.Timedelta(days=1))            # a day's close is known when the day is over
    return known.reindex(df.index + pd.Timedelta(hours=4), method="ffill").fillna(False).to_numpy(bool)


@dataclass(frozen=True)
class Exam:
    id: str
    title: str
    market: str
    video: str
    channel: str
    published: str
    claim: str
    rule: Optional[Callable[[pd.DataFrame], np.ndarray]] = None
    result: str = ""       # for the ones measured once
    verdict: str = ""      # "failed" | "unclear"


EXAMS = [
    Exam("chandelier", "Chandelier Exit", "BTC, 4 saatlik, yalnız long", "https://www.youtube.com/watch?v=UVRVqOlmE5w", "Roman - AlgoTrading Strategies", "2025-01-31",
         "Stop, son 20 mumun en yüksek kapanışının 5 ATR altından gelir. Videodaki test parayı yaklaşık 25 katına çıkarıyor.", chandelier),
    Exam("trailing-10", "%10 geriden gelen stop", "BTC, günlük, yalnız long", "https://www.youtube.com/watch?v=hyZiqlgxVNQ", "ALGO TRADER ZERO", "2026-12-12",
         "Bir ayın en yüksek kapanışında al, en iyi kapanıştan %10 düşünce sat. Videoda denenen 38 genişliğin en iyisi: 2018'den beri 10.000 $ 118.414 $ olmuş.", trailing_10),
    Exam("open-interest", "Open interest kalıpları", "BTC, 4 saatlik", "https://www.youtube.com/watch?v=KUCRX29d9_8", "BikoTrading", "2025-09-12",
         "Stop avı, tuzak ve kırılım kalıpları; başlıkta \"win rate 90%\" yazıyor.",
         result="Eylül 2020 - Aralık 2026 arasında 212 kez görüldü. 3 gün sonra kalıbın dediği yönde olan: %35 - %49. Video eşik vermediği için sınırları biz seçtik.", verdict="failed"),
    Exam("ema-alma-adx", "EMA 12/26 + ALMA + ADX", "Bybit, birçok coin", "https://www.youtube.com/watch?v=KgtF_tA00Vs", "Tradingade", "2024-12-04",
         "Listenin ilk sırası +%218. Liste, denenen coin ve zaman dilimlerini kâra göre sıralıyor.",
         result="Göstergenin kodu kapalı, aynı sonucu üretemedik. Yakın kopyalarımız videodan sonra yoruma göre -%51 ile +%24 arasında kaldı.", verdict="unclear"),
]


def account(df: pd.DataFrame, state: np.ndarray) -> pd.Series:
    """Value of 1.0 that is fully in or out at every close, fees paid."""
    s = state.astype(float)
    r = df["close"].pct_change().fillna(0).to_numpy() * np.r_[0.0, s[:-1]] - np.abs(np.diff(np.r_[0.0, s])) * FEE
    return pd.Series((1 + r).cumprod(), index=df.index)


def grade(exam: Exam, df: pd.DataFrame) -> dict:
    """`df`: 4h candles. What 1,000 $ became until the video and what 1,000 $ became after it, against simply holding."""
    out = {"id": exam.id, "title": exam.title, "market": exam.market, "video": exam.video, "channel": exam.channel, "published": exam.published,
           "claim": exam.claim, "result": exam.result, "verdict": exam.verdict}
    if exam.rule is None:
        return out
    value, hold = account(df, exam.rule(df))[START:], df["close"][START:]
    day = pd.Timestamp(exam.published, tz="UTC")
    then = value[:day + pd.Timedelta(days=1)].index[-1]
    after, held = value[then:], hold[then:]
    gain = after.iloc[-1] / after.iloc[0]
    young = (df.index[-1] - day).days < WAITING_DAYS
    weekly = pd.concat([value / value.iloc[0], hold / hold.iloc[0]], axis=1).resample("W-MON", label="left", closed="left").last().dropna()
    return out | {
        "verdict": "running" if young else "held" if gain > 1 else "failed",
        "until": 1000 * value[then] / value.iloc[0], "since": 1000 * gain, "hold_since": 1000 * held.iloc[-1] / held.iloc[0],
        "fall_since": (after / after.cummax() - 1).min() * 100, "hold_fall_since": (held / held.cummax() - 1).min() * 100,
        "updated": df.index[-1].isoformat(),
        "series": [{"time": int(t.timestamp()), "value": round(1000 * a, 1), "hold": round(1000 * b, 1)} for t, a, b in weekly.itertuples()]}
