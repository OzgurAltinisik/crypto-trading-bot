"""Runs the BTC learner described in PROTOKOL.md.

    python -m research.btc_ai.run dev      # 2021-2023, the years the design was made on
    python -m research.btc_ai.run check    # hide the future, recompute trades from raw candles
    python -m research.btc_ai.run exam     # 2024 - today, runs once
    python -m research.btc_ai.run old      # the hand-written rule on 2017-2019, runs once
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from research.vh_lines.data import funding

from .core import BAR, COST, DAY, Market, btc, btc_2017, situations
from .learner import follow_rule, learn, one_at_a_time

OUT = Path(__file__).parent / "results"
EXAM = pd.Timestamp("2024-01-01")


def minute(m: Market, t) -> int:
    return int((pd.Timestamp(t) - m.t0) / pd.Timedelta(minutes=1))


def report(m: Market, t: pd.DataFrame) -> dict:
    """Averages in R (1 R = the amount lost at the stop); the interval resamples whole months."""
    when = m.t0 + pd.to_timedelta(t["start"], unit="min")
    g = t.groupby(when.dt.to_period("M"))["r"].agg(["sum", "count"]).to_numpy()
    i = np.random.default_rng(1).integers(0, len(g), (5000, len(g)))
    mean = g[i, 0].sum(1) / g[i, 1].sum(1)
    eq = np.r_[1.0, (1 + 0.01 * t["r"]).cumprod()]                       # 1% of the account at risk per trade
    return {"trades": len(t), "win": float((t["r"] > 0).mean()), "mean_r": float(t["r"].mean()), "lo": float(np.percentile(mean, 5)),
            "hi": float(np.percentile(mean, 95)), "sum_r": float(t["r"].sum()), "return_1pct": float(eq[-1] - 1),
            "maxdd": float((eq / np.maximum.accumulate(eq) - 1).min()), "without_best3": float(t["r"].sort_values()[:-3].mean()),
            "years": {int(k): round(float(v), 1) for k, v in t.groupby(when.dt.year)["r"].sum().items()}}


def show(name: str, s: dict) -> None:
    print(f"{name:34} trades {s['trades']:4} | win {s['win']:.0%} | mean {s['mean_r']:+.2f}R ({s['lo']:+.2f}/{s['hi']:+.2f}) | sum {s['sum_r']:+.0f}R | "
          f"1% risk {s['return_1pct']:+.0%}, worst fall {s['maxdd']:.0%} | without best 3 {s['without_best3']:+.2f}R | {s['years']}")


def _random(a: tuple) -> list[float]:
    """Mean result of as many trades, same direction and same trend state, opened at random 4h closes of the period."""
    t, first, until, seed, n = a
    m = btc_2017() if until == "2017" else btc(until)
    rng = np.random.default_rng(seed)
    bars = np.arange(first // BAR, len(m.votes) - 1)
    state = np.sign(m.votes[bars] - 2)
    pools = {s: bars[state == s] for s in (-1, 0, 1)}
    want = list(zip(t["dir"], np.sign(m.votes[t["bar"]] - 2)))
    memo: dict = {}

    def trade(k, d):
        if (k, d) not in memo:
            memo[k, d] = m.trade(int(k), int(d))
        return memo[k, d]

    out = []
    for _ in range(n):
        x = [trade(rng.choice(pools[s]), d) for d, s in want]
        out.append(one_at_a_time(pd.DataFrame(x).sort_values("start", ignore_index=True))["r"].mean())
    return out


def random_entries(t: pd.DataFrame, first: int, until: str | None, n: int = 400) -> np.ndarray:
    with ProcessPoolExecutor(4) as ex:
        return np.concatenate(list(ex.map(_random, [(t[["dir", "bar"]], first, until, 11 + i, n // 4) for i in range(4)])))


def dev() -> None:
    m = btc("2024-01-01")
    d = situations(m)
    first = minute(m, "2021-01-01")
    ai, book = learn(d, first)
    show("learner 2021-2023", report(m, ai))
    show("rule 2021-2023", report(m, follow_rule(d, first)))
    show("rule 2020-2023", report(m, follow_rule(d, 0)))
    show("fading paired wicks 2020-2023", report(m, one_at_a_time(d[~d["follow"] & (d["line"] == "paired")])))
    print(book_table(book).to_string(index=False))


def book_table(book) -> pd.DataFrame:
    rows = []
    for key, n in book.n.items():
        if not key.startswith("^"):
            m, z = book.score(key, key.rsplit("/", 1)[0])
            rows.append({"card": key, "paper trades": int(n), "average": round(book.sum[key] / n, 2), "score": round(m, 2), "certainty": round(z, 1)})
    return pd.DataFrame(rows).sort_values("score", ascending=False)


def exam() -> None:
    lock = OUT / "exam.json"
    if lock.exists():
        sys.exit(f"already run once: {lock}")
    OUT.mkdir(exist_ok=True)
    m = btc()
    d = situations(m)
    first = minute(m, EXAM)
    ai, book = learn(d, first)
    res = {"learner": report(m, ai), "rule": report(m, follow_rule(d, first)), "rule without crowd filter": report(m, follow_rule(d, first, False)),
           "fading paired wicks, same exits": report(m, one_at_a_time(d[~d["follow"] & (d["line"] == "paired") & (d["start"] >= first)]))}
    rnd = {k: random_entries(t, first, None) for k, t in (("learner", ai), ("rule", follow_rule(d, first)))}
    for k, b in rnd.items():
        res[k]["random_beaten"], res[k]["random_median"] = float((b < res[k]["mean_r"]).mean()), float(np.median(b))
    s = res["learner"]
    up = sum(v > 0 for v in s["years"].values())
    ok = {"60 trades": s["trades"] >= 60, "mean and lower bound > 0": s["mean_r"] > 0 and s["lo"] > 0, "beats 95% of random entries": s["random_beaten"] >= 0.95, "2 of 3 years up": up >= 2}
    verdict = "PASSED" if all(ok.values()) else "PROMISING" if ok["60 trades"] and s["mean_r"] > 0 and s["random_beaten"] >= 0.80 and up >= 2 else "NOT PASSED"
    lock.write_text(json.dumps({"results": res, "criteria": ok, "verdict": verdict}, indent=1), encoding="utf-8")
    when = lambda c, t: t.assign(**{c: m.t0 + pd.to_timedelta(t[c], unit="min")})
    when("end", when("start", ai)).to_csv(OUT / "exam_trades.csv", index=False)
    book_table(book).to_csv(OUT / "report_cards.csv", index=False)
    for k, v in res.items():
        show(k, v)
    for k in rnd:
        print(f"{k}: random entries median {res[k]['random_median']:+.2f}R, beaten {res[k]['random_beaten']:.0%}")
    print(ai.groupby("card")["r"].agg(["count", "mean", "sum"]).round(2).to_string())
    print(book_table(book).to_string(index=False))
    print(ok, verdict)


def old() -> None:
    lock = OUT / "exam_2017.json"
    if lock.exists():
        sys.exit(f"already run once: {lock}")
    OUT.mkdir(exist_ok=True)
    m = btc_2017()
    d = situations(m)
    t = follow_rule(d, 0, False)
    res = {"rule without crowd filter": report(m, t), "fading paired wicks, same exits": report(m, one_at_a_time(d[~d["follow"] & (d["line"] == "paired")]))}
    b = random_entries(t, 300 * BAR, "2017")
    s = res["rule without crowd filter"]
    s["random_beaten"], s["random_median"] = float((b < s["mean_r"]).mean()), float(np.median(b))
    lock.write_text(json.dumps(res, indent=1), encoding="utf-8")
    for k, v in res.items():
        show(k, v)
    print(f"random entries median {s['random_median']:+.2f}R, beaten {s['random_beaten']:.0%}")


def _null(seed: int) -> tuple[float, int, float, int]:
    """Same volatility and volume, every minute's direction drawn by coin toss: nothing to learn, so nothing to earn."""
    m = btc("2024-01-01")
    x = np.log(m.m1[:, :4])
    flip = np.random.default_rng(seed).random(len(x)) < 0.5
    move, up, down = x[:, 3] - x[:, 0], x[:, 1] - x[:, 0], x[:, 2] - x[:, 0]
    move, up, down = np.where(flip, -move, move), np.where(flip, -down, up), np.where(flip, -up, down)
    o = np.cumsum(move) - move
    fake = np.column_stack([np.exp(o + k) * 20000 for k in (0 * move, up, down, move)] + [m.m1[:, 4]])
    q = Market(m.t0, fake, pd.Series(0.0, index=pd.date_range(m.t0, periods=3, freq="8h")))
    d = situations(q)
    a, b = learn(d, 0)[0], follow_rule(d, 0)
    return a["r"].sum(), len(a), b["r"].sum(), len(b)


def _cut(until: str) -> str:
    full, part = btc("2024-01-01"), btc(until)
    a, b = situations(full), situations(part)
    end = len(part.m1) - 1
    cols = ["bar", "swept", "dir", "follow", "line", "trend", "crowded", "start", "end", "why"]
    x, y = (d[d["end"] < end].reset_index(drop=True) for d in (a, b))
    assert x[cols].equals(y[cols]) and np.allclose(x["r"], y["r"]), until
    ta, tb = (learn(d, 0)[0] for d in (a, b))
    ta, tb = (t[t["end"] < end].reset_index(drop=True) for t in (ta, tb))
    assert ta["start"].tolist() == tb["start"].tolist() and np.allclose(ta["score"], tb["score"]), until
    return f"data hidden after {until}: {len(x)} situations and {len(ta)} decisions unchanged"


def check() -> None:
    """Uses 2020-2023 only, so it says nothing about the exam."""
    with ProcessPoolExecutor(4) as ex:
        for line in ex.map(_cut, ("2021-03-10 07:13", "2022-02-02 16:00", "2022-11-09 03:59", "2023-08-17 21:40")):
            print(line)
        x = np.array(list(ex.map(_null, range(16))))
    print(f"coin-toss prices: learner {x[:, 0].sum() / x[:, 1].sum():+.3f}R over {x[:, 1].sum():.0f} trades, "
          f"rule {x[:, 2].sum() / x[:, 3].sum():+.3f}R over {x[:, 3].sum():.0f} (costs alone are about -0.04R)")
    m = btc("2024-01-01")
    rates = funding("BTC")
    for t in learn(situations(m), 0)[0].itertuples():
        x = m.m1[t.start:t.end + 1]
        stop = t.entry * (1 - t.dir * t.risk_pct)
        assert m.m1[t.start - 1, 3] == t.entry
        assert not len(x[:-1]) or (x[:-1, 2].min() > stop if t.dir == 1 else x[:-1, 1].max() < stop), t
        if t.why == "stop":
            assert x[-1, 2] <= stop if t.dir == 1 else x[-1, 1] >= stop, t
        else:
            assert t.why == "open" or ((t.end + 1) % DAY == 0 and x[-1, 3] == t.exit), t
        begin, end = (m.t0 + pd.Timedelta(minutes=int(v)) for v in (t.start, t.end))
        paid = rates[(rates.index > begin) & (rates.index <= end)].sum() * t.dir
        assert abs((t.dir * (t.exit / t.entry - 1) - COST - paid) / t.risk_pct - t.r) < 1e-6, t
    print("trades recomputed from raw candles ok")


if __name__ == "__main__":
    {"dev": dev, "check": check, "exam": exam, "old": old}[sys.argv[1]]()
