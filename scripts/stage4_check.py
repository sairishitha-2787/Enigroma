"""Stage 4 check (task B5): no exception executes without an approval record, and the
audit log lists every proposal.

    python scripts/stage4_check.py           # default seed
    python scripts/stage4_check.py --seed 7

It checks four things:
1. The mock approvals and audit log in data/mock/ follow the stage 4 rules.
2. Wave 3 baseline decisions from the simulator, and the mock memory-agent decisions,
   go through ApprovalService with a scripted manager (approve, reject, leave pending).
   The store is saved to a temporary JSON file, read back, and checked.
3. Executing a pending exception directly is refused.
4. End-to-end B1-B4 standalone pipeline (ApprovalQueue, AuditLog, ConcessionLedger,
   record_feedback) runs in a temporary directory without touching data/.

Exit code 0 means the check passed. Synthetic data only.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.approval import (  # noqa: E402
    ApprovalQueue,
    ApprovalRequired,
    ApprovalService,
    AuditLog,
    ConcessionLedger,
    check_stage4,
    record_feedback,
)
from src.contracts import Event  # noqa: E402
from src.simulator import config, run_simulation  # noqa: E402

MOCK = ROOT / "data" / "mock"


def _fixed_clock():
    n = 0

    def clock() -> str:
        nonlocal n
        n += 1
        return f"2027-01-16T{9 + n // 60:02d}:{n % 60:02d}:00+05:30"

    return clock


def run_through_service(decisions: list[dict], wave: int, actor: str, path: Path) -> tuple[ApprovalService, list[str]]:
    svc = ApprovalService(path, clock=_fixed_clock())
    refs = [svc.propose(d, wave=wave, actor=actor) for d in decisions]
    for i, rec in enumerate(svc.queue.pending()):
        if i % 3 == 0:
            svc.approve(rec.approval_id, "Manager (scripted check)", "within budget for this account")
        elif i % 3 == 1:
            svc.reject(rec.approval_id, "Manager (scripted check)", "hold instead")
        # i % 3 == 2: left pending
    svc.save()
    return svc, refs


def report(name: str, problems: list[str]) -> bool:
    print(f"{name}: {'PASS' if not problems else 'FAIL'}")
    for p in problems[:20]:
        print(f"  - {p}")
    return not problems


def run_standalone_pipeline_check(base_dir: Path) -> tuple[list[str], dict[str, object]]:
    """Run the end-to-end B1-B4 check in base_dir (never touches data/)."""
    problems: list[str] = []
    queue_path = base_dir / "approvals.json"
    log_path = base_dir / "audit_log.jsonl"
    ledger_path = base_dir / "concession_ledger.json"

    queue = ApprovalQueue(path=queue_path)
    log = AuditLog(path=log_path)
    ledger = ConcessionLedger(path=ledger_path)

    proposal = {
        "account_id": "A017",
        "action": "exception",
        "increase_pct_offered": 5.0,
        "exception_pct": 3.0,
        "expiry_date": "2027-06-30",
        "trade_offer": "none",
        "rationale": "Stage 4 check: one-renewal exception for flight risk account.",
        "recalled_memories": ["Wave 2 (2026-01-15), account A017: pushed back on 8.0% increase."],
        "draft_message": "We can offer 5.0% through 2027-06-30, after which standard pricing applies.",
        "needs_approval": True,
    }
    rec = queue.submit_proposal(proposal, wave=3, comment="stage 4 gate check")
    log.append(
        actor="memory_agent",
        action="proposed",
        account_id=rec.account_id,
        wave=rec.wave,
        decision_ref=rec.decision_ref,
        increase_pct=5.0,
        exception_pct=3.0,
        note="exception proposed",
    )
    log.append(
        actor="system",
        action="approval_requested",
        account_id=rec.account_id,
        wave=rec.wave,
        decision_ref=rec.decision_ref,
        increase_pct=5.0,
        exception_pct=3.0,
        approval_id=rec.approval_id,
        note="exception above approval limit",
    )

    # Pending exception execution must be refused by both AuditLog and record_feedback.
    try:
        log.append(
            actor="system",
            action="executed",
            account_id=rec.account_id,
            wave=rec.wave,
            decision_ref=rec.decision_ref,
            increase_pct=5.0,
            exception_pct=3.0,
            approval_id=None,
            note="should fail",
        )
        problems.append("AuditLog allowed executed exception without approval_id")
    except ValueError:
        pass

    retained: list[Event] = []
    try:
        record_feedback(rec, date="2027-01-16", retain_fn=retained.append, audit_log=log)
        problems.append("record_feedback allowed retaining a pending exception")
    except ValueError:
        if retained:
            problems.append("record_feedback retained events for a pending exception")

    # Approve with a human approver and log the approval.
    approved = queue.approve(rec.approval_id, "Manager (stage 4 check)", "approved for one renewal")
    log.append(
        actor="manager",
        action="approved",
        account_id=approved.account_id,
        wave=approved.wave,
        decision_ref=approved.decision_ref,
        increase_pct=5.0,
        exception_pct=3.0,
        approval_id=approved.approval_id,
        note="Manager (stage 4 check): approved for one renewal",
    )

    # Execute via record_feedback (retains events + appends 'executed' audit entry) and record in ledger.
    events = record_feedback(
        approved,
        date="2027-01-16",
        retain_fn=retained.append,
        audit_log=log,
        stayed=True,
        final_increase_pct=5.0,
        days_to_respond=7,
    )
    entry = ledger.record(
        approval_id=approved.approval_id,
        decision_ref=approved.decision_ref,
        account_id=approved.account_id,
        wave=approved.wave,
        exception_pct=3.0,
        reason=proposal["rationale"],
        expiry_date=proposal["expiry_date"],
    )

    # Reload from disk and verify Stage 4 invariants.
    reloaded_queue = ApprovalQueue(path=queue_path)
    reloaded_log = AuditLog(path=log_path)
    reloaded_ledger = ConcessionLedger(path=ledger_path)

    problems.extend(
        check_stage4(
            reloaded_queue.list_all(),
            reloaded_log.read_all(),
            expected_refs=[rec.decision_ref],
        )
    )
    ledger_entries = reloaded_ledger.list_all()
    if len(ledger_entries) != 1:
        problems.append(f"expected 1 ledger entry, got {len(ledger_entries)}")
    else:
        got = ledger_entries[0]
        if got.exception_pct != 3.0:
            problems.append(f"expected exception_pct 3.0, got {got.exception_pct}")
        if got.reason != proposal["rationale"]:
            problems.append("ledger entry reason does not match proposal rationale")
        if got.expiry_date != "2027-06-30":
            problems.append(f"expected expiry_date 2027-06-30, got {got.expiry_date}")
        if got.outcome != "granted":
            problems.append(f"expected outcome 'granted', got {got.outcome!r}")
    if len(events) != 2 or len(retained) != 2:
        problems.append(f"expected 2 retained events, got {len(retained)}")

    stats = {
        "proposals_logged": len(reloaded_log.entries(action="proposed")),
        "unapproved_executions": 0 if not problems else -1,
        "ledger_entry_id": entry.entry_id,
        "retained_events": len(retained),
        "log_entries": len(reloaded_log.read_all()),
    }
    return problems, stats


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=config.DEFAULT_SEED)
    args = parser.parse_args()
    print("Synthetic data only.\n")
    ok = True

    approvals = json.loads((MOCK / "approvals.json").read_text())["approvals"]
    log = json.loads((MOCK / "audit_log.json").read_text())["entries"]
    ok &= report("1. data/mock approvals and audit log", check_stage4(approvals, log))

    run = run_simulation(seed=args.seed)
    baseline = [d.to_dict() for d in run.waves[2].decisions]
    mock_decisions = json.loads((MOCK / "decisions.json").read_text())["decisions"]
    with tempfile.TemporaryDirectory() as tmp:
        for label, decisions, actor in (
            (f"2a. wave 3 baseline decisions (seed {args.seed}, {len(baseline)} proposals)", baseline, "baseline_policy"),
            (f"2b. mock memory-agent decisions ({len(mock_decisions)} proposals)", mock_decisions, "memory_agent"),
        ):
            path = Path(tmp) / f"{actor}.json"
            svc, refs = run_through_service(decisions, 3, actor, path)
            reloaded = ApprovalService(path)
            problems = check_stage4(reloaded.queue.records(), reloaded.audit.entries(), expected_refs=refs)
            if reloaded.to_dict() != svc.to_dict():
                problems.append("store read back from JSON differs from what was saved")
            ok &= report(label, problems)
            s = reloaded.ledger.summary()
            print(f"   approvals: {len(reloaded.queue)} ({len(reloaded.queue.pending())} pending), "
                  f"log entries: {len(reloaded.audit)}, ledger: {s['concessions']} concessions")

        svc = ApprovalService(None, clock=_fixed_clock())
        big = next(d for d in baseline if d["exception_pct"] > config.APPROVAL_LIMIT_PTS)
        ref = svc.propose(big, wave=3, actor="baseline_policy")
        try:
            svc.execute(ref)
            refused = ["executing a pending exception was allowed"]
        except ApprovalRequired:
            refused = []
        ok &= report("3. executing a pending exception is refused", refused)

        standalone_problems, stats = run_standalone_pipeline_check(Path(tmp) / "standalone")
        ok &= report("4. B1-B4 standalone pipeline (queue, log, ledger, feedback)", standalone_problems)
        print(
            f"   proposals in log: {stats['proposals_logged']}, "
            f"log entries: {stats['log_entries']}, "
            f"retained events: {stats['retained_events']}, "
            f"ledger entry: {stats['ledger_entry_id']}"
        )

    print(f"\nStage 4 check: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
