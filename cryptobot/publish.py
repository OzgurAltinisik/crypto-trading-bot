"""A copy of the website that stays open while this computer is off.

After every candle the bots have worked through, and whenever a trade opens or closes, everything the pages show is sent to the
copy on Vercel (frontend/api/yukle.ts). It needs SITE_URL and SITE_KEY in .env; without them nothing is sent.

    python -m cryptobot publish      # send it now; the website must be running on this computer
"""
from __future__ import annotations

import gzip
import json
import logging
import os
import threading
import time
from datetime import datetime, timezone
from typing import Callable, Optional
from urllib.parse import quote

import requests

from .config import AppConfig
from .storage import Storage

log = logging.getLogger(__name__)

DAYS = 730            # the longest range the chart offers
CHECK = 15            # seconds between two looks at the database
SETTLE = 75           # wait after a change: the other bots finish the same candle and the website's one-minute cache runs out
RETRY = 300


def short(v: Optional[float]) -> Optional[float]:
    """Seven digits are more than a chart can show."""
    return None if v is None else float(f"{v:.7g}")


def columns(points: list[dict], *fields: str) -> dict:
    """[{time, open, ...}, ...] as one list per field, which is a third of the size."""
    return {"time": [p["time"] for p in points], **{f: [short(p[f]) for p in points] for f in fields}}


def snapshot(get: Callable[[str], object]) -> tuple[dict, dict]:
    """(the state of the bots, the charts behind it) as the website shows them now. frontend/src/lib/pack.ts reads it back."""
    saved = datetime.now(timezone.utc).isoformat(timespec="seconds")
    overview = get("/api/overview")
    candles, bots, signals = {}, {}, {}
    for b in overview["bots"]:
        at, market = "/api/bots/" + quote(b["id"]), f"{b['symbol']} {b['timeframe']}"
        chart, bt = get(f"{at}/chart?days={DAYS}"), get(f"{at}/backtest")
        candles[market] = columns(chart["candles"], "open", "high", "low", "close")          # shared by all bots of that market
        lines = {name: {"from": p[0]["time"], "values": [short(x["value"]) for x in p]} for name, p in chart["lines"].items() if p}
        bots[b["id"]] = {"market": market, "lines": lines, "markers": chart["markers"], "position": chart["position"],
                         "backtest": bt | {"equity": columns(bt["equity"], "value"), "buy_hold": columns(bt["buy_hold"], "value")}}
        signals[b["id"]] = get(f"/api/signals?bot_id={quote(b['id'])}&limit=20")
    return ({"saved": saved, "overview": overview, "config": get("/api/config"), "trades": get("/api/trades?limit=100"), "signals": signals},
            {"saved": saved, "candles": candles, "bots": bots, "exams": get("/api/exams")})


class Publisher:
    def __init__(self, config: AppConfig, site_here: str, url: str, key: str):
        self.storage = Storage(config.db_path)
        self.here, self.url, self.key = site_here.rstrip("/"), url.rstrip("/"), key
        self.file = config.db_path.with_name("site.json")        # what was sent last, so that a restart does not send it again
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    @classmethod
    def from_env(cls, config: AppConfig, port: int) -> Optional["Publisher"]:
        url, key = os.getenv("SITE_URL", "").strip(), os.getenv("SITE_KEY", "").strip()
        if not (url and key):
            return None
        if os.getenv("DASHBOARD_KEY"):
            log.warning("SITE_URL is ignored: this website is invite-only (DASHBOARD_KEY), its copy would be public")
            return None
        return cls(config, f"http://127.0.0.1:{port}", url, key)

    # --- sending ---
    def _get(self, path: str):
        r = requests.get(self.here + path, timeout=120)
        r.raise_for_status()
        return r.json()

    def _post(self, name: str, data: dict) -> None:
        body = gzip.compress(json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode())
        r = requests.post(f"{self.url}/api/yukle", params={"dosya": name}, data=body, timeout=60,
                          headers={"x-anahtar": self.key, "content-type": "application/octet-stream"})
        if r.status_code != 200:
            raise RuntimeError(f"{name}: HTTP {r.status_code}")

    def send(self) -> None:
        sent = self.state()
        live, charts = snapshot(self._get)
        self._post("grafik", charts)            # first, so that nobody sees a state whose charts are missing
        self._post("durum", live)
        self.file.write_text(json.dumps({"state": sent, "at": live["saved"]}), encoding="utf-8")
        log.info("Website copy updated: %s", self.url)

    # --- when ---
    def state(self) -> str:
        """Changes when a bot has worked through a candle and when a trade opens or closes."""
        last = self.storage.trades(limit=1)
        return json.dumps([{k: [s["last_candle"], s["position"]] for k, s in self.storage.all_states().items()}, last[0]["id"] if last else 0], sort_keys=True)

    def _sent(self) -> Optional[str]:
        try:
            return json.loads(self.file.read_text(encoding="utf-8"))["state"]
        except (OSError, ValueError, KeyError):
            return None

    def _loop(self) -> None:
        seen, due = None, None
        while not self._stop.wait(CHECK):
            try:
                now = self.state()
                if now != seen:
                    seen, due = now, None if now == self._sent() else time.monotonic() + SETTLE
                if due is not None and time.monotonic() >= due:
                    self.send()
                    due = None
            except Exception as e:
                due = time.monotonic() + RETRY
                log.warning("Website copy not updated, next try in %d minutes: %s", RETRY // 60, e)

    def start(self) -> None:
        self._thread = threading.Thread(target=self._loop, name="site-copy", daemon=True)
        self._thread.start()
        log.info("Website copy: %s", self.url)

    def stop(self) -> None:
        self._stop.set()
