"""Does a filter in front of the rule bots help? The plan is in PROTOKOL.md.

    python -m research.noise.run size      # how much the bots lose to noise
    python -m research.noise.run rules     # F1-F6 on the design years (until the end of 2023)
    python -m research.noise.run ai ["EMA 50/200"]   # the two-stage model on 2020-2023
    python -m research.noise.run check     # what passed, once, on 2024 onwards
    python -m research.noise.run info      # after the decision: the main suggestions on 2024 onwards
    python -m research.noise.run worth     # how good a helper would have to be
    python -m research.noise.run spread    # my alternative: five channel lengths side by side
    python -m research.noise.run recent    # the live rule period by period, with ranges (README)
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from .data import load
from .signals import FEE, OWN, WARMUP, donchian, ema_cross, known, outcomes, play

RULES = {"Donchian 55/50": donchian, "EMA 50/200": ema_cross}
CUT = pd.Timestamp("2024-01-01", tz="UTC")


def signals(data: dict, rule, **kw) -> pd.DataFrame:
    """All signals of all coins with their results; `base` = the bot takes it when it takes everything it can."""
    parts = []
    for coin, df in data.items():
        t = outcomes(df, rule, **kw)
        if len(t):
            t["base"] = False
            t.iloc[play(t), t.columns.get_loc("base")] = True
            parts.append(t.assign(coin=coin, time=df.index[t["bar"]], out=df.index[t["end"]]))
    return pd.concat(parts, ignore_index=True)


def worst_fall(t: pd.DataFrame) -> float:
    s = t.sort_values("out")["r"].cumsum().to_numpy()
    return float((s - np.maximum.accumulate(np.r_[0, s])[1:]).min()) if len(s) else 0.0


def size() -> None:
    data = load()
    for name, rule in RULES.items():
        t = signals(data, rule)
        t = t[t["base"] & (t["why"] != "open")]
        for who, x in (("BTC+ETH+SOL", t[t["coin"].isin(OWN)]), ("41 coins", t)):
            r = x["r"].to_numpy()
            quick = (r <= 0) & ((x["out"] - x["time"]) <= pd.Timedelta(days=3)).to_numpy()
            top = np.sort(r)[::-1]
            n = max(1, len(r) // 10)
            print(f"{name:15} {who:12} trades {len(r):5} | win {np.mean(r > 0):.0%} | mean {r.mean():+.2f}R | sum {r.sum():+.0f}R | worst fall {worst_fall(x):.0f}R | "
                  f"lost within 3 days: {quick.mean():.0%} of trades, {r[quick].sum():+.0f}R | best 10%: {top[:n].sum():+.0f}R, all others {top[n:].sum():+.0f}R")


def recent() -> None:
    """How sure can we be of the live Donchian rule in each period? Whole months are resampled, because coins move together."""
    t = signals(load(), donchian)
    t = t[t["base"]]
    for who, own in (("BTC+ETH+SOL", t[t["coin"].isin(OWN)]), ("41 coins", t)):
        for name, a, b in (("2018-2020", "2018", "2021"), ("2021-2023", "2021", "2024"), ("2024", "2024", "2025"), ("2025 on", "2025", "2100")):
            x = own[(own["time"] >= a) & (own["time"] < b)]
            g = x.groupby(x["time"].dt.strftime("%Y%m"))["r"].agg(["sum", "count"]).to_numpy()
            s = g[np.random.default_rng(1).integers(0, len(g), (10_000, len(g)))].sum(1)
            lo, hi = np.percentile(s[:, 0] / s[:, 1], [2.5, 97.5])
            print(f"{who:12} {name:10} {len(x):5} trades | {x['r'].mean():+.2f}R each (95% {lo:+.2f} .. {hi:+.2f}) | win {(x['r'] > 0).mean():.0%} | last entry {x['time'].max():%Y-%m-%d}")


def gap(t: pd.DataFrame, keep: np.ndarray) -> tuple[float, float, float]:
    """(mean of what is kept, mean of what is thrown away, t of the difference). Coins move together, so whole months are resampled."""
    r, k, g = t["r"].clip(-1.5, 15).to_numpy(), keep.astype(float), pd.factorize(t["time"].dt.strftime("%Y%m"))[0]
    a = np.zeros((g.max() + 1, 4))
    np.add.at(a, g, np.column_stack([k * r, k, (1 - k) * r, 1 - k]))
    s = a[np.random.default_rng(1).integers(0, len(a), (2000, len(a)))].sum(1)
    n = a.sum(0)
    yes, no = n[0] / n[1], n[2] / max(n[3], 1e-9)
    with np.errstate(all="ignore"):
        return yes, no, (yes - no) / np.nanstd(s[:, 0] / s[:, 1] - s[:, 2] / s[:, 3])


def own(t: pd.DataFrame, keep: np.ndarray, cool: int = 0) -> pd.DataFrame:
    """The trades of the three live coins when only `keep` signals get through; a skipped breakout frees the bot for the next one."""
    parts = [x.iloc[play(x, keep[t["coin"].to_numpy() == c], cool)] for c, x in t.groupby("coin", sort=False) if c in OWN]
    return pd.concat(parts)


def judge(name: str, t: pd.DataFrame, keep: np.ndarray, cool: int = 0, draws: int = 300) -> dict:
    """`t`: signals of the period. Everything the plan asks for, in one line."""
    keep = np.asarray(keep, bool)
    b = t["base"].to_numpy()
    if cool:                                                                  # on the bots' own trades: was the one before it a recent stop?
        q = t[b].sort_values(["coin", "bar"])
        last = q.groupby("coin")[["end", "why"]].shift(1)
        yes, no, z = gap(q, ~((last["why"] == "stop") & (q["bar"] - last["end"] <= cool)).to_numpy())
    else:
        yes, no, z = gap(t[b], keep[b])
    now, new = own(t, np.ones(len(t), bool)), own(t, keep, cool)
    top = set(now.nlargest(10, "r").index)
    share, rng = new.shape[0] / now.shape[0], np.random.default_rng(2)
    luck = np.array([own(t, rng.random(len(t)) < share)["r"].sum() for _ in range(draws)]) if draws else np.array([np.nan])
    out = {"name": name, "kept": keep[b].mean(), "yes": yes, "no": no, "t": z, "n": len(new), "sum": new["r"].sum(), "fall": worst_fall(new),
           "now_sum": now["r"].sum(), "now_fall": worst_fall(now), "lost10": len(top - set(new.index)), "luck": (luck < new["r"].sum()).mean()}
    print(f"{name:34} 41 coins: keeps {out['kept']:4.0%}, kept {yes:+.2f}R thrown {no:+.2f}R t {z:+.1f} | own: {len(now)} -> {len(new):3} trades, "
          f"{out['now_sum']:+.0f} -> {out['sum']:+5.0f}R, fall {out['now_fall']:.0f} -> {out['fall']:.0f}R, best-10 lost {out['lost10']}, beats {out['luck']:.0%} of random")
    return out


def facts(data: dict, t: pd.DataFrame) -> pd.DataFrame:
    """What was known at the close of every signal's candle."""
    k = {c: known(df) for c, df in data.items()}
    rows = pd.concat([k[c].iloc[x["bar"]].set_axis(x.index) for c, x in t.groupby("coin", sort=False)])
    return rows.loc[t.index]


def rules() -> None:
    data = {c: df[df.index < CUT] for c, df in load().items()}                 # nothing after 2023 is even loaded
    for name, rule in RULES.items():
        t = signals(data, rule)
        x = facts(data, t)
        print(f"\n#### {name}, until 2023")
        for label, col in (("day above EMA50", "day_vs_ema50"), ("day above EMA100", "day_vs_ema100"), ("day above EMA200", "day_vs_ema200"), ("day EMA50 rising", "day_ema50_slope")):
            judge("F1 " + label, t, ~(x[col] <= 0))
        for v in (15, 20, 25, 30):
            judge(f"F2 ADX > {v}", t, x["adx"] > v)
        for v in (61.8, 50, 38.2):
            judge(f"F2 choppiness < {v}", t, x["chop"] < v)
        for v in (0.2, 0.3, 0.5):
            judge(f"F2 ATR not in its lowest {v:.0%}", t, ~(x["atr_rank"] <= v))
        for v in (6, 12, 24, 42):
            judge(f"F3 wait {v} candles after a stop", t, np.ones(len(t), bool), cool=v)
        for v in (1.0, 1.5, 2.0):
            judge(f"F5 volume > {v} x average", t, x["volume"] > v)
        base = t[t["base"] & t["coin"].isin(OWN)]
        for label, kw in [(f"F4 {v} ATR beyond the line", {"margin": v}) for v in (0.25, 0.5, 1.0)] + [("F4 two closes", {"closes": 2})] \
                + [(f"F6 breakeven at {v}R", {"even_at": float(v)}) for v in (1, 2, 3)]:
            q = signals(data, rule, **kw)
            w, z, o = t[t["base"]], q[q["base"]], q[q["base"] & q["coin"].isin(OWN)]
            m = lambda s: s.groupby(s["time"].dt.strftime("%Y%m"))["r"].agg(lambda v: v.clip(-1.5, 15).sum())
            d = m(z).sub(m(w), fill_value=0).to_numpy()
            se = d[np.random.default_rng(1).integers(0, len(d), (2000, len(d)))].sum(1).std()
            print(f"{label:34} 41 coins: {w['r'].mean():+.2f} -> {z['r'].mean():+.2f}R a trade, difference in all t {d.sum() / se:+.1f} | own: {len(base)} -> {len(o):3} trades, "
                  f"{base['r'].sum():+.0f} -> {o['r'].sum():+5.0f}R, fall {worst_fall(base):.0f} -> {worst_fall(o):.0f}R")


def ai(rule_name: str = "Donchian 55/50") -> None:
    from .model import MODELS, auc, inputs, walk
    data = {c: df[df.index < CUT] for c, df in load().items()}
    t = signals(data, RULES[rule_name])
    x, years = inputs(data, t), [2020, 2021, 2022, 2023]
    print(f"\n#### {rule_name}: the helper AI on 2020-2023, {len(t)} signals to learn from")
    for name in MODELS:
        s = walk(t, x, years, name)
        z = t.loc[s.index]
        toss = auc(t, walk(t, x, years, name, shuffle=True))
        mine = s.index[z["coin"].isin(OWN)]
        print(f"{name}: tells winners from losers {auc(t, s):.2f} (own coins {auc(t, s.loc[mine]):.2f}, trained on shuffled results {toss:.2f}, coin toss 0.50)")
        for cut in ("cut20", "cut33", "cut50"):
            judge(f"  leaves out the worst {cut[3:]}%", z, (s["score"] > s[cut]).to_numpy())


LENGTHS = (20, 35, 55, 80, 120)


def later(data: dict, rule, **kw) -> pd.DataFrame:
    """Signals since 2024 only; every bot starts the period with no position."""
    t = signals(data, rule, **kw)
    t = t[t["time"] >= CUT].reset_index(drop=True)
    t["base"] = False
    for _, x in t.groupby("coin", sort=False):
        t.loc[x.index[play(x)], "base"] = True
    return t


def spread() -> None:
    """My own idea: five channel lengths side by side, each with a fifth of the risk, instead of throwing signals away."""
    data = load()
    early = {c: df[df.index < CUT] for c, df in data.items()}
    for period, get in (("until 2023", lambda n: signals(early, donchian, n=n)), ("2024 onwards", lambda n: later(data, donchian, n=n))):
        t = {n: get(n) for n in LENGTHS}
        t = {n: x[x["base"]] for n, x in t.items()}
        for who, mine in (("BTC+ETH+SOL", lambda x: x[x["coin"].isin(OWN)]), ("41 coins", lambda x: x)):
            one, five = mine(t[55]), pd.concat([mine(x).assign(r=lambda q: q["r"] / len(LENGTHS)) for x in t.values()])
            alone = ", ".join(f"{n}: {mine(x)['r'].sum():+.0f}/{worst_fall(mine(x)):.0f}" for n, x in t.items())
            print(f"{period:13} {who:12} now {one['r'].sum():+6.0f}R fall {worst_fall(one):5.0f}R | spread {five['r'].sum():+6.0f}R fall {worst_fall(five):5.0f}R | each alone (sum/fall) {alone}")


def check() -> None:
    """The one filter that met the plan's conditions on the design years, on the years it had not seen."""
    data = load()
    t = later(data, ema_cross)
    print("#### EMA 50/200, 2024 onwards")
    for v in (12, 24, 42):
        judge(f"F3 wait {v} candles after a stop", t, np.ones(len(t), bool), cool=v)


def info() -> None:
    """After the decision, for the reader only: the main suggestions for the Donchian bots on 2024 onwards."""
    from .model import MODELS, auc, inputs, walk
    data = load()
    t = later(data, donchian)
    x = facts(data, t)
    print("#### Donchian 55/50, 2024 onwards (information only)")
    for label, keep in (("F1 day above EMA50", ~(x["day_vs_ema50"] <= 0)), ("F1 day above EMA200", ~(x["day_vs_ema200"] <= 0)), ("F2 ADX > 20", x["adx"] > 20), ("F2 ADX > 25", x["adx"] > 25),
                        ("F2 ATR not in its lowest 30%", ~(x["atr_rank"] <= 0.3)), ("F5 volume > 1.5 x average", x["volume"] > 1.5)):
        judge(label, t, keep)
    judge("F3 wait 24 candles after a stop", t, np.ones(len(t), bool), cool=24)
    now = t[t["base"] & t["coin"].isin(OWN)]
    for label, kw in (("F4 0.5 ATR beyond the line", {"margin": 0.5}), ("F6 breakeven at 1R", {"even_at": 1.0})):
        q = later(data, donchian, **kw)
        q = q[q["base"] & q["coin"].isin(OWN)]
        print(f"{label:34} own: {len(now)} -> {len(q)} trades, {now['r'].sum():+.0f} -> {q['r'].sum():+.0f}R, fall {worst_fall(now):.0f} -> {worst_fall(q):.0f}R")
    every = signals(data, donchian)
    z = inputs(data, every)
    for name in MODELS:
        s = walk(every, z, [2024, 2025, 2026], name)
        print(f"{name}: tells winners from losers {auc(every, s):.2f}")
        judge("  leaves out the worst 33%", every.loc[s.index], (s["score"] > s["cut33"]).to_numpy())


def worth() -> None:
    """How good would the helper have to be? Pretend helpers that rank a winner above a loser with a given chance; each leaves out the worst third."""
    t = signals({c: df for c, df in load().items() if c in OWN}, donchian)
    t = t[t["why"] != "open"].reset_index(drop=True)
    now, won, rng = own(t, np.ones(len(t), bool)), (t["r"] > 0).to_numpy(), np.random.default_rng(5)
    print(f"BTC+ETH+SOL, all years: now {len(now)} trades {now['r'].sum():+.0f}R, fall {worst_fall(now):.0f}R; a helper that is never wrong: {own(t, won)['r'].sum():+.0f}R")
    for skill, shift in ((0.50, 0.0), (0.53, 0.106), (0.60, 0.358), (0.70, 0.742), (0.80, 1.190), (0.90, 1.812)):      # shift = sqrt(2) * normal quantile
        rows = []
        for _ in range(300):
            score = rng.normal(size=len(t)) + shift * won
            new = own(t, score > np.quantile(score, 1 / 3))
            rows.append((new["r"].sum(), worst_fall(new)))
        a = np.array(rows)
        print(f"right {skill:.0%} of the time: {a[:, 0].mean():+.0f}R on average, fall {a[:, 1].mean():.0f}R, better than now in {np.mean(a[:, 0] > now['r'].sum()):.0%} of cases")


if __name__ == "__main__":
    {"size": size, "rules": rules, "ai": ai, "spread": spread, "recent": recent, "check": check, "info": info, "worth": worth}[sys.argv[1]](*sys.argv[2:])
