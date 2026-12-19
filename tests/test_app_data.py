"""Tests for the interface data layer (F1). They do not need Streamlit."""

import json
from pathlib import Path

import pytest

from src.app import data

ROOT = Path(__file__).resolve().parent.parent


def test_mock_accounts_load_without_hidden_field():
    accounts = data.load_accounts()
    assert len(accounts) == 60
    assert all("planted_behavior" not in a for a in accounts)


def test_loader_refuses_hidden_field(tmp_path):
    payload = json.loads((data.MOCK_DIR / "accounts.json").read_text())
    payload["accounts"][0]["planted_behavior"] = "bluffer"
    (tmp_path / "accounts.json").write_text(json.dumps(payload))
    with pytest.raises(ValueError):
        data.load_accounts(tmp_path)


def test_account_rows_and_filters():
    accounts, events = data.load_accounts(), data.load_events()
    decisions, mock = data.load_decisions()
    assert mock is True
    rows = data.account_rows(accounts, events, decisions)
    assert len(rows) == 60 and rows[0]["Account"] == "A001"
    assert {r["Status"] for r in rows} <= {"Active", "Lost"}
    smb = data.filter_rows(rows, ["SMB"])
    assert smb and all(r["Segment"] == "SMB" for r in smb)
    assert [r["Account"] for r in data.filter_rows(rows, search="a017")] == ["A017"]
    assert data.filter_rows(rows, segments=[]) == rows


def test_account_history_is_in_order_and_has_retain_text():
    events = data.load_events()
    history = data.account_history("A001", events)
    assert history and all(e["account_id"] == "A001" for e in history)
    assert [e["wave"] for e in history] == sorted(e["wave"] for e in history)
    assert all("retain_text" in e for e in history)


def test_portfolio_summary():
    s = data.portfolio_summary(data.load_accounts())
    assert s["accounts"] == 60 and sum(s["by_segment"].values()) == 60 and s["total_spend"] > 0


def test_streamlit_app_renders_if_streamlit_is_installed():
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(ROOT / "src" / "app" / "streamlit_app.py")).run(timeout=30)
    assert not at.exception
    assert at.title[0].value == "Enigroma"
    for page in ("Memory", "Proposals", "Approvals", "Wave chart"):
        at.sidebar.radio[0].set_value(page).run(timeout=60)
        assert not at.exception, page
