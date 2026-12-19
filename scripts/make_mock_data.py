"""Write the mock data files in data/mock/ (task K5) so the UI can start before the
memory layer, agent and approval step exist.

- accounts.json, events.json and metrics.json["baseline"] come from the simulator.
- decisions.json, approvals.json, audit_log.json and metrics.json["memory_agent_placeholder"]
  are MOCK: hand-written rules, not agent output and not results.

    python scripts/make_mock_data.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.contracts import ApprovalRecord, AuditLogEntry, Decision  # noqa: E402
from src.metrics import run_metrics  # noqa: E402
from src.simulator import config, run_simulation  # noqa: E402
from src.simulator.oracle import make_oracle_policy  # noqa: E402
from src.simulator.waves import _add_months  # noqa: E402

OUT = ROOT / "data" / "mock"
MOCK_NOTE = ("MOCK data for building the interface. Synthetic accounts. Decisions, approvals and the "
             "memory-agent numbers are placeholders, not agent output and not results.")


def _write(name: str, payload: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(payload, indent=2) + "\n")


def mock_decision(acc, wave3_reason: str, memories: list[str], n: int) -> Decision:
    """Hand-written MOCK rules that give the UI one of each kind of decision."""
    announced = config.ANNOUNCED_INCREASE_PCT
    b = acc.planted_behavior
    expiry = _add_months(config.WAVE_DATES[3], config.MOCK_EXPIRY_MONTHS)
    if b == "flight_risk" and n % 2 == 0:
        action, trade, exc = "exception", "none", 3.0
    elif b == "flight_risk":
        action, trade, exc = "trade", "phased increase", 0.0
    elif b == "value_responder":
        action, trade, exc = "trade", "bundled service", 0.0
    else:
        action, trade, exc = "hold", "none", 0.0
    offered = announced - exc
    msg = {
        "hold": f"Thanks for raising this. We're keeping the {announced:.1f}% increase, and here is what it funds for your team.",
        "exception": f"We can apply {offered:.1f}% until {expiry}, after which the standard price applies. A re-pricing notice will follow.",
        "trade": f"We can keep the {announced:.1f}% increase with a {trade} until {expiry}. A re-pricing notice will follow.",
    }[action]
    return Decision(
        account_id=acc.account_id,
        action=action,  # type: ignore[arg-type]
        increase_pct_offered=offered,
        exception_pct=exc,
        expiry_date=None if action == "hold" else expiry,
        trade_offer=trade,  # type: ignore[arg-type]
        rationale=f"MOCK: placeholder reasoning for the UI (wave 3 pushback: {wave3_reason}).",
        recalled_memories=memories,
        draft_message=f"MOCK: {msg}",
        needs_approval=exc > config.APPROVAL_LIMIT_PTS,
    )


def main() -> None:
    seed = config.DEFAULT_SEED
    run = run_simulation(seed=seed)
    by_id = {a.account_id: a for a in run.accounts}

    _write("accounts.json", {
        "note": "Synthetic accounts from the simulator. The planted behavior is hidden on purpose.",
        "seed": seed,
        "accounts": [a.public_dict() for a in run.accounts],
    })

    memory_events = run.memory_events((1, 2))
    _write("events.json", {
        "note": "Synthetic wave 1 and 2 events from the simulator (baseline policy). retain_text is what memory stores.",
        "seed": seed,
        "events": [{**e.to_dict(), "retain_text": e.to_retain_text()} for e in memory_events],
    })

    texts: dict[str, list[str]] = {}
    for e in memory_events:
        texts.setdefault(e.account_id, []).append(e.to_retain_text())
    wave3 = run.waves[2]
    pushbacks = [e for e in wave3.events if e.event_type == "pushback"]
    # n counts within each behavior, so flight risks alternate exception / phased trade
    # however many are left after the refusals in waves 1 and 2.
    seen: dict[str, int] = {}
    decisions = []
    for e in pushbacks:
        acc = by_id[e.account_id]
        n = seen.get(acc.planted_behavior, 0)
        seen[acc.planted_behavior] = n + 1
        decisions.append(mock_decision(acc, e.reason or "", texts.get(e.account_id, []), n))
    _write("decisions.json", {"mock": True, "note": MOCK_NOTE, "wave": 3,
                              "decisions": [d.to_dict() for d in decisions]})

    approvals: list[ApprovalRecord] = []
    log: list[AuditLogEntry] = []
    statuses = ["approved", "pending", "rejected"]

    def add_log(actor, action, d, approval_id=None, note=""):
        log.append(AuditLogEntry(
            entry_id=f"LOG-{len(log) + 1:06d}",
            timestamp=f"2027-01-16T{9 + len(log) // 60:02d}:{len(log) % 60:02d}:00+05:30",
            actor=actor, action=action, account_id=d.account_id, wave=3,
            decision_ref=f"W3-{d.account_id}", increase_pct=d.increase_pct_offered,
            exception_pct=d.exception_pct, approval_id=approval_id, note=note,
        ))

    k = 0
    for d in decisions:
        add_log("memory_agent", "proposed", d, note="MOCK")
        if d.needs_approval:
            status = statuses[k % 3]
            k += 1
            apr = ApprovalRecord(
                approval_id=f"APR-W3-{d.account_id}", decision_ref=f"W3-{d.account_id}",
                account_id=d.account_id, wave=3, decision=d.to_dict(), status=status,  # type: ignore[arg-type]
                requested_at="2027-01-16T09:00:00+05:30",
                approver=None if status == "pending" else "Manager (mock)",
                decided_at=None if status == "pending" else "2027-01-16T15:00:00+05:30",
                comment="MOCK",
            )
            approvals.append(apr)
            add_log("system", "approval_requested", d, apr.approval_id)
            if status == "approved":
                add_log("manager", "approved", d, apr.approval_id)
                add_log("system", "executed", d, apr.approval_id)
            elif status == "rejected":
                add_log("manager", "rejected", d, apr.approval_id)
        else:
            add_log("system", "executed", d)

    _write("approvals.json", {"mock": True, "note": MOCK_NOTE, "approvals": [a.to_dict() for a in approvals]})
    _write("audit_log.json", {"mock": True, "note": MOCK_NOTE, "entries": [e.to_dict() for e in log]})

    baseline = run_metrics(run)
    placeholder_run = run_simulation(seed=seed, policies={3: ("memory_agent_placeholder", make_oracle_policy(run.accounts))})
    placeholder = run_metrics(placeholder_run)
    _write("metrics.json", {
        "note": "baseline: simulator output for the baseline policy. memory_agent_placeholder: MOCK for the wave chart only.",
        "baseline": baseline.to_dict(),
        "memory_agent_placeholder": {
            "mock": True,
            "note": ("Placeholder from a test-only policy that reads the hidden planted behaviors. "
                     "Not the memory agent and not a result. Replace with the stage 6 evaluation output."),
            **placeholder.to_dict(),
        },
    })
    print(f"Wrote mock files to {OUT.relative_to(ROOT)}: accounts, events, decisions, approvals, audit_log, metrics")


if __name__ == "__main__":
    main()
