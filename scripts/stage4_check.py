"""Stage 4 check (task B5): no exception executes without an approval record, and the
audit log lists every proposal.

    python scripts/stage4_check.py           # default seed
    python scripts/stage4_check.py --seed 7

It checks three things:
1. The mock approvals and audit log in data/mock/ follow the stage 4 rules.
2. Wave 3 baseline decisions from the simulator, and the mock memory-agent decisions,
   go through ApprovalService with a scripted manager (approve, reject, leave pending).
   The store is saved to a temporary JSON file, read back, and checked.
3. Executing a pending exception directly is refused.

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

from src.approval import ApprovalRequired, ApprovalService, check_stage4  # noqa: E402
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

    print(f"\nStage 4 check: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
