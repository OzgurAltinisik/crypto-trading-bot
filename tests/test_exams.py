"""Strategy exams: the split at the publication day, no look-ahead, and the page's API."""
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from cryptobot.api import create_app
from cryptobot.exams import EXAMS, Exam, account, chandelier, grade, trailing_10
from tests.test_api import FakeExchange, setup  # noqa: F401  (fixture)
from tests.test_noise import candles


def test_money_is_split_at_the_publication_day():
    df = candles(4000).set_axis(pd.date_range("2024-01-01", periods=4000, freq="4h", tz="UTC"))
    always = Exam("x", "x", "x", "x", "x", "2025-01-01", "x", lambda d: np.ones(len(d), bool))
    g = grade(always, df)
    price = df["close"]
    at = price[:"2025-01-02 00:00"].iloc[-1]
    assert g["since"] == pytest.approx(1000 * price.iloc[-1] / at) == pytest.approx(g["hold_since"])
    assert g["until"] == pytest.approx(1000 * at / price.iloc[0], rel=1e-6)
    assert g["verdict"] == ("held" if g["since"] > 1000 else "failed")
    assert grade(Exam("y", "y", "y", "y", "y", str(df.index[-1].date()), "y", always.rule), df)["verdict"] == "running"


@pytest.mark.parametrize("rule", [chandelier, trailing_10])
def test_rules_only_know_the_past(rule):
    df = candles(1500)
    full, part = rule(df), rule(df.iloc[:900])
    assert np.array_equal(full[:900], part) and 0.05 < full.mean() < 0.95


def test_api(setup):  # noqa: F811
    cfg, _, ex = setup
    c = TestClient(create_app(cfg, ex, dashboard_key=""))
    d = c.get("/api/exams").json()
    assert [e["id"] for e in d] == [e.id for e in EXAMS]
    assert d[0]["until"] > 0 and len(d[0]["series"]) > 5 and d[-1]["verdict"] == "unclear"
    assert c.get("/sinav").status_code in (200, 503) and c.get("/alistirma").status_code in (200, 503)


def test_every_exam_has_an_english_text_on_the_website():
    from pathlib import Path
    text = (Path(__file__).parents[1] / "frontend" / "src" / "lib" / "text.tsx").read_text(encoding="utf-8")
    english = text[text.index("const en: typeof tr"):]
    english = english[english.index("texts: {"):english.index("privacy: {")]
    for e in EXAMS:
        assert f'"{e.id}": {{' in english or f"{e.id}: {{" in english, e.id
