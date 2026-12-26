"""The website's copy: what is packed for it, and when it is sent."""
import gzip
import json

import pytest
from fastapi.testclient import TestClient

from cryptobot import alerts, publish
from cryptobot.api import create_app
from cryptobot.position import Position
from cryptobot.publish import Publisher, snapshot
from tests.test_api import setup  # noqa: F401  (fixture)


@pytest.fixture
def copy(setup):  # noqa: F811
    cfg, storage, ex = setup
    site = TestClient(create_app(cfg, ex, dashboard_key=""))

    def start() -> Publisher:
        p = Publisher(cfg, "http://here", "https://copy.test/", "k" * 40)
        p._get = lambda path: site.get(path).json()
        return p
    return start, storage, site


@pytest.fixture
def run(monkeypatch):
    """Runs the loop of a publisher for that many looks at the database, on a clock of its own."""
    now = [0.0]
    monkeypatch.setattr(publish.time, "monotonic", lambda: now[0])

    def go(p: Publisher, looks: int) -> None:
        left = iter([False] * looks + [True])
        monkeypatch.setattr(p._stop, "wait", lambda s: (now.__setitem__(0, now[0] + s), next(left))[1])
        p._loop()
    return go


def test_snapshot_holds_what_the_pages_ask_for(copy):
    start, storage, site = copy
    p = start()
    storage.save_signal("x_donchian", "X/USDT", "2025-01-01T00:00:00+00:00", "SELL", 1.0, False)
    live, charts = snapshot(p._get)
    chart = site.get("/api/bots/x_donchian/chart?days=730").json()
    bot, k = charts["bots"]["x_donchian"], charts["candles"]["X/USDT 4h"]
    assert k["time"] == [c["time"] for c in chart["candles"]]
    assert k["close"] == pytest.approx([c["close"] for c in chart["candles"]], rel=1e-6)
    line = chart["lines"]["Kanal üst"]
    assert bot["lines"]["Kanal üst"]["from"] == line[0]["time"]
    assert bot["lines"]["Kanal üst"]["values"] == pytest.approx([x["value"] for x in line], rel=1e-6)
    assert bot["markers"] == chart["markers"]
    assert len(bot["backtest"]["equity"]["value"]) == len(bot["backtest"]["equity"]["time"]) > 100
    assert live["saved"] == charts["saved"]
    assert live["signals"]["x_donchian"][0]["side"] == "SELL"
    assert [b["id"] for b in live["overview"]["bots"]] == ["x_donchian"]
    assert len(json.dumps(charts)) < 0.5 * len(json.dumps(chart)) + len(json.dumps(charts["exams"])) + 60_000


def test_it_is_sent_once_per_change_charts_first(copy, run, monkeypatch):
    start, storage, _ = copy
    sent = []

    class Answer:
        status_code = 200

    def post(url, params, data, timeout, headers):
        assert url == "https://copy.test/api/yukle" and headers["x-anahtar"] == "k" * 40 and json.loads(gzip.decompress(data))["saved"]
        sent.append(params["dosya"])
        return Answer()

    monkeypatch.setattr(publish.requests, "post", post)
    p = start()
    run(p, publish.SETTLE // publish.CHECK)
    assert sent == []                                         # still waiting for the other bots
    run(p, 40)
    assert sent == ["grafik", "durum"]
    run(start(), 40)
    assert sent == ["grafik", "durum"]                        # a restart sends nothing again
    storage.save_state("x_donchian", 10_000, Position(entry_time="2025-01-01T00:00:00+00:00", entry_price=1, stop=0.9, initial_stop=0.9), None)
    run(p, 40)
    assert sent == ["grafik", "durum"] * 2


def test_a_failure_is_tried_again_later(copy, run, monkeypatch):
    p, tries = copy[0](), []

    def send():
        tries.append(1)
        raise RuntimeError("HTTP 503")

    monkeypatch.setattr(p, "send", send)
    run(p, (publish.SETTLE + publish.RETRY) // publish.CHECK + 2)
    assert len(tries) == 2


def test_only_a_public_site_is_copied(setup, monkeypatch):  # noqa: F811
    cfg, _, _ = setup
    for name in ("SITE_URL", "SITE_KEY", "DASHBOARD_KEY", "PUBLIC_URL"):
        monkeypatch.delenv(name, raising=False)
    assert Publisher.from_env(cfg, 8000) is None and alerts.site_url() is None
    monkeypatch.setenv("PUBLIC_URL", "https://changes.test/")
    monkeypatch.setenv("SITE_URL", "https://copy.test/")
    assert Publisher.from_env(cfg, 8000) is None              # no key, nothing is sent
    monkeypatch.setenv("SITE_KEY", "k" * 40)
    assert Publisher.from_env(cfg, 8001).here == "http://127.0.0.1:8001"
    assert alerts.site_url() == "https://copy.test"
    monkeypatch.setenv("DASHBOARD_KEY", "secret")
    assert Publisher.from_env(cfg, 8000) is None and alerts.site_url() == "https://changes.test"
