"""Do trades opened around US inflation (CPI) and interest-rate (FOMC) announcements do worse? Plan: PROTOKOL.md, "Haber günleri".

    python -m research.noise.news calendar   # is the calendar right? volume must jump in the minute of the announcement
    python -m research.noise.news windows    # results inside and outside every window, until 2023
    python -m research.noise.news big        # what closing the windows does to the 25 biggest trades, all years
    python -m research.noise.news later      # for information: the windows on 2024 onwards
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from .data import load
from .run import CUT, RULES, gap, own, signals, worst_fall
from .signals import OWN, donchian

# Day of the month of every CPI release, January to December. White House OMB, "Schedule of Release Dates for Principal Federal
# Economic Indicators", 2018-2025; 2026 from the BLS calendar.
CPI = {2018: "12 14 13 11 10 12 12 10 13 11 14 12", 2019: "11 13 12 10 10 12 11 13 12 10 13 11", 2020: "14 13 11 10 12 10 14 12 11 13 12 10",
       2021: "13 10 10 13 12 10 13 11 14 13 10 10", 2022: "12 10 10 12 11 10 13 10 13 13 10 13", 2023: "12 14 14 12 10 13 12 10 13 12 14 12",
       2024: "11 13 12 10 15 12 11 14 11 10 13 11", 2025: "15 12 12 10 13 11 15 12 11 24 0 18",        # shutdown: October moved, November cancelled, December moved
       2026: "13 13 11 10 12 10 14 12 11 14 10 10"}                                                    # shutdown: February moved from the 11th
# Scheduled meetings only (federalreserve.gov); the emergency decisions of March 2020 could not be known in advance.
FOMC = {2018: "0131 0321 0502 0613 0801 0926 1108 1219", 2019: "0130 0320 0501 0619 0731 0918 1030 1211", 2020: "0129 0429 0610 0729 0916 1105 1216",
        2021: "0127 0317 0428 0616 0728 0922 1103 1215", 2022: "0126 0316 0504 0615 0727 0921 1102 1214", 2023: "0201 0322 0503 0614 0726 0920 1101 1213",
        2024: "0131 0320 0501 0612 0731 0918 1107 1218", 2025: "0129 0319 0507 0618 0730 0917 1029 1210", 2026: "0128 0318 0429 0617 0729 0916 1028 1209"}
NY = "America/New_York"
HOUR = pd.Timedelta(hours=1)
BIG = 25


def calendar(kind: str) -> pd.DatetimeIndex:
    """Announcement times in New York time (summer time included)."""
    if kind == "CPI":
        t = [f"{y}-{m:02}-{int(d):02} 08:30" for y, row in CPI.items() for m, d in enumerate(row.split(), 1) if d != "0"]
    elif kind == "FOMC":
        t = [f"{y}-{x[:2]}-{x[2:]} 14:00" for y, row in FOMC.items() for x in row.split()]
    else:
        return calendar("CPI").append(calendar("FOMC")).sort_values()
    return pd.DatetimeIndex(t).tz_localize(NY)


def windows(entry: pd.Series, events: pd.DatetimeIndex) -> dict[str, np.ndarray]:
    """Which entries (time of the 4h close) fall into which window of any event."""
    e, t = pd.DatetimeIndex(entry).tz_convert("UTC").as_unit("s").asi8, np.sort(events.tz_convert("UTC").as_unit("s").asi8)
    i = np.searchsorted(t, e)
    to_next = np.where(i < len(t), t[np.minimum(i, len(t) - 1)] - e, 1 << 40) / 3600
    since = np.where(i > 0, e - t[np.maximum(i - 1, 0)], 1 << 40) / 3600
    days = set(events.date)
    return {"on the day": np.array([d in days for d in pd.DatetimeIndex(entry).tz_convert(NY).date]), "24h before": to_next <= 24,
            "first 4h close after": since <= 4, "4-24h after": (since > 4) & (since <= 24)}


def fake(events: pd.DatetimeIndex, real_days: set, rng) -> pd.DatetimeIndex:
    """The same weekdays and hours in other weeks, never on a real announcement day."""
    days = events.tz_localize(None)
    out = days + pd.to_timedelta(7 * rng.choice([-5, -4, -3, -2, -1, 1, 2, 3, 4, 5], len(days)), unit="D")
    for _ in range(20):
        bad = np.array([d in real_days for d in out.date])
        if not bad.any():
            break
        out = out.where(~bad, days + pd.to_timedelta(7 * rng.choice([-5, -4, -3, -2, -1, 1, 2, 3, 4, 5], len(days)), unit="D"))
    return out.tz_localize(NY)


def show_calendar() -> None:
    from research.vh_lines.data import load as minutes
    t0, m1 = minutes("BTC")
    v = m1[:, 4]
    for kind, hour in (("CPI", "08:30"), ("FOMC", "14:00")):
        days = pd.date_range("2020-01-02", "2026-12-20", freq="B", tz=NY)
        at = pd.DatetimeIndex([f"{d:%Y-%m-%d} {hour}" for d in days]).tz_localize(NY).tz_convert("UTC").tz_localize(None)
        i = ((at - t0) / pd.Timedelta(minutes=1)).astype(int).to_numpy()
        jump = np.array([v[k:k + 2].mean() / v[k - 30:k].mean() for k in i])
        real = np.isin(days.date, calendar(kind).date)
        rank = pd.Series(jump).rank(pct=True).to_numpy()[real]
        low = [str(d) for d, r in zip(days.date[real], rank) if r < 0.5]
        print(f"{kind}: {real.sum()} announcements since 2020 | volume in that minute against the half hour before: {np.median(jump[real]):.1f}x, other days {np.median(jump[~real]):.1f}x "
              f"| in the top 10% of days: {np.mean(rank > 0.9):.0%} | quieter than the median day: {low}")


def measure(t: pd.DataFrame, title: str, draws: int = 1000) -> None:
    """`t`: signals of a period with `base` = taken by the bot. Every window of every calendar, against the trades outside it."""
    b = t[t["base"]]
    entry, r = b["time"] + 4 * HOUR, b["r"].clip(-1.5, 15).to_numpy()
    mine = b["coin"].isin(OWN).to_numpy() if "coin" in b else np.ones(len(b), bool)
    real, rng = set(calendar("both").date), np.random.default_rng(3)
    print(f"\n#### {title}: {len(b)} trades, own coins {mine.sum()}")
    for kind in ("CPI", "FOMC", "both"):
        ev = calendar(kind)
        ev = ev[(ev >= entry.min() - 3 * 24 * HOUR) & (ev <= entry.max() + 3 * 24 * HOUR)]
        w = windows(entry, ev)
        luck = {k: [] for k in w}
        for _ in range(draws):
            for k, v in windows(entry, fake(ev, real, rng)).items():
                if v.any():
                    luck[k].append(r[v].mean())
        for k, v in w.items():
            yes, no, z = gap(b, v)
            own_in = b["r"].to_numpy()[v & mine]
            print(f"{kind:4} {k:21} all: {v.sum():4} trades {yes:+.2f}R, outside {no:+.2f}R, t {z:+.1f}, worse than {np.mean(np.array(luck[k]) > yes):4.0%} of fake calendars | "
                  f"own coins: {len(own_in):3} trades, {own_in.mean() if len(own_in) else 0:+.2f}R each, {own_in.sum():+.0f}R")


def model_trades(first: str = "2020-01-01") -> pd.DataFrame:
    """The trades the self-learning BTC model really took (2021 onwards), in the same shape."""
    from research.btc_ai.core import btc, situations
    from research.btc_ai.learner import learn
    m = btc()
    t = learn(situations(m), int((pd.Timestamp("2021-01-01") - m.t0) / pd.Timedelta(minutes=1)))[0]
    at = (m.t0 + pd.to_timedelta(t["start"], unit="min")).dt.tz_localize("UTC")
    return t.assign(time=at - 4 * HOUR, out=(m.t0 + pd.to_timedelta(t["end"], unit="min")).dt.tz_localize("UTC"), base=True, coin="BTC")


def show_windows() -> None:
    data = {c: df[df.index < CUT] for c, df in load().items()}
    for name, rule in RULES.items():
        measure(signals(data, rule), name + ", until 2023")
    m = model_trades()
    measure(m[m["time"] < CUT], "self-learning BTC model, 2021-2023")


def show_big(draws: int = 300) -> None:
    """Close each window for the live Donchian bots over all years: which of the 25 biggest trades disappear, and what is left in the end?"""
    t = signals({c: df for c, df in load().items() if c in OWN}, donchian)
    now, entry = own(t, np.ones(len(t), bool)), t["time"] + 4 * HOUR
    big, real, rng = now.nlargest(BIG, "r"), set(calendar("both").date), np.random.default_rng(4)
    print(f"BTC+ETH+SOL, all years: {len(now)} trades {now['r'].sum():+.0f}R, fall {worst_fall(now):.0f}R, the {BIG} biggest {big['r'].sum():+.0f}R")
    for kind in ("CPI", "FOMC", "both"):
        ev = calendar(kind)
        for k, v in windows(entry, ev).items():
            new = own(t, ~v)
            cut = big[~big.index.isin(new.index)].sort_values("r", ascending=False)
            luck = []
            for _ in range(draws if k in ("24h before", "first 4h close after") else 0):
                luck.append(own(t, ~windows(entry, fake(ev, real, rng))[k])["r"].sum())
            print(f"{kind:4} {k:21} {len(now)} -> {len(new):3} trades, {now['r'].sum():+.0f} -> {new['r'].sum():+.0f}R, fall {worst_fall(now):.0f} -> {worst_fall(new):.0f}R | big ones gone: {len(cut)} of {BIG} "
                  + "; ".join(f"{x.coin} {x.time + 4 * HOUR:%d.%m.%Y %H:%M} {x.r:+.0f}R" for x in cut.itertuples())
                  + (f" | fake calendars leave {np.mean(luck):+.0f}R on average, {np.mean(np.array(luck) < new['r'].sum()):.0%} of them less than this" if luck else ""))


def show_later() -> None:
    from .run import later
    data = load()
    for name, rule in RULES.items():
        measure(later(data, rule), name + ", 2024 onwards", 500)
    m = model_trades()
    measure(m[m["time"] >= CUT], "self-learning BTC model, 2024 onwards", 500)


if __name__ == "__main__":
    {"calendar": show_calendar, "windows": show_windows, "big": show_big, "later": show_later}[sys.argv[1]]()
