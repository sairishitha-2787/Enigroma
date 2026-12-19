"""Tests for the approval queue, audit log, concession ledger (B1 to B3) and the stage 4 rules (B5)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from src.approval import (
    DEFAULT_APPROVAL_LIMIT_PCT,
    DEFAULT_QUEUE_PATH,
    ApprovalError,
    ApprovalQueue,
    ApprovalRequired,
    ApprovalService,
    ConcessionEntry,
    ConcessionLedger,
    check_stage4,
)
from src.approval.ledger import LedgerError
from src.contracts import Decision

ROOT = Path(__file__).resolve().parent.parent
MOCK = ROOT / "data" / "mock"


def decision(account_id="A017", action="exception", exc=3.0, trade="none", expiry="2027-07-15"):
    return {
        "account_id": account_id,
        "action": action,
        "increase_pct_offered": 8.0 - exc,
        "exception_pct": exc,
        "expiry_date": None if action == "hold" else expiry,
        "trade_offer": trade,
        "rationale": "test",
        "recalled_memories": [],
        "draft_message": "test",
        "needs_approval": exc > 2.0,
    }


def clock():
    n = 0

    def tick():
        nonlocal n
        n += 1
        return f"2027-01-16T10:{n:02d}:00+05:30"

    return tick


@pytest.fixture
def svc():
    return ApprovalService(None, clock=clock())


def actions(svc, ref):
    return [e.action for e in svc.audit.entries(decision_ref=ref)]


# --- B1/B2: routing and logging ------------------------------------------------

def test_hold_is_logged_and_executed_without_approval(svc):
    ref = svc.propose(decision(action="hold", exc=0.0), wave=3)
    assert actions(svc, ref) == ["proposed", "executed"]
    assert svc.status(ref) == "executed" and len(svc.queue) == 0 and len(svc.ledger) == 0


def test_trade_goes_to_ledger_without_approval(svc):
    ref = svc.propose(decision(action="trade", exc=0.0, trade="bundled service"), wave=3)
    assert actions(svc, ref) == ["proposed", "executed"]
    entry = svc.ledger.for_decision(ref)
    assert entry.kind == "trade" and entry.trade_offer == "bundled service" and entry.size_pct == 0.0


def test_exception_above_limit_waits_for_manager(svc):
    ref = svc.propose(decision(exc=3.0), wave=3, actor="memory_agent", reason="budget_cannot_absorb")
    assert actions(svc, ref) == ["proposed", "approval_requested"]
    assert svc.status(ref) == "pending_approval"
    [rec] = svc.queue.pending()
    assert rec.approval_id == "APR-W3-A017" and rec.decision_ref == "W3-A017"
    assert svc.ledger.for_decision(ref) is None
    with pytest.raises(ApprovalRequired):
        svc.execute(ref)

    svc.approve(rec.approval_id, "Manager", "ok for one renewal")
    assert actions(svc, ref) == ["proposed", "approval_requested", "approved", "executed"]
    executed = svc.audit.entries(decision_ref=ref, action="executed")[0]
    assert executed.approval_id == "APR-W3-A017" and executed.exception_pct == 3.0
    entry = svc.ledger.for_decision(ref)
    assert entry.size_pct == 3.0 and entry.expiry_date == "2027-07-15"
    assert "budget_cannot_absorb" in entry.reason and entry.approval_id == "APR-W3-A017"


def test_rejected_exception_is_not_executed_and_can_be_proposed_again(svc):
    ref = svc.propose(decision(exc=3.0), wave=3)
    svc.reject("APR-W3-A017", "Manager", "hold instead")
    assert svc.status(ref) == "rejected" and len(svc.ledger) == 0
    with pytest.raises(ApprovalError):
        svc.execute(ref)
    svc.propose(decision(action="hold", exc=0.0), wave=3)
    assert actions(svc, ref) == ["proposed", "approval_requested", "rejected", "proposed", "executed"]
    assert check_stage4(svc.queue.records(), svc.audit.entries(), [ref]) == []


def test_small_exception_gets_a_system_approval_record(svc):
    ref = svc.propose(decision(exc=1.5), wave=3)
    assert actions(svc, ref) == ["proposed", "approval_requested", "approved", "executed"]
    rec = svc.queue.approved_for(ref)
    assert rec.approver.startswith("system") and svc.status(ref) == "executed"


def test_decision_with_wrong_needs_approval_is_refused(svc):
    with pytest.raises(ValueError, match="needs_approval"):
        svc.propose({**decision(exc=1.0), "needs_approval": True}, wave=3)
    with pytest.raises(ValueError, match="needs_approval"):
        svc.propose({**decision(exc=3.0), "needs_approval": False}, wave=3)
    assert len(svc.audit) == 0 and len(svc.queue) == 0


def test_service_uses_its_own_limit():
    svc = ApprovalService(None, approval_limit_pts=3.0, clock=clock())
    ref = svc.propose({**decision(exc=3.0), "needs_approval": False}, wave=3)
    assert svc.status(ref) == "executed"


def test_stage4_catches_invalid_decision_in_approval_record():
    rec = {"approval_id": "APR-W3-A001", "decision_ref": "W3-A001", "status": "pending", "approver": None,
           "decision": {**decision("A001", exc=3.0), "needs_approval": False}}
    log = [_entry(1, "W3-A001", "proposed", 3.0), _entry(2, "W3-A001", "approval_requested", 3.0, "APR-W3-A001")]
    assert any("needs_approval must be true" in p for p in check_stage4([rec], log))


def test_cannot_decide_twice_or_propose_twice(svc):
    svc.propose(decision(exc=3.0), wave=3)
    with pytest.raises(ApprovalError):
        svc.propose(decision(exc=3.0), wave=3)
    svc.approve("APR-W3-A017", "Manager")
    with pytest.raises(ApprovalError):
        svc.reject("APR-W3-A017", "Manager")
    with pytest.raises(ApprovalError):
        svc.approve("APR-W3-A999", "Manager")


def test_invalid_decision_and_actor_are_refused(svc):
    with pytest.raises(ValueError):
        svc.propose({**decision(), "increase_pct_offered": 7.0}, wave=3)
    with pytest.raises(ValueError):
        svc.propose(decision(), wave=3, actor="manager")


def test_log_ids_increase(svc):
    svc.propose(decision("A001", exc=3.0), wave=3)
    svc.propose(decision("A002", action="hold", exc=0.0), wave=3)
    ids = [e.entry_id for e in svc.audit.entries()]
    assert ids == [f"LOG-{i:06d}" for i in range(1, len(ids) + 1)]


def test_store_saves_and_loads(tmp_path):
    path = tmp_path / "store.json"
    svc = ApprovalService(path, clock=clock())
    svc.propose(decision("A001", exc=3.0), wave=3)
    svc.propose(decision("A002", action="trade", exc=0.0, trade="longer term"), wave=3)
    svc.save()
    again = ApprovalService(path)
    assert again.to_dict() == svc.to_dict()
    again.approve("APR-W3-A001", "Manager")
    assert again.status("W3-A001") == "executed"
    assert again.audit.entries()[-1].entry_id == f"LOG-{len(again.audit):06d}"


def test_save_needs_a_path(svc):
    with pytest.raises(ValueError):
        svc.save()


# --- B3: ledger -----------------------------------------------------------------

def test_ledger_outcomes_and_expiry_queries(svc):
    svc.propose(decision("A001", exc=1.5, expiry="2027-04-15"), wave=3)
    svc.propose(decision("A002", action="trade", exc=0.0, trade="phased increase", expiry="2027-10-15"), wave=3)
    svc.record_outcome("W3-A001", "accepted")
    assert [e.account_id for e in svc.ledger.expiring_between("2027-01-01", "2027-06-30")] == ["A001"]
    assert len(svc.ledger.active_on("2027-05-01")) == 1
    svc.record_outcome("W3-A002", "account_lost", "left after 14 days")
    assert svc.ledger.active_on("2027-05-01") == []
    s = svc.ledger.summary()
    assert s["concessions"] == 2 and s["exceptions"] == 1 and s["avg_exception_pct"] == 1.5
    assert s["by_outcome"]["accepted"] == 1 and s["by_outcome"]["account_lost"] == 1
    with pytest.raises(LedgerError):
        svc.record_outcome("W3-A001", "great")


def test_ledger_needs_expiry_and_unique_ids():
    entry = ConcessionEntry("CON-W3-A001", "W3-A001", "A001", 3, "exception", 3.0, "none", 5.0,
                            "test", "2027-01-16T10:00:00+05:30", "2027-07-15")
    led = ConcessionLedger()
    led.add(entry)
    with pytest.raises(LedgerError):
        led.add(entry)
    with pytest.raises(LedgerError):
        led.add(ConcessionEntry("CON-W3-A002", "W3-A002", "A002", 3, "exception", 3.0, "none", 5.0,
                                "test", "2027-01-16T10:00:00+05:30", ""))


# --- B5: stage 4 rules ------------------------------------------------------------

def test_mock_files_pass_stage4():
    approvals = json.loads((MOCK / "approvals.json").read_text())["approvals"]
    log = json.loads((MOCK / "audit_log.json").read_text())["entries"]
    assert check_stage4(approvals, log) == []


def _entry(i, ref, action, exc=0.0, approval_id=None):
    return {"entry_id": f"LOG-{i:06d}", "timestamp": "t", "actor": "system", "action": action,
            "account_id": ref[3:], "wave": 3, "decision_ref": ref, "increase_pct": 8.0 - exc,
            "exception_pct": exc, "approval_id": approval_id, "note": ""}


def test_stage4_catches_exception_without_approval():
    log = [_entry(1, "W3-A001", "proposed", 3.0), _entry(2, "W3-A001", "executed", 3.0)]
    assert any("no approval record" in p for p in check_stage4([], log))


def test_stage4_catches_pending_or_system_approval_above_limit():
    rec = {"approval_id": "APR-W3-A001", "decision_ref": "W3-A001", "status": "pending", "approver": None}
    log = [_entry(1, "W3-A001", "proposed", 3.0), _entry(2, "W3-A001", "approval_requested", 3.0, "APR-W3-A001"),
           _entry(3, "W3-A001", "executed", 3.0, "APR-W3-A001")]
    problems = check_stage4([rec], log)
    assert any("is pending" in p for p in problems)
    assert any("before an 'approved' entry" in p for p in problems)
    rec2 = {**rec, "status": "approved", "approver": "system (within approval limit)"}
    log2 = log[:2] + [_entry(3, "W3-A001", "approved", 3.0, "APR-W3-A001"),
                      _entry(4, "W3-A001", "executed", 3.0, "APR-W3-A001")]
    assert any("not approved by a manager" in p for p in check_stage4([rec2], log2))


def test_stage4_catches_missing_proposal_bad_ids_and_double_execution():
    log = [_entry(1, "W3-A001", "executed"), _entry(3, "W3-A002", "proposed"),
           _entry(4, "W3-A002", "executed"), _entry(5, "W3-A002", "executed")]
    problems = check_stage4([], log, expected_refs=["W3-A001", "W3-A002", "W3-A003"])
    assert any("not 'proposed'" in p for p in problems)
    assert any("expected LOG-000002" in p for p in problems)
    assert any("executed twice" in p for p in problems)
    assert any("W3-A003 is missing" in p for p in problems)


def test_stage4_catches_approval_without_request():
    rec = {"approval_id": "APR-W3-A001", "decision_ref": "W3-A001", "status": "approved", "approver": "Manager"}
    log = [_entry(1, "W3-A001", "proposed", 3.0), _entry(2, "W3-A001", "approved", 3.0, "APR-W3-A001"),
           _entry(3, "W3-A001", "executed", 3.0, "APR-W3-A001")]
    assert any("no 'approval_requested'" in p for p in check_stage4([rec], log))


def test_stage4_script_passes():
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "stage4_check.py")],
                         capture_output=True, text=True, cwd=ROOT)
    assert out.returncode == 0, out.stdout + out.stderr
    assert "Stage 4 check: PASS" in out.stdout


# --- B1: standalone ApprovalQueue API ------------------------------------------

def test_queue_exports_defaults():
    assert DEFAULT_APPROVAL_LIMIT_PCT == 2.0
    assert DEFAULT_QUEUE_PATH == Path("data/approvals.json")


def test_queue_requires_approval():
    q = ApprovalQueue()
    assert q.requires_approval(decision(action="hold", exc=0.0)) is False
    assert q.requires_approval(decision(exc=2.0)) is False
    assert q.requires_approval(decision(exc=2.5)) is True
    assert q.requires_approval(Decision.from_dict(decision(exc=2.5))) is True
    assert q.requires_approval({**decision(exc=1.0), "needs_approval": True}) is True

    strict = ApprovalQueue(approval_limit_pct=1.0)
    assert strict.requires_approval({**decision(exc=1.5), "needs_approval": False}) is True


def test_queue_submit_approve_and_persist(tmp_path):
    store = tmp_path / "approvals.json"
    q = ApprovalQueue(path=store)
    dec = Decision.from_dict(decision("A017", exc=3.0))
    rec = q.submit_proposal(dec, wave=3, comment="needs review")

    assert rec.approval_id == "APR-W3-A017"
    assert rec.decision_ref == "W3-A017"
    assert rec.status == "pending"
    assert q.list_pending() == [rec]
    assert q.list_all() == [rec]
    assert q.get("APR-W3-A017") == rec
    assert q.get_by_decision_ref("W3-A017") == rec
    assert q.get_by_decision_ref("W3-A999") is None
    assert store.exists()

    approved = q.approve("APR-W3-A017", "  Samith  ", "approved for one renewal")
    assert approved.status == "approved"
    assert approved.approver == "Samith"
    assert approved.decided_at is not None
    assert approved.comment == "approved for one renewal"
    assert q.list_pending() == []

    reloaded = ApprovalQueue(path=store)
    assert len(reloaded.list_all()) == 1
    got = reloaded.get("APR-W3-A017")
    assert got.status == "approved"
    assert got.approver == "Samith"
    assert got.comment == "approved for one renewal"


def test_queue_reject_and_persist(tmp_path):
    store = tmp_path / "approvals.json"
    q = ApprovalQueue(path=store)
    q.submit_proposal(decision("A021", exc=3.0), wave=3)
    rejected = q.reject("APR-W3-A021", "Manager", "hold instead")
    assert rejected.status == "rejected"
    assert rejected.approver == "Manager"
    assert rejected.decided_at is not None
    assert rejected.comment == "hold instead"

    reloaded = ApprovalQueue(path=store)
    assert reloaded.list_pending() == []
    assert reloaded.get_by_decision_ref("W3-A021").status == "rejected"


def test_queue_empty_approver_error(tmp_path):
    q = ApprovalQueue(path=tmp_path / "approvals.json")
    q.submit_proposal(decision("A017", exc=3.0), wave=3)
    for bad in ("", "   "):
        with pytest.raises(ValueError, match="approver"):
            q.approve("APR-W3-A017", bad, "ok")
        with pytest.raises(ValueError, match="approver"):
            q.reject("APR-W3-A017", bad, "no")
    assert q.get("APR-W3-A017").status == "pending"


def test_queue_already_decided_error(tmp_path):
    q = ApprovalQueue(path=tmp_path / "approvals.json")
    q.submit_proposal(decision("A001", exc=3.0), wave=3)
    q.approve("APR-W3-A001", "Manager", "ok")
    with pytest.raises(ApprovalError, match="already approved"):
        q.approve("APR-W3-A001", "Manager", "again")
    with pytest.raises(ApprovalError, match="already approved"):
        q.reject("APR-W3-A001", "Manager", "undo")

    q.submit_proposal(decision("A002", exc=3.0), wave=3)
    q.reject("APR-W3-A002", "Manager", "no")
    with pytest.raises(ApprovalError, match="already rejected"):
        q.approve("APR-W3-A002", "Manager", "override")
    with pytest.raises(ApprovalError, match="already rejected"):
        q.reject("APR-W3-A002", "Manager", "again")


def test_queue_invalid_decision_rejected(tmp_path):
    store = tmp_path / "approvals.json"
    q = ApprovalQueue(path=store)
    invalid_cases = [
        {"account_id": "A017"},                                     # missing keys
        {**decision(), "increase_pct_offered": 7.0},                # bad sum
        {**decision(exc=3.0), "needs_approval": False},             # wrong flag
        {**decision(action="hold", exc=0.0), "exception_pct": 1.0}, # hold with exc
        {**decision(exc=3.0), "expiry_date": None},                 # missing expiry
        {**decision(account_id="  ", exc=3.0)},                     # blank account_id
    ]
    for bad in invalid_cases:
        with pytest.raises(ValueError):
            q.submit_proposal(bad, wave=3)
    assert q.list_all() == []
    assert not store.exists()


def test_queue_loads_bare_list_format(tmp_path):
    store = tmp_path / "approvals.json"
    q = ApprovalQueue()
    rec = q.submit_proposal(decision("A005", exc=3.0), wave=3)
    store.write_text(json.dumps([rec.to_dict()]), encoding="utf-8")

    loaded = ApprovalQueue(path=store)
    assert [r.approval_id for r in loaded.list_all()] == ["APR-W3-A005"]
