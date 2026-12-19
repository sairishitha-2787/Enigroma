"""Stage 4 rules as a function (task B5, owner: Samith).

check_stage4() reads approval records and audit log entries (objects or plain dicts, so
it works on data/mock/ files and on a saved ApprovalService store) and returns a list of
problems. An empty list means stage 4 passes:

1. Entry ids are LOG-000001, LOG-000002, ... with no gaps or repeats.
2. The first entry for every decision is "proposed", and every proposal the caller
   expected (expected_refs) is in the log.
3. Every approval record has an "approval_requested" entry.
4. Every "executed" entry with an exception names an approval record that is approved,
   for the same decision, and an "approved" entry comes before the execution.
5. An exception above the approval limit was approved by a manager, not by the system.
6. No decision is executed twice, and nothing is executed after a rejection unless it was
   proposed again.
7. The decision in every approval record is valid, including needs_approval matching the
   approval limit (validate_decision()).
"""

from __future__ import annotations

from typing import Any, Iterable

from src.contracts import ApprovalRecord, AuditLogEntry, validate_decision
from src.simulator import config


def _as_dict(x: Any) -> dict[str, Any]:
    return x.to_dict() if hasattr(x, "to_dict") else dict(x)


def check_stage4(
    approvals: Iterable[ApprovalRecord | dict[str, Any]],
    entries: Iterable[AuditLogEntry | dict[str, Any]],
    expected_refs: Iterable[str] | None = None,
    approval_limit_pts: float = config.APPROVAL_LIMIT_PTS,
) -> list[str]:
    recs = {r["approval_id"]: r for r in map(_as_dict, approvals)}
    log = [_as_dict(e) for e in entries]
    problems: list[str] = []

    for i, e in enumerate(log, start=1):
        if e["entry_id"] != f"LOG-{i:06d}":
            problems.append(f"entry {i} has id {e['entry_id']}, expected LOG-{i:06d}")
            break

    seen: set[str] = set()
    state: dict[str, str] = {}          # decision_ref -> last lifecycle action
    approved_ids: set[str] = set()      # approval ids with an "approved" entry so far
    requested_ids: set[str] = set()
    for e in log:
        ref, action, eid = e["decision_ref"], e["action"], e["entry_id"]
        if ref not in seen and action != "proposed":
            problems.append(f"{eid}: first entry for {ref} is {action!r}, not 'proposed'")
        seen.add(ref)
        if action == "proposed":
            if state.get(ref) not in (None, "rejected"):
                problems.append(f"{eid}: {ref} proposed again while {state[ref]}")
            state[ref] = "proposed"
        elif action == "approval_requested":
            if e.get("approval_id"):
                requested_ids.add(e["approval_id"])
        elif action == "approved":
            if e.get("approval_id"):
                approved_ids.add(e["approval_id"])
        elif action == "rejected":
            state[ref] = "rejected"
        elif action == "executed":
            if state.get(ref) == "executed":
                problems.append(f"{eid}: {ref} executed twice")
            if state.get(ref) == "rejected":
                problems.append(f"{eid}: {ref} executed after it was rejected")
            state[ref] = "executed"
            if e["exception_pct"] > 0:
                aid = e.get("approval_id")
                rec = recs.get(aid) if aid else None
                if rec is None:
                    problems.append(f"{eid}: {ref} executed a {e['exception_pct']}-point exception with no approval record")
                    continue
                if rec["status"] != "approved":
                    problems.append(f"{eid}: {ref} executed but {aid} is {rec['status']}")
                if rec["decision_ref"] != ref:
                    problems.append(f"{eid}: {aid} is for {rec['decision_ref']}, not {ref}")
                if aid not in approved_ids:
                    problems.append(f"{eid}: {ref} executed before an 'approved' entry for {aid}")
                if e["exception_pct"] > approval_limit_pts and (
                    not rec.get("approver") or str(rec["approver"]).startswith("system")
                ):
                    problems.append(f"{eid}: {ref} exception above {approval_limit_pts} points not approved by a manager")

    for aid, rec in recs.items():
        if aid not in requested_ids:
            problems.append(f"{aid} has no 'approval_requested' entry in the log")
        if isinstance(rec.get("decision"), dict):
            for p in validate_decision(rec["decision"], approval_limit_pts=approval_limit_pts):
                problems.append(f"{aid}: decision is invalid: {p}")

    for ref in expected_refs or ():
        if ref not in seen:
            problems.append(f"proposal {ref} is missing from the log")
    return problems
