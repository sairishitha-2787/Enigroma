"""End-to-end integration tests (task I1, owner: Samith)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.run_integration import run_integration
from src.approval import (
    ApprovalQueue,
    AuditLog,
    ConcessionLedger,
    check_stage4,
)
from src.contracts import (
    BEHAVIORS,
    ApprovalRecord,
    AuditLogEntry,
    Decision,
    Event,
    RunMetrics,
)
from src.memory import hindsight_memory

ROOT = Path(__file__).resolve().parent.parent


def _mixed_decide_fn(
    account_public: dict,
    pushback: Event,
    memories: list[str],
    wave: int,
    announced: float,
) -> Decision:
    """Deterministic fake decider: never sees planted_behavior."""
    assert "planted_behavior" not in account_public
    acc_id = account_public["account_id"]
    num = int(acc_id[1:])
    if num % 3 == 0:
        return Decision(
            account_id=acc_id,
            action="exception",
            increase_pct_offered=round(announced - 3.0, 2),
            exception_pct=3.0,
            expiry_date="2027-07-15",
            trade_offer="none",
            rationale=f"Fake decider exception for {acc_id} ({len(memories)} memories).",
            recalled_memories=list(memories),
            draft_message="Temporary 3-point exception.",
            needs_approval=True,
        )
    if num % 3 == 1:
        return Decision(
            account_id=acc_id,
            action="trade",
            increase_pct_offered=announced,
            exception_pct=0.0,
            expiry_date="2027-07-15",
            trade_offer="bundled service",
            rationale=f"Fake decider trade for {acc_id} ({len(memories)} memories).",
            recalled_memories=list(memories),
            draft_message="Full increase with bundled service.",
            needs_approval=False,
        )
    return Decision(
        account_id=acc_id,
        action="hold",
        increase_pct_offered=announced,
        exception_pct=0.0,
        expiry_date=None,
        trade_offer="none",
        rationale=f"Fake decider hold for {acc_id} ({len(memories)} memories).",
        recalled_memories=list(memories),
        draft_message="Holding full increase.",
        needs_approval=False,
    )


def _assert_no_behavior_leak(text: str, label: str) -> None:
    assert "planted_behavior" not in text, f"planted_behavior key leaked in {label}"
    for behavior in BEHAVIORS:
        assert behavior not in text, f"behavior {behavior!r} leaked in {label}"


def test_integration_dry_run_leaves_exceptions_pending(tmp_path):
    summary = run_integration(
        seed=1896,
        policy_name="memory_agent",
        wave=3,
        auto_approve_for_demo=False,
        use_local_memory=True,
        output_dir=tmp_path,
        decide_fn=_mixed_decide_fn,
    )

    assert summary["proposals_queued"] > 0
    assert summary["proposals_pending"] == summary["proposals_queued"]
    assert summary["ledger_entries"] == 0

    metrics_path = tmp_path / "metrics.json"
    approvals_path = tmp_path / "approvals.json"
    log_path = tmp_path / "audit_log.jsonl"
    ledger_path = tmp_path / "concession_ledger.json"
    for p in (metrics_path, approvals_path, log_path, ledger_path):
        assert p.exists(), f"missing artifact {p.name}"

    # Valid contract schemas.
    metrics = RunMetrics.from_dict(json.loads(metrics_path.read_text(encoding="utf-8")))
    assert metrics.seed == 1896
    assert metrics.policy == "memory_agent"
    assert [w.wave for w in metrics.waves] == [1, 2, 3]
    assert len(metrics.learning_curve) == 3

    queue = ApprovalQueue(path=approvals_path)
    all_recs = queue.list_all()
    assert len(all_recs) == summary["proposals_queued"]
    assert all(isinstance(r, ApprovalRecord) and r.status == "pending" for r in all_recs)

    audit = AuditLog(path=log_path)
    entries = audit.read_all()
    assert all(isinstance(e, AuditLogEntry) for e in entries)
    # Zero exceptions executed without an approved record.
    assert [e for e in entries if e.action == "executed" and e.exception_pct > 0] == []
    assert check_stage4(all_recs, entries) == []

    ledger = ConcessionLedger(path=ledger_path)
    assert ledger.list_all() == []

    # No planted_behavior leakage in any artifact or retained memory text.
    _assert_no_behavior_leak(approvals_path.read_text(encoding="utf-8"), "approvals.json")
    _assert_no_behavior_leak(log_path.read_text(encoding="utf-8"), "audit_log.jsonl")
    _assert_no_behavior_leak(ledger_path.read_text(encoding="utf-8"), "concession_ledger.json")
    _assert_no_behavior_leak(metrics_path.read_text(encoding="utf-8"), "metrics.json")
    for item in hindsight_memory._local_backend._by_id.values():
        _assert_no_behavior_leak(item.text, f"memory:{item.event.event_id}")


def test_integration_auto_approve_executes_and_records_ledger(tmp_path):
    summary = run_integration(
        seed=1896,
        policy_name="memory_agent",
        wave=3,
        auto_approve_for_demo=True,
        use_local_memory=True,
        output_dir=tmp_path,
        decide_fn=_mixed_decide_fn,
    )

    assert summary["proposals_queued"] > 0
    assert summary["proposals_pending"] == 0
    assert summary["ledger_entries"] == summary["proposals_queued"]

    queue = ApprovalQueue(path=tmp_path / "approvals.json")
    audit = AuditLog(path=tmp_path / "audit_log.jsonl")
    ledger = ConcessionLedger(path=tmp_path / "concession_ledger.json")

    assert queue.list_pending() == []
    assert all(r.status == "approved" for r in queue.list_all())
    assert len(ledger.list_all()) == summary["proposals_queued"]
    assert check_stage4(queue.list_all(), audit.read_all()) == []


def test_integration_cli_runs_with_local_memory(tmp_path):
    out_dir = tmp_path / "cli_run"
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "run_integration.py"),
            "--seed",
            "1896",
            "--policy",
            "baseline",
            "--wave",
            "3",
            "--use-local-memory",
            "--output-dir",
            str(out_dir),
        ],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Integration run summary" in result.stdout
    for name in ("metrics.json", "approvals.json", "audit_log.jsonl", "concession_ledger.json"):
        assert (out_dir / name).exists()


def test_integration_refuses_mock_dir():
    with pytest.raises(ValueError, match="data/mock"):
        run_integration(
            use_local_memory=True,
            output_dir=ROOT / "data" / "mock",
            decide_fn=_mixed_decide_fn,
        )
