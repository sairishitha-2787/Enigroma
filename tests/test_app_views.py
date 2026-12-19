"""Tests for the memory panel, proposal view and wave chart logic (F2 to F4).

They do not need Streamlit. The last tests run every page of streamlit_app.py against a
small fake streamlit module (tests/fake_streamlit.py).
"""

import json
import runpy
import sys
from pathlib import Path

import pytest

from src.app import data, views
from src.approval.checks import check_stage4
from src.approval.queue import ApprovalError
from src.contracts import RunMetrics

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "src" / "app" / "streamlit_app.py"


@pytest.fixture(scope="module")
def baseline():
    return views.baseline_run_metrics()


def _memory_run(baseline: RunMetrics, wave3_rate: float = 0.5) -> dict:
    """A made-up memory agent run for shape tests only (not a result)."""
    run = baseline.to_dict()
    run["policy"] = "baseline+memory_agent"
    run["waves"][-1] = dict(run["waves"][-1], policy="memory_agent", realization_rate=wave3_rate)
    return run


# -- F4 -------------------------------------------------------------------------


def test_baseline_comes_from_the_simulator(baseline):
    assert [w.wave for w in baseline.waves] == [1, 2, 3]
    assert {w.policy for w in baseline.waves} == {"baseline"}
    assert all(0 < w.realization_rate <= 1 for w in baseline.waves)
    assert views.baseline_run_metrics().to_dict() == baseline.to_dict()  # same seed, same numbers


def test_chart_shows_baseline_only_until_results_exist(tmp_path, baseline):
    memory, note = views.load_memory_agent_results(tmp_path / "missing.json")
    assert memory is None and views.PENDING_LABEL in note
    chart = views.wave_chart_data(baseline, memory)
    assert list(chart) == ["Wave", "Baseline"]
    assert chart["Wave"] == [1, 2, 3]
    assert chart["Baseline"] == [round(w.realization_rate * 100, 1) for w in baseline.waves]


def test_mock_placeholder_is_never_plotted(tmp_path, baseline):
    memory, note = views.load_memory_agent_results(data.MOCK_DIR / "metrics.json")
    assert memory is None and "mock" in note
    marked = {"memory_agent": dict(_memory_run(baseline), mock=True)}
    (tmp_path / "eval.json").write_text(json.dumps(marked))
    memory, note = views.load_memory_agent_results(tmp_path / "eval.json")
    assert memory is None and "mock" in note


def test_results_file_is_read_when_present(tmp_path, baseline):
    path = tmp_path / "eval.json"
    path.write_text(json.dumps({"baseline": baseline.to_dict(), "memory_agent": _memory_run(baseline, 0.5)}))
    memory, note = views.load_memory_agent_results(path)
    assert memory is not None and views.PENDING_LABEL not in note
    chart = views.wave_chart_data(baseline, memory)
    assert chart["Memory agent"][-1] == 50.0
    rows = views.wave_table_rows(baseline, memory)
    assert len(rows) == 6 and {r["Run"] for r in rows} == {"Baseline", "Memory agent run"}


def test_results_file_without_a_memory_agent_wave_is_refused(tmp_path, baseline):
    path = tmp_path / "eval.json"
    path.write_text(json.dumps({"memory_agent": baseline.to_dict()}))
    memory, note = views.load_memory_agent_results(path)
    assert memory is None and views.PENDING_LABEL in note
    path.write_text("not json")
    assert views.load_memory_agent_results(path)[0] is None


def test_default_results_file_is_under_data():
    assert views.RESULTS_FILE.is_relative_to(ROOT / "data")


# -- F2 -------------------------------------------------------------------------


def test_memory_panel_recalls_only_that_account():
    status = views.ensure_memory()
    assert "local" in status["backend"]
    panel = views.memory_panel("A017")
    assert not panel["error"]
    assert panel["memories"] and all("account A017" in m for m in panel["memories"])
    assert not any(m.startswith("Wave 3") for m in panel["memories"])
    assert "A017" in panel["profile"]
    # a second call does not retain the waves again
    assert views.ensure_memory()["events_retained_this_process"] == status["events_retained_this_process"]


def test_memory_panel_never_shows_the_hidden_behavior():
    views.ensure_memory()
    for account_id in ("A001", "A017", "A060"):
        panel = views.memory_panel(account_id)
        text = " ".join(panel["memories"]) + panel["profile"]
        for hidden in ("planted", "quiet_accepter", "bluffer", "flight_risk", "value_responder"):
            assert hidden not in text


def test_memory_panel_reports_errors_instead_of_raising(monkeypatch):
    import src.memory as memory

    def broken(*a, **k):
        raise RuntimeError("bank unreachable")

    monkeypatch.setattr(memory, "recall_account", broken)
    panel = views.memory_panel("A017")
    assert panel["memories"] == [] and "bank unreachable" in panel["error"]


# -- F3 -------------------------------------------------------------------------


@pytest.fixture()
def service():
    decisions, mock = data.load_decisions()
    return views.build_approval_service(decisions, mock=mock), decisions


def test_proposal_view_fields(service):
    svc, decisions = service
    for d in decisions:
        v = views.proposal_view(d, views.proposal_status(svc, d["account_id"]), mock=True)
        assert v["label"].startswith("MOCK ")
        assert v["needs_approval"] == d["needs_approval"]
        assert v["draft_message"] == d["draft_message"] and v["rationale"] == d["rationale"]
        assert v["status"] == ("pending_approval" if d["needs_approval"] else "executed")


def test_every_proposal_is_logged_and_marked_mock(service):
    svc, decisions = service
    proposed = [r for r in views.audit_rows(svc) if r["Action"] == "proposed"]
    assert len(proposed) == len(decisions)
    assert all("MOCK" in r["Note"] for r in proposed)


def test_approve_button_executes_with_an_approval_record(service):
    svc, decisions = service
    pending = [d["account_id"] for d in decisions if d["needs_approval"]]
    assert pending
    account_id = pending[0]
    with pytest.raises(ApprovalError):
        views.approve_proposal(svc, account_id, approver="  ")
    assert views.approve_proposal(svc, account_id, approver="Manager", comment="ok") == "executed"
    actions = [r["Action"] for r in views.audit_rows(svc, account_id)]
    assert actions == ["proposed", "approval_requested", "approved", "executed"]
    assert views.pending_approval_id(svc, account_id) is None
    with pytest.raises(ApprovalError):
        views.approve_proposal(svc, account_id, approver="Manager")
    refs = [f"W3-{d['account_id']}" for d in decisions]
    assert check_stage4(svc.queue.to_list(), svc.audit.to_list(), expected_refs=refs) == []


def test_reject_executes_nothing(service):
    svc, decisions = service
    account_id = [d["account_id"] for d in decisions if d["needs_approval"]][-1]
    assert views.reject_proposal(svc, account_id, approver="Manager") == "rejected"
    actions = [r["Action"] for r in views.audit_rows(svc, account_id)]
    assert "executed" not in actions and actions[-1] == "rejected"
    rows = {r["Account"]: r for r in views.queue_rows(svc)}
    assert rows[account_id]["Status"] == "rejected"
    refs = [f"W3-{d['account_id']}" for d in decisions]
    assert check_stage4(svc.queue.to_list(), svc.audit.to_list(), expected_refs=refs) == []


def test_within_limit_proposals_need_no_button(service):
    svc, decisions = service
    small = [d for d in decisions if not d["needs_approval"]]
    assert small
    for d in small:
        assert views.pending_approval_id(svc, d["account_id"]) is None
        with pytest.raises(ApprovalError):
            views.approve_proposal(svc, d["account_id"], approver="Manager")


# -- the app's pages, against a fake streamlit ------------------------------------


def _run_app(monkeypatch, **kwargs):
    from tests.fake_streamlit import FakeStreamlit, Rerun

    fake = FakeStreamlit(**kwargs)
    monkeypatch.setitem(sys.modules, "streamlit", fake)
    try:
        runpy.run_path(str(APP), run_name="__main__")
    except Rerun:  # a button asked for a redraw: clicks do not repeat, session state stays
        fake.buttons, fake.calls = set(), []
        runpy.run_path(str(APP), run_name="__main__")
    return fake


@pytest.mark.parametrize("page", ["Accounts", "Memory", "Proposals", "Approvals", "Wave chart"])
def test_every_page_runs(monkeypatch, page):
    fake = _run_app(monkeypatch, page=page)
    assert fake.called("title") and not fake.called("error")


def test_wave_chart_page_plots_baseline_and_says_results_are_pending(monkeypatch):
    if views.RESULTS_FILE.exists():
        pytest.skip("evaluation results exist; the pending label is not shown")
    fake = _run_app(monkeypatch, page="Wave chart")
    (args, kwargs), = fake.called("line_chart")
    assert list(args[0]) == ["Wave", "Baseline"] and kwargs["y"] == ["Baseline"]
    assert views.PENDING_LABEL in fake.text_of("warning")


def test_memory_page_shows_recall_and_profile(monkeypatch):
    fake = _run_app(monkeypatch, page="Memory", session_state={"account": "A017"})
    text = fake.text_of("write", "text")
    assert "account A017" in text and "Account A017 profile" in text


def test_approve_button_on_the_proposals_page(monkeypatch):
    # Same source as the Proposals page: saved evaluation results first, else the mock data.
    decisions, _ = views.load_saved_proposals()
    if decisions is None:
        decisions, _ = data.load_decisions()
    account_id = next(d["account_id"] for d in decisions if d["needs_approval"])
    state = {"account": account_id}
    fake = _run_app(monkeypatch, page="Proposals", session_state=state,
                    inputs={f"approver_{account_id}": "Manager"}, buttons={f"approve_{account_id}"})
    assert "Approved and executed" in fake.text_of("success")
    svc = state["approval_service"]
    assert views.proposal_status(svc, account_id) == "executed"
    assert not fake.called("button"), "the redrawn page must not still offer Approve or Reject"


# -- F3: saved agent decisions ----------------------------------------------------


def _saved(tmp_path, **changes):
    decision = {
        "account_id": "A003", "action": "hold", "increase_pct_offered": 8.0, "exception_pct": 0.0,
        "expiry_date": None, "trade_offer": "none", "rationale": "test", "recalled_memories": [],
        "draft_message": "test", "needs_approval": False,
    }
    payload = {"announced_increase_pct": 8.0, "memory_backend": "local fallback, not Hindsight",
               "memory_agent_decisions": [decision], **changes}
    path = tmp_path / "eval.json"
    path.write_text(json.dumps(payload))
    return path


def test_saved_proposals_are_loaded_and_labelled(tmp_path):
    decisions, note = views.load_saved_proposals(_saved(tmp_path))
    assert [d["account_id"] for d in decisions] == ["A003"]
    assert "not a live run" in note and "local fallback, not Hindsight" in note


@pytest.mark.parametrize("changes", [
    {"mock": True},
    {"memory_agent_decisions": []},
    {"memory_agent_decisions": [{"account_id": "A003"}]},
])
def test_saved_proposals_refuse_unusable_files(tmp_path, changes):
    assert views.load_saved_proposals(_saved(tmp_path, **changes))[0] is None


def test_saved_proposals_missing_file(tmp_path):
    assert views.load_saved_proposals(tmp_path / "nope.json")[0] is None
