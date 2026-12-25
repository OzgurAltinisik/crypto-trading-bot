"""The ideas of the third group of videos (FIKIRLER.md, "Üçüncü video grubu"), on the model's own trades.

    python -m research.btc_ai.ideas3 data         # stablecoins, BTC's market value and option volatility, once into data/outside
    python -m research.btc_ai.ideas3 underwater   # K1: does a breakout always lose first?
    python -m research.btc_ai.ideas3 halfway      # E2: wait until price comes back half of the leg
    python -m research.btc_ai.ideas3 structure    # X4: leave when the structure breaks
    python -m research.btc_ai.ideas3 vixfix       # F1: the rule of the video on 41 coins, then as a filter
    python -m research.btc_ai.ideas3 bots         # F1 in front of the Donchian bots
    python -m research.btc_ai.ideas3 outside      # D1, S1, S2: options and stablecoins
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import requests

from research.noise.data import load

from .core import BAR, C, DAY, H, L, MAX_DAYS, O, STOP, Market, btc, btc_2017, situations
from .ideas import KNOWN, gap, line, main_trades, months, play, ride
from .learner import one_at_a_time
from .run import EXAM, minute, report, show

DATA = Path(__file__).resolve().parents[2] / "data" / "outside"


def periods(m: Market, z: pd.DataFrame) -> dict[str, np.ndarray]:
    late = (z["start"] >= minute(m, EXAM)).to_numpy()
    return {"2020-2023": ~late, "2024 on": late}


def first(c: np.ndarray) -> int:
    i = int(c.argmax()) if len(c) else 0
    return i if len(c) and c[i] else len(c)


# ---------------------------------------------------------------- K1

def underwater() -> None:
    m = btc()
    go = main_trades(situations(m))
    state, rng = np.sign(m.votes - 2), np.random.default_rng(3)
    pools = {s: np.flatnonzero(state[:-10] == s) for s in (-1, 0, 1)}

    def lost_first(k: int, d: int, far: float) -> tuple[bool, bool]:
        """(went `far` R against the trade before making 1R, made 1R before its stop)"""
        s = m.long if d == 1 else m.short
        w, p, r = s.m1[BAR * (k + 1): BAR * (k + 1) + MAX_DAYS * DAY], s.b[k, C], STOP * s.atr[k]
        win = first(w[:, L] <= p - r)
        return first(w[:, H] >= p + far * r) <= win, win < first(w[:, H] >= p + r)

    for name, part in periods(m, go).items():
        z = go[part & (go["bar"] < len(m.votes) - 60)]
        for far in (0.1, 0.25, 0.5):
            a = np.array([lost_first(x.bar, x.dir, far) for x in z.itertuples()])
            b = np.array([lost_first(int(rng.choice(pools[int(state[x.bar])])), x.dir, far) for x in z.itertuples() for _ in range(4)])
            print(f"{name} | {far}R under water before +1R: breakouts {a[:, 0].mean():.0%} (of those that made 1R first {a[a[:, 1], 0].mean():.0%}), "
                  f"random entries in the same trend {b[:, 0].mean():.0%} ({b[b[:, 1], 0].mean():.0%})")


# ---------------------------------------------------------------- E2

def halfway_trades(m: Market, go: pd.DataFrame, level: float, leg: int, wait: int) -> tuple[pd.DataFrame, np.ndarray]:
    """A limit order at `level` of the way back from the new extreme to where the leg began; and which breaks never came back that far."""
    rows, gone = [], np.ones(len(go), bool)
    for q, x in enumerate(go.itertuples()):
        s = m.long if x.dir == 1 else m.short                              # the break goes down here, the way back is up
        top, low = s.b[max(0, x.bar - leg + 1): x.bar + 1, H].max(), s.b[x.bar, L]
        for j in range(x.bar + 1, min(x.bar + 1 + wait, len(s.b) - 1)):
            back = low + level * (top - low)
            if s.b[j, H] >= back:
                w = s.m1[j * BAR: (j + 1) * BAR]
                i = first(w[:, H] >= back)
                rows.append(ride(m, SimpleNamespace(dir=x.dir, bar=j - 1, start=j * BAR + i + 1, price=max(w[i, O], back))))
                gone[q] = False
                break
            low = min(low, s.b[j, L])
    return pd.DataFrame(rows, columns=["start", "end", "r"]).drop_duplicates("start").sort_values("start", ignore_index=True), gone


def halfway() -> None:
    m = btc()
    go = main_trades(situations(m))
    for name, part in periods(m, go).items():
        z = go[part].reset_index(drop=True)
        print("##", name)
        show("now: enter at once", report(m, play(m, z)))
        for level in (0.5, 0.7):
            for leg in (6, 12, 24):
                for wait in (10, 30, 60):
                    t, gone = halfway_trades(m, z, level, leg, wait)
                    show(f"E2 back {level}, leg {leg}, wait {wait}", report(m, one_at_a_time(t)))
                    if (leg, wait) == (12, 30):
                        print(f"{'':34} {gone.mean():.0%} never came back that far; entered at once those made {z['r'][gone].mean():+.2f}R each, the others {z['r'][~gone].mean():+.2f}R")


# ---------------------------------------------------------------- X4

def broken(s, n: int) -> np.ndarray:
    """4h closes above the last swing high (in the prices where the trade is a short). A swing is known n candles later."""
    h, c = pd.Series(s.b[:, H]), s.b[:, C]
    swing = h.where(h == h.rolling(2 * n + 1, center=True).max()).shift(n).ffill().to_numpy()
    return c > swing


def structure() -> None:
    m, old = btc(), btc_2017()
    go, early = main_trades(situations(m)), main_trades(situations(old))
    parts = {"2020-2023": (m, go[periods(m, go)["2020-2023"]]), "2024 on": (m, go[periods(m, go)["2024 on"]]), "2017-2019": (old, early)}
    rng, more = np.random.default_rng(1), {}
    monthly = lambda q, t, span: t.groupby(months(q, t))["r"].sum().reindex(span, fill_value=0).to_numpy()
    error = lambda x: x[rng.integers(0, len(x), (5000, len(x)))].sum(1).std()
    for name, (q, z) in parts.items():
        z = z.reset_index(drop=True)
        print("##", name)
        base = play(q, z)
        show("now: daily Heikin-Ashi turns", report(q, base))
        span = pd.period_range(months(q, z).min(), months(q, z).max(), freq="M")
        for n in (2, 3, 5, 10, 20):
            t = play(q, z, candle=False, leave={1: broken(q.long, n), -1: broken(q.short, n)})
            x = monthly(q, t, span) - monthly(q, base, span)
            more.setdefault(n, []).append(x)
            show(f"X4 structure, swings of {n}", report(q, t))
            print(f"{'':34} against now {x.sum():+.0f}R, t {x.sum() / error(x):+.1f}, without its best 2 months {np.sort(x)[:-2].sum():+.0f}R")
        show("fixed target 2R", report(q, play(q, z, target=2.0, candle=False)))
    print("## all years together, against now")
    for n, x in more.items():
        x = np.concatenate(x)
        print(f"swings of {n:2}: {x.sum():+.0f}R, t {x.sum() / error(x):+.1f}, without its best 2 months {np.sort(x)[:-2].sum():+.0f}R, without its best 4 {np.sort(x)[:-4].sum():+.0f}R, better in {(x > 0).sum()} months, worse in {(x < 0).sum()}")


# ---------------------------------------------------------------- F1

def days(df: pd.DataFrame) -> pd.DataFrame:
    d = df.resample("1D").agg({"open": "first", "high": "max", "low": "min", "close": "last"})
    return d[df["close"].resample("1D").count() == 6]


def rank(x: pd.Series, n: int = 252) -> pd.Series:
    lo, hi = x.rolling(n).min(), x.rolling(n).max()
    return 100 * (x - lo) / (hi - lo)


def near_top(d: pd.DataFrame) -> pd.Series:
    """The video's VixFix: how far today's low is below the highest close of 252 days, ranked against its own past year."""
    top = d["close"].rolling(252).max()
    return rank((top - d["low"]) / top)


def near_bottom(d: pd.DataFrame) -> pd.Series:
    low = d["close"].rolling(252).min()
    return rank((d["high"] - low) / low)


def video_rule(d: pd.DataFrame, need_rank: bool = True, hold: int = 10) -> pd.DataFrame:
    """Close beyond the 20-day range while the rank is 20 or less: in at the next open, out after ten days. 0.25% for costs and funding."""
    c, o = d["close"].to_numpy(), d["open"].to_numpy()
    up, down = c > d["high"].rolling(20).max().shift(1).to_numpy(), c < d["low"].rolling(20).min().shift(1).to_numpy()
    ready, r, free, rows = np.isfinite(near_top(d).to_numpy()), near_top(d).to_numpy(), -1, []
    for i in np.flatnonzero(ready & (up | down) & ((r <= 20) | (not need_rank))):
        if i <= free or i + 1 + hold >= len(c):
            continue
        side = 1 if up[i] else -1
        rows.append((d.index[i], side, 100 * (side * (o[i + 1 + hold] / o[i + 1] - 1) - 0.0025)))
        free = i + hold
    return pd.DataFrame(rows, columns=["day", "side", "pct"])


def vixfix() -> None:
    coins = {c: days(df) for c, df in load().items()}
    all_of = lambda need: pd.concat([t.assign(coin=c) for c, d in coins.items() if len(t := video_rule(d, need))])
    every, plain = all_of(True), all_of(False)
    year = lambda t: {int(k): f"{v:+.0f} ({n})" for k, v, n in t.groupby(t["day"].dt.year)["pct"].agg(["mean", "count"]).itertuples()}

    def tell(name: str, t: pd.DataFrame) -> None:
        g = t.groupby(t["day"].dt.to_period("M"))["pct"].agg(["sum", "count"]).to_numpy()
        i = np.random.default_rng(1).integers(0, len(g), (4000, len(g)))
        lo, hi = np.percentile(g[i, 0].sum(1) / g[i, 1].sum(1), [2.5, 97.5])
        print(f"{name:42} {len(t):4} trades, {t['pct'].mean():+.1f}% each ({lo:+.1f} .. {hi:+.1f}), long {t['pct'][t['side'] > 0].mean():+.1f}%, short {t['pct'][t['side'] < 0].mean():+.1f}% | {year(t)}")

    print("video, 40 unseen coins: +4.5% (1.6 .. 7.6) | 2020 +3, 2021 +23, 2022 -6, 2023 +4, 2024 +7, 2025 -7, 2026 +5")
    tell("the rule, 41 coins", every)
    tell("  the same without 'near the yearly high'", plain)
    for c in ("BTC", "ETH", "SOL"):
        tell(f"the rule, {c}", every[every["coin"] == c])
    tell("BTC without 'near the yearly high'", plain[plain["coin"] == "BTC"])
    m = btc()
    go, d = main_trades(situations(m)), coins["BTC"]
    known = pd.DataFrame({1: near_top(d), -1: near_bottom(d)})
    r = at(m, go, known)
    near = np.where(go["dir"] == 1, r[1], r[-1])
    for name, part in periods(m, go).items():
        z = go[part].reset_index(drop=True)
        line(f"F1 {name}: near the yearly extreme it breaks", gap(m, z, np.where(KNOWN(near[part]), near[part] <= 20, np.nan)))


def bots() -> None:
    """F1 in front of the live Donchian bots, judged like the filters in research/noise."""
    from research.noise.run import CUT, judge, later, signals
    from research.noise.signals import donchian
    data = load()
    known = {c: near_top(days(df)) for c, df in data.items()}

    def place(t: pd.DataFrame) -> np.ndarray:
        day = (t["time"] + pd.Timedelta(hours=4)).dt.floor("D") - pd.Timedelta(days=1)                # the last day that was over at the signal's close
        return np.array([known[c].get(d, np.nan) for c, d in zip(t["coin"], day)])

    for period, t in (("until 2023", signals({c: df[df.index < CUT] for c, df in data.items()}, donchian)), ("2024 onwards", later(data, donchian))):
        r = place(t)
        t, r = t[np.isfinite(r)].reset_index(drop=True), r[np.isfinite(r)]
        print(f"#### Donchian 55/50, {period}, signals with two years of history")
        for v in (10, 20, 33, 50):
            judge(f"F1 within {v} of the yearly high", t, r <= v)


# ---------------------------------------------------------------- D1, S1, S2

def at(m: Market, z: pd.DataFrame, daily: pd.DataFrame) -> dict:
    """The values of the last day that was over when the trade opened."""
    day = (m.t0 + pd.to_timedelta(z["start"], unit="min")).dt.floor("D") - pd.Timedelta(days=1)
    x = daily.copy()
    x.index = pd.DatetimeIndex(x.index).tz_localize(None)
    x = x[~x.index.duplicated()].reindex(day)
    return {c: x[c].to_numpy(float) for c in x}


def data() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    get = lambda url, **q: requests.get(url, params=q, timeout=60).json()
    def metric(coin: str, name: str) -> pd.Series:
        x = get("https://community-api.coinmetrics.io/v4/timeseries/asset-metrics", assets=coin, metrics=name, frequency="1d", start_time="2017-01-01", page_size=10000)["data"]
        return pd.Series({pd.Timestamp(r["time"][:10]): float(r[name]) for r in x if r.get(name)})

    x = get("https://stablecoins.llama.fi/stablecoincharts/all")
    every = pd.Series({pd.Timestamp(int(r["date"]), unit="s"): float(r["totalCirculatingUSD"]["peggedUSD"]) for r in x})
    big = pd.DataFrame({c: metric(c, "SplyCur") for c in ("usdt", "usdc", "busd", "dai", "sai", "tusd", "pax", "gusd", "husd")}).ffill(limit=3).sum(axis=1)
    # the first misses most of Tether until 2020, the second the newer coins: every day the fuller one counts
    pd.concat([every[~every.index.duplicated()], big], axis=1, sort=True).max(axis=1).rename("stable").to_csv(DATA / "stable.csv")
    metric("btc", "CapMrktCurUSD").rename("cap").to_csv(DATA / "cap.csv")
    rows, end = [], int(pd.Timestamp.now("UTC").timestamp() * 1000)
    while True:
        r = get("https://www.deribit.com/api/v2/public/get_volatility_index_data", currency="BTC", start_timestamp=1609459200000, end_timestamp=end, resolution="1D")["result"]
        rows += r["data"]
        if not r["continuation"]:
            break
        end = r["continuation"]
    pd.Series({pd.Timestamp(t, unit="ms"): c for t, _, _, _, c in rows}, name="dvol").sort_index().to_csv(DATA / "dvol.csv")
    for f in ("stable", "cap", "dvol"):
        s = daily(f)
        print(f, len(s), s.index[0].date(), s.index[-1].date(), f"{s.iloc[-1]:,.1f}")


def daily(name: str) -> pd.Series:
    s = pd.read_csv(DATA / f"{name}.csv", index_col=0, parse_dates=True).iloc[:, 0]
    return s[~s.index.duplicated()].sort_index()


def oscillator() -> pd.Series:
    """Standard deviations that BTC's value / stablecoin value lies above its own 200-day mean."""
    ratio = (daily("cap") / daily("stable")).dropna()
    return (ratio - ratio.rolling(200).mean()) / ratio.rolling(200).std(ddof=0)


def outside() -> None:
    m, s = btc(), oscillator()
    price = days(load()["BTC"])["close"]
    price.index = price.index.tz_localize(None)
    seen = {"2022-11-24": -1.16, "2023-01-29": 2.66, "2023-05-21": 0.909, "2024-01-25": 0.53, "2024-09-06": -2.22, "2024-11-15": 3.32, "2025-01-03": 1.23}
    print("oscillator, video / mine:", ", ".join(f"{d} {v:+.2f} / {s[d]:+.2f}" for d, v in seen.items()))
    plain = (price - price.rolling(200).mean()) / price.rolling(200).std(ddof=0)
    both = pd.DataFrame({"s": s, "p": plain}).dropna()
    print(f"moves together with the same sum on price alone: {both.corr().iloc[0, 1]:.2f}")
    for name, hit in (("S1 below -2", s < -2), ("S1 above +3", s > 3)):
        on, last = [], pd.Timestamp("2000-01-01")
        for day in s.index[hit & s.notna()]:
            if (day - last).days > 30:
                on.append(day)
            last = day
        for text, a, b in (("before the video", "2018-01-01", "2025-01-04"), ("after it", "2025-01-04", "2027-01-01")):
            part = [d for d in on if a <= str(d.date()) < b]
            out = []
            for n in (30, 60, 90):
                f = (price.shift(-n) / price - 1).dropna() * 100
                v = np.array([f[d + pd.Timedelta(days=1)] for d in part if d + pd.Timedelta(days=1) in f.index])     # signals whose days are over
                out.append(f"{n} days {v.mean():+.0f}% (any day {f[a:b].mean():+.0f}%), up {(v > 0).sum()} of {len(v)}" if len(v) else f"{n} days: none yet")
            print(f"{name} {text}: {len(part)} times {[str(d.date()) for d in part]} | " + ", ".join(out))
    grow = daily("stable").pct_change(30)
    x = pd.DataFrame({"ssro": s, "grow": grow.rolling(180).rank(pct=True), "dvol": daily("dvol").rolling(180).rank(pct=True)})
    for name, q, from_, to in (("2020-2023", m, "2020", "2024"), ("2024 on", m, "2024", "2030"), ("2018-2019", btc_2017(), "2018", "2020")):
        go = main_trades(situations(q))
        year = (q.t0 + pd.to_timedelta(go["start"], unit="min")).dt.year
        go = go[(year >= int(from_)) & (year < int(to))].reset_index(drop=True)
        v, side = at(q, go, x), go["dir"].to_numpy()
        ideas = {"D1 option volatility in its lowest 20%: good": (np.where(KNOWN(v["dvol"]), v["dvol"] <= 0.2, np.nan), 1),
                 "S1 longs while the oscillator is above +2: bad": (np.where(KNOWN(v["ssro"]) & (side == 1), v["ssro"] > 2, np.nan), -1),
                 "S1 the oscillator leaves room (below 0 long, above 0 short): good": (np.where(KNOWN(v["ssro"]), side * v["ssro"] < 0, np.nan), 1),
                 "S2 new stablecoins on the side of the trade: good": (np.where(KNOWN(v["grow"]), (v["grow"] > 0.5) == (side == 1), np.nan), 1),
                 "S2 longs with much new money (top half): good": (np.where(KNOWN(v["grow"]) & (side == 1), v["grow"] > 0.5, np.nan), 1)}
        print("##", name)
        for text, (yes, want) in ideas.items():
            if KNOWN(yes).sum() > 50:
                line(text, gap(q, go, yes), want)


if __name__ == "__main__":
    {f.__name__: f for f in (data, underwater, halfway, structure, vixfix, bots, outside)}[sys.argv[1]]()
