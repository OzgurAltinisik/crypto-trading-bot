"""Would looking at the last three years only have been better? Plan: PLAN.md, part C.

    python -m research.roadmap.recent settings | memory | ideas
"""
from __future__ import annotations

import sys
from collections import deque
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from research.btc_ai import ideas, ideas3
from research.btc_ai.core import BAR, C, H, L, Market, btc, btc_2017, situations
from research.btc_ai.flow import Flow
from research.btc_ai.ideas import KNOWN, gap, main_trades, months, play
from research.btc_ai.learner import MIN_CERTAINTY, MIN_SCORE, ReportCards, cards, one_at_a_time
from research.btc_ai.run import minute, report, show
from research.noise.data import load
from research.noise.run import signals
from research.noise.signals import donchian
from research.vh_lines.data import funding

YEARS = range(2021, 2027)


def t_value(x: np.ndarray) -> float:
    """Whole months are resampled, because trades of one month move together."""
    return x.sum() / x[np.random.default_rng(1).integers(0, len(x), (4000, len(x)))].sum(1).std()


# ---------------------------------------------------------------- C1

def _length(n: int) -> pd.DataFrame:
    t = signals(load(), donchian, n=n)
    return t[t["base"]].assign(n=n)


def settings() -> None:
    with ProcessPoolExecutor(5) as ex:
        t = pd.concat(ex.map(_length, (20, 35, 55, 80, 120)))
    t["r"] = t["r"].clip(-1.5, 15)
    rows = []
    for year in YEARS:
        now, end = pd.Timestamp(f"{year}-01-01", tz="UTC"), pd.Timestamp(f"{year + 1}-01-01", tz="UTC")
        known, later = t[t["out"] < now], t[(t["time"] >= now) & (t["time"] < end)]
        for coin, x in later.groupby("coin"):
            past = known[known["coin"] == coin]
            best = {}
            for name, p in (("last 3 years", past[past["time"] >= now - pd.DateOffset(years=3)]), ("all years", past)):
                s = p.groupby("n")["r"].agg(["mean", "count"])
                s = s[s["count"] >= 10]["mean"]
                if len(s) == 5:
                    best[name] = s.idxmax()
            if len(best) == 2:
                for name, n in (*best.items(), ("always 55", 55)):
                    rows.append(x[x["n"] == n].assign(way=name, year=year))
                rows.append(x.assign(way="mean of the five", year=year, r=x["r"] / 5))
                rows.append(pd.DataFrame({"way": ["same choice"], "r": [float(len(set(best.values())) == 1)], "year": [year]}))
    a = pd.concat(rows)
    same = a[a["way"] == "same choice"]
    a = a[a["way"] != "same choice"]
    span = sorted(a["time"].dt.strftime("%Y%m").unique())
    month = {w: x.groupby(x["time"].dt.strftime("%Y%m"))["r"].sum().reindex(span, fill_value=0).to_numpy() for w, x in a.groupby("way")}
    for w, x in a.groupby("way"):
        k = len(x) / (5 if w == "mean of the five" else 1)
        print(f"{w:18} next year {x['r'].sum() / k:+.3f}R a trade ({k:.0f} trades), sum {x['r'].sum():+.0f}R | {({int(y): round(v) for y, v in x.groupby('year')['r'].sum().items()})}")
    d = month["last 3 years"] - month["all years"]
    print(f"chosen by the last 3 years minus chosen by all years: {d.sum():+.0f}R, t {t_value(d):+.1f} | both chose the same setting in {same['r'].mean():.0%} of {len(same)} cases")


# ---------------------------------------------------------------- C2

def whole() -> Market:
    """BTC since August 2017: spot until the futures begin."""
    old, new = btc_2017(), btc()
    n = int((new.t0 - old.t0) / pd.Timedelta(minutes=1))
    before = pd.Series(0.0001, index=pd.date_range(old.t0, new.t0, freq="8h", inclusive="left"))
    return Market(old.t0, np.vstack([old.m1[:n], new.m1]), pd.concat([before, funding("BTC")]))


def learn(d: pd.DataFrame, first: int, years: float) -> pd.DataFrame:
    """learner.learn, but a paper trade is forgotten `years` after it closed."""
    card, parent = cards(d)
    r, start, end = d["r"].to_numpy(), d["start"].to_numpy(), d["end"].to_numpy()
    closing, book, taken, j, free, held = np.argsort(end, kind="stable"), ReportCards(), [], 0, -1, deque()
    for _, rows in d.groupby("bar", sort=True).indices.items():
        now = start[rows[0]]
        while j < len(d) and end[closing[j]] < now:
            q = closing[j]
            book.add(card[q], parent[q], r[q])
            held.append(q)
            j += 1
        while held and end[held[0]] < now - years * 365.25 * 1440:
            q = held.popleft()
            v = min(max(r[q], -1.5), 5.0)
            for key in (card[q], "^" + parent[q]):
                book.n[key] -= 1
                book.sum[key] -= v
            book.all = [book.all[0] - 1, book.all[1] - v, book.all[2] - v * v]
        if now < first or now <= free:
            continue
        best = max(rows, key=lambda q: book.score(card[q], parent[q])[0])
        m, z = book.score(card[best], parent[best])
        if m > MIN_SCORE and z > MIN_CERTAINTY:
            taken.append(best)
            free = end[best]
    return d.iloc[taken].reset_index(drop=True)


def memory() -> None:
    from research.btc_ai.learner import learn as original
    m = whole()
    d = situations(m)
    first = minute(m, "2021-01-01")
    full = learn(d, first, 99)
    assert full["start"].tolist() == original(d, first)[0]["start"].tolist()                      # nothing forgotten = the live model
    span = pd.period_range("2021-01", "2026-12", freq="M")
    monthly = lambda t: t.groupby(months(m, t))["r"].sum().reindex(span, fill_value=0).to_numpy()
    show("learns from all years", report(m, full))
    for years in (2, 3, 5):
        t = learn(d, first, years)
        x = monthly(t) - monthly(full)
        show(f"learns from the last {years} years", report(m, t))
        print(f"{'':34} against all years {x.sum():+.0f}R, t {t_value(x):+.1f}")


# ---------------------------------------------------------------- C3

def _waits(m: Market, go: pd.DataFrame, give_up: bool, wait: int) -> pd.DataFrame:
    """E1, as in ideas.retest."""
    rows = []
    for x in go.itertuples():
        s = m.long if x.dir == 1 else m.short
        level = s.b[x.bar - round(x.age * 6), L]
        out = s.b[x.bar, C] < level
        if give_up and not out:
            continue
        for k in range(x.bar + 1, min(x.bar + 1 + wait, len(s.b) - 1)):
            if give_up and s.b[k, C] >= level:
                break
            if out and s.b[k, C] < level and s.b[k, H] >= level - 0.25 * s.atr[k]:
                rows.append(m.trade(k, x.dir))
                break
            out = out or s.b[k, C] < level
    return one_at_a_time(pd.DataFrame([r for r in rows if r]).drop_duplicates("start").sort_values("start", ignore_index=True))


def _part(name: str) -> dict[str, float]:
    """t of every idea ever tried, in the direction it was claimed, on one period."""
    m = btc_2017() if name == "2017-2019" else btc()
    d = situations(m)
    late = d["start"] >= minute(m, "2024-01-01")
    d = d if name == "2017-2019" else d[late if name == "2024-2026" else ~late]
    d = d.reset_index(drop=True)
    go, fade = main_trades(d), main_trades(d, False)
    f = Flow(m, spot=name == "2017-2019")
    z, y = ideas.features(m, f, go), ideas.features(m, f, fade)
    out = {}
    with np.errstate(all="ignore"):
        for text, x, col, want in (("O1 stop avı, dönüş", y, "oi_drop", 1), ("O1 stop avı, devam kötü", z, "oi_drop", -1), ("O2 açık pozisyon birikmiş", z, "oi_built", 1), ("O3 tuzak", z, "stuck", -1),
                                   ("C1 alım önceden birikmiş", z, "bought_before", 1), ("C2 alım kırılımda sıçramış", z, "spike", -1), ("C3 yeni uç, net satış", z, "tired", -1),
                                   ("C4 açık pozisyon + alım", z, "both_up", 1), ("C4 kapatma", z, "covering", -1)):
            v = x[col].to_numpy(float)
            if KNOWN(v).sum() > 50 and 5 < np.nansum(v) < KNOWN(v).sum() - 5:
                out[text] = gap(m, x, v)[5] * want
        s, grow, vol = ideas3.oscillator(), ideas3.daily("stable").pct_change(30), ideas3.daily("dvol")
        day = ideas3.days(load()["BTC"])
        v = ideas3.at(m, go, pd.DataFrame({"s": s, "g": grow.rolling(180).rank(pct=True), "d": vol.rolling(180).rank(pct=True)}))
        near = ideas3.at(m, go, pd.DataFrame({1: ideas3.near_top(day), -1: ideas3.near_bottom(day)}))
        side = go["dir"].to_numpy()
        near = np.where(side == 1, near[1], near[-1])
        for text, x, known, want in (("F1 yıllık uca yakın", near <= 20, near, 1), ("D1 opsiyon oynaklığı düşük", v["d"] <= .2, v["d"], 1), ("S1 gösterge yüksekken long kötü", v["s"] > 2, np.where(side == 1, v["s"], np.nan), -1),
                                     ("S1 göstergede yer var", side * v["s"] < 0, v["s"], 1), ("S2 yeni para işlem yönünde", (v["g"] > .5) == (side == 1), v["g"], 1), ("S2 yeni para, long", v["g"] > .5, np.where(side == 1, v["g"], np.nan), 1)):
            if KNOWN(known).sum() > 50:
                out[text] = gap(m, go, np.where(KNOWN(known), x, np.nan))[5] * want
    span = pd.period_range(months(m, go).min(), months(m, go).max(), freq="M")
    monthly = lambda t: t.groupby(months(m, t))["r"].sum().reindex(span, fill_value=0).to_numpy()
    base = monthly(play(m, go))
    ways = {f"X1 iz süren stop {w} ATR": {"trail_atr": w, "candle": False} for w in (1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0)}
    ways |= {f"X2 iz süren stop %{w * 100:.0f}": {"trail_pct": w, "candle": False} for w in (.03, .05, .08, .10, .12, .15, .20)}
    ways |= {"X3 yarısını 2R'de al": {"half_at": 2.0}} | {f"{r:.0f}R'de başa baş": {"even_at": r} for r in (1.0, 2.0, 3.0)}
    ways |= {f"hedef {r:.0f}R, 2R'de başa baş": {"target": r, "even_at": 2.0, "candle": False} for r in (3.0, 4.0, 5.0, 6.0)} | {"hedef 2R": {"target": 2.0, "candle": False}}
    ways |= {f"X4 yapı bozulunca çık ({n})": {"candle": False, "leave": {1: ideas3.broken(m.long, n), -1: ideas3.broken(m.short, n)}} for n in (2, 3, 5, 10, 20)}
    for text, how in ways.items():
        out[text] = t_value(monthly(play(m, go, **how)) - base)
    for give_up in (True, False):
        for wait in (10, 30, 60):
            out[f"E1 çizgiye dönüşü bekle {wait}{' (içeri kapanırsa vazgeç)' if give_up else ''}"] = t_value(monthly(_waits(m, go, give_up, wait)) - base)
    for level in (0.5, 0.7):
        for leg in (6, 12, 24):
            for wait in (10, 30, 60):
                out[f"E2 bacağın {level} dönüşü, {leg}/{wait}"] = t_value(monthly(one_at_a_time(ideas3.halfway_trades(m, go, level, leg, wait)[0])) - base)
    return out


def every_idea() -> None:
    names = ("2024-2026", "2020-2023", "2017-2019")
    with ProcessPoolExecutor(3) as ex:
        t = pd.DataFrame(dict(zip(names, ex.map(_part, names))))
    t = t.sort_values("2024-2026", ascending=False)
    print(f"{len(t)} tests. Passing (t >= 1.5) on 2024-2026 alone: {(t['2024-2026'] >= 1.5).sum()}, on 2020-2023 alone: {(t['2020-2023'] >= 1.5).sum()}, on 2017-2019 alone: {(t['2017-2019'] >= 1.5).sum()}")
    print(t.head(14).round(1).to_string())
    print("the best of the older years:")
    print(t.sort_values("2020-2023", ascending=False).head(8).round(1).to_string())
    print("how alike the periods rank the ideas (1 = the same order, 0 = no relation):", t.corr(method="spearman").round(2).to_dict())


if __name__ == "__main__":
    {"settings": settings, "memory": memory, "ideas": every_idea}[sys.argv[1]]()
