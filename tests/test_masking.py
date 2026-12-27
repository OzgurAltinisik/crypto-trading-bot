"""The Telegram token must not end up in logs, in the database or in the backups made of it."""
import logging
import re
import sys
from pathlib import Path

import pytest
import requests

from cryptobot import __main__ as main
from cryptobot import alerts
from cryptobot.masking import mask
from cryptobot.notifier import TelegramNotifier
from cryptobot.storage import Storage

TOKEN = "1234567890:" + "AAbb-CC_dd" * 3 + "EEff1"          # made up, in the shape of a real one


@pytest.fixture
def offline(monkeypatch):
    """What requests says when the internet is gone: the address is in it, and in the address the token."""
    def refuse(url, **_):
        raise requests.ConnectionError(f"HTTPSConnectionPool(host='api.telegram.org', port=443): Max retries exceeded with url: {url.split('.org')[1]}")
    monkeypatch.setattr(requests, "post", refuse)


@pytest.fixture
def log_file(tmp_path):
    root = logging.getLogger()
    before, level = root.handlers[:], root.level
    root.handlers = []
    main.setup_logging(tmp_path)
    yield tmp_path / "engine.log"
    logging.raiseExceptions = True
    for h in root.handlers:
        h.close()
    root.handlers = before
    root.setLevel(level)


def test_logs_and_tracebacks_do_not_show_the_token(offline, log_file, capsys):
    assert not TelegramNotifier(TOKEN, "1").send("hello")
    try:
        requests.post(f"https://api.telegram.org/bot{TOKEN}/getUpdates")
    except requests.RequestException:
        logging.getLogger("x").exception("polling")
    logging.getLogger("x").warning("with an argument: %s", f"/bot{TOKEN}/x")
    text = log_file.read_text(encoding="utf-8")
    assert text.count("***") >= 3 and "Traceback" in text and "api.telegram.org" in text
    assert TOKEN not in text and TOKEN.split(":")[1] not in text
    assert TOKEN.split(":")[1] not in capsys.readouterr().out


def test_a_full_disk_does_not_bring_it_out_either(log_file, monkeypatch, capsys):
    def full(_):
        raise OSError(28, "No space left on device")
    for h in logging.getLogger().handlers:
        monkeypatch.setattr(h.stream, "write", full, raising=False) if h.stream is not sys.stdout else None
    logging.getLogger("x").warning("with an argument: %s", f"/bot{TOKEN}/x")
    monkeypatch.undo()
    out = capsys.readouterr()
    assert TOKEN.split(":")[1] not in out.err + out.out


def test_the_reason_kept_in_the_database_does_not_show_it_either(offline, tmp_path):
    storage = Storage(tmp_path / "bot.db")
    storage.enqueue("telegram", "777", "x")
    alerts.OutboxSender(storage, None, TOKEN).run_once()
    with storage._conn() as c:
        reason = c.execute("SELECT last_error FROM outbox").fetchone()[0]
    assert "/bot***/sendMessage" in reason


def test_ordinary_text_stays_as_it_is():
    for text in ("2026-12-27 15:31:20 INFO bot: BTC/USDT 110000:1.5", "https://x.app/?a=1234567890:short", "id 1234567890"):
        assert mask(text) == text
    assert mask(f"/bot{TOKEN.replace(':', '%3A')}/x") == "/bot***/x"


def test_the_image_installs_what_requirements_ask_for():
    root = Path(__file__).parent.parent
    name = lambda line: re.split(r"[\[=><~ ;]", line)[0].lower()
    wanted = {name(x) for x in (root / "requirements.txt").read_text(encoding="utf-8").splitlines() if x and x[0] != "#"}
    lock = (root / "requirements.lock").read_text(encoding="utf-8")
    pinned = dict(re.findall(r"^([a-z0-9._-]+)(?:\[[^\]]*\])?==([^\s;\\]+)", lock, re.M))
    assert wanted <= set(pinned) and lock.count("--hash=sha256:") >= len(pinned)
    for exact in re.findall(r"^([a-z0-9]+)==(\S+)", (root / "requirements.txt").read_text(encoding="utf-8"), re.M):
        assert pinned[exact[0]] == exact[1]
