"""Run the experiment described in PROTOKOL.md.

    python -m research.ai_long.run dev               # compare variants on 2021-2024 only
    python -m research.ai_long.run final blend_all   # the locked variant, once, on 2025+
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from cryptobot.backtest import run_backtest
from cryptobot.config import load_config
from cryptobot.data import fetch_history, make_exchange

from .data import DATA, load
from .dataset import build
from .model import VARIANTS, walk_forward
from .portfolio import simulate, stats

DEV = ("2021-01-01", "2024-12-31")
FINAL_START = "2025-01-01"
RESULTS = DATA.parent.parent / "research" / "ai_long" / "results"


def ts(x) -> pd.Timestamp:
    return pd.Timestamp(x, tz="UTC")


def edge(s: pd.DataFrame, n_boot: int = 4000) -> dict:
    """Do the selected candidates beat all candidates? Whole months are resampled,
    because trades opened in the same month mostly share one market move."""
    s = s[s["done"]]
    sel = s[s["selected"]]
    out = {"candidates": len(s), "selected": len(sel), "months_with_signal": sel["date"].dt.strftime("%Y-%m").nunique(),
           "auc": roc_auc_score(s["R"] > 0, s["p"]), "mean_R_all": s["R"].mean(), "mean_R_selected": sel["R"].mean(),
           "win_all": (s["R"] > 0).mean(), "win_selected": (sel["R"] > 0).mean()}
    g = s.assign(m=s["date"].dt.strftime("%Y-%m"), sr=s["R"].where(s["selected"], 0.0)).groupby("m").agg(
        r=("R", "sum"), n=("R", "size"), sr=("sr", "sum"), sn=("selected", "sum")).to_numpy(float)
    rng = np.random.default_rng(0)
    b = g[rng.integers(0, len(g), (n_boot, len(g)))].sum(axis=1)
    b = b[b[:, 3] > 0]
    d = b[:, 2] / b[:, 3] - b[:, 0] / b[:, 1]
    out["p_better"], out["diff_lo"], out["diff_hi"] = (d > 0).mean(), *np.quantile(d, [0.05, 0.95])
    return out


def donchian(start, end) -> pd.Series:
    """The project's own three bots, equal money in each, from a separate candle cache."""
    ex, eqs = make_exchange("binance"), []
    for bot in load_config().bots:
        if bot.strategy_name == "donchian" and bot.enabled:
            warm = ts(start) - pd.Timedelta(hours=4 * bot.strategy.warmup_bars)
            c = fetch_history(ex, bot.symbol, bot.timeframe, warm, cache_dir=DATA / "candles_4h")
            r = run_backtest(bot, start, ts(end) + pd.Timedelta(hours=20), candles=c)
            eqs.append(r.equity.resample("1D").last() / r.initial_balance)
    return pd.concat(eqs, axis=1).ffill().mean(axis=1)


def portfolios(data: dict, scored: pd.DataFrame, start, end) -> dict:
    daily, fund = data["daily"], data["funding"]
    sel = scored[scored["selected"]]
    eq, tr = simulate(sel, daily, start, end, "p")
    eq2, _ = simulate(sel, daily, start, end, "p", leverage=2.0, funding=fund)
    base, _ = simulate(scored, daily, start, end, "log_volume")
    window = {c: daily[c]["close"][ts(start):ts(end)] for c in ("BTC", "ETH", "SOL")}
    hold = {c: s / daily[c]["open"][ts(start):].iloc[0] for c, s in window.items()}
    res = {"ai": eq, "ai_2x": eq2, "all_candidates": base, "donchian_bots": donchian(start, end),
           "hold_btc": hold["BTC"], "hold_btc_eth_sol": pd.concat(hold.values(), axis=1).mean(axis=1)}
    return {"stats": {k: stats(v) for k, v in res.items()}, "curves": pd.DataFrame(res), "trades": tr}


def show(p: dict) -> None:
    t = pd.DataFrame(p["stats"]).T
    for c in ("return", "cagr", "max_dd"):
        t[c] = (t[c] * 100).round(1)
    print(t.round(2).to_string())


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("phase", choices=["dev", "final"])
    a.add_argument("variant", nargs="?", choices=list(VARIANTS))
    args = a.parse_args()
    RESULTS.mkdir(exist_ok=True)
    data = load()
    if args.phase == "dev":
        # cut the raw prices, so nothing from the final period can reach this phase
        stop = ts(FINAL_START)
        data = {k: ({c: d[d.index < stop] for c, d in v.items()} if isinstance(v, dict) else v[v.index < stop])
                for k, v in data.items()}
        ev = build(data)
        rows = {}
        for v in VARIANTS:
            s = walk_forward(ev, v, FINAL_START)
            rows[v] = edge(s[s["date"] >= ts(DEV[0])])
        t = pd.DataFrame(rows).T
        print(t.round(3).to_string())
        t.to_csv(RESULTS / "dev.csv")
        ok = t[t["selected"] >= 40]
        best = ok["mean_R_selected"].idxmax()
        print("\nchosen by the protocol:", best)
        s = walk_forward(ev, best, FINAL_START)
        print(s[s["date"] >= ts(DEV[0])].groupby([s["date"].dt.year, "selected"])["R"].agg(["size", "mean"]).round(3).to_string())
        show(portfolios(data, s, *DEV))
        return

    lock = RESULTS / "final.json"
    if lock.exists():
        raise SystemExit(f"The final period was already used once: {lock}. A new model needs data that did not exist then.")
    if not args.variant:
        raise SystemExit("name the locked variant")
    ev = build(data)
    end = min(data["daily"]["BTC"].index[-1], data["daily"]["ETH"].index[-1])
    s = walk_forward(ev, args.variant, end + pd.Timedelta(days=1))
    f = s[s["date"] >= ts(FINAL_START)]
    e, p = edge(f), portfolios(data, s, FINAL_START, end.strftime("%Y-%m-%d"))
    st = p["stats"]
    checks = {"1_enough_trades": e["selected"] >= 30,
              "2_edge": bool(e["mean_R_selected"] > 0 and e["mean_R_selected"] > e["mean_R_all"] and e["p_better"] >= 0.9),
              "3_positive_return": bool(st["ai"]["return"] > 0),
              "4_beats_baselines": bool(st["ai"]["calmar"] > max(st["all_candidates"]["calmar"], st["donchian_bots"]["calmar"]))}
    out = {"variant": args.variant, "period": [FINAL_START, str(end.date())], "run_at": datetime.now(timezone.utc).isoformat(),
           "edge": {k: float(v) for k, v in e.items()}, "stats": {k: {a: float(b) for a, b in v.items()} for k, v in st.items()},
           "checks": checks, "passed": all(checks.values())}
    lock.write_text(json.dumps(out, indent=2), encoding="utf-8")
    f.to_csv(DATA / "final_scored.csv", index=False)
    p["curves"].to_csv(DATA / "final_curves.csv")
    p["trades"].to_csv(DATA / "final_trades.csv", index=False)
    print(json.dumps(out["edge"], indent=1))
    show(p)
    print(checks, "\nPASSED" if out["passed"] else "\nNOT PASSED")


if __name__ == "__main__":
    main()
