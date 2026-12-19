"""Approval workflow and local storage (tasks B1 to B3, owner: Samith).

ApprovalService ties the queue, the audit log and the concession ledger together and
enforces the stage 4 rules:

- every proposal gets a "proposed" audit entry;
- an exception above the approval limit waits in the queue for a manager;
- nothing with exception_pct above 0 is executed without an approved ApprovalRecord.

Exceptions at or under the limit still get an approval record, approved by "system" at
once, so the rule above holds for every exception (see docs/APPROVAL.md; open for Samith).

Storage is one JSON file (standard library only). Pass path=None to keep it in memory.

    svc = ApprovalService("data/runs/approvals_store.json")
    ref = svc.propose(decision, wave=3, actor="memory_agent", reason="budget_cannot_absorb")
    for rec in svc.queue.pending():
        svc.approve(rec.approval_id, approver="Manager")
    svc.save()
"""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from src.approval.audit import AuditLog
from src.approval.ledger import ConcessionEntry, ConcessionLedger
from src.approval.queue import ApprovalError, ApprovalQueue
from src.contracts import Decision, validate_decision
from src.simulator import config

SYSTEM_APPROVER = "system (within approval limit)"
POLICY_ACTORS = {"baseline": "baseline_policy", "baseline_policy": "baseline_policy",
                 "memory_agent": "memory_agent"}


class ApprovalRequired(ApprovalError):
    """Raised when something tries to execute an exception that has no approved record."""


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def decision_ref(wave: int, account_id: str) -> str:
    return f"W{wave}-{account_id}"


class ApprovalService:
    def __init__(
        self,
        path: str | Path | None = None,
        approval_limit_pts: float = config.APPROVAL_LIMIT_PTS,
        announced_increase_pct: float = config.ANNOUNCED_INCREASE_PCT,
        clock: Callable[[], str] = _now,
    ) -> None:
        self.path = Path(path) if path else None
        self.approval_limit_pts = approval_limit_pts
        self.announced_increase_pct = announced_increase_pct
        self.clock = clock
        self.queue = ApprovalQueue()
        self.audit = AuditLog()
        self.ledger = ConcessionLedger()
        # decision_ref -> {"decision", "wave", "actor", "reason", "status"}
        self.proposals: dict[str, dict[str, Any]] = {}
        if self.path and self.path.exists():
            self._load(json.loads(self.path.read_text()))

    # -- workflow ---------------------------------------------------------------

    def needs_manager(self, decision: dict[str, Any]) -> bool:
        # validate_decision() already makes needs_approval match this for any proposal.
        return decision["exception_pct"] > self.approval_limit_pts

    def propose(
        self,
        decision: Decision | dict[str, Any],
        wave: int,
        actor: str = "memory_agent",
        reason: str = "",
    ) -> str:
        """Log a proposal and route it. Returns the decision_ref ("W3-A017").

        Holds and trades with no exception are executed at once. Exceptions at or under
        the limit get a system approval and are executed. Exceptions above the limit wait
        for approve() or reject(). A decision whose needs_approval does not match the limit
        is refused as invalid.
        """
        d = decision.to_dict() if isinstance(decision, Decision) else dict(decision)
        problems = validate_decision(d, self.announced_increase_pct, self.approval_limit_pts)
        if problems:
            raise ValueError(f"invalid decision for {d.get('account_id')}: {problems}")
        actor = POLICY_ACTORS.get(actor, actor)
        if actor not in ("baseline_policy", "memory_agent"):
            raise ValueError(f"actor must be baseline_policy or memory_agent, not {actor!r}")
        ref = decision_ref(wave, d["account_id"])
        prior = self.proposals.get(ref)
        if prior and prior["status"] != "rejected":
            raise ApprovalError(f"{ref} already has a proposal ({prior['status']})")
        self.proposals[ref] = {"decision": d, "wave": wave, "actor": actor, "reason": reason, "status": "proposed"}
        self._log(actor, "proposed", ref, note=f"{d['action']}; {reason}".strip("; "))

        if d["exception_pct"] <= 0 and not self.needs_manager(d):
            self.execute(ref)
        elif not self.needs_manager(d):
            rec = self.queue.request(decision_ref=ref, account_id=d["account_id"], wave=wave,
                                     decision=d, requested_at=self.clock(), comment="within approval limit")
            self._log("system", "approval_requested", ref, rec.approval_id)
            self.queue.approve(rec.approval_id, SYSTEM_APPROVER, decided_at=self.clock())
            self._log("system", "approved", ref, rec.approval_id,
                      note=f"exception at or under {self.approval_limit_pts:.1f} points")
            self.execute(ref)
        else:
            rec = self.queue.request(decision_ref=ref, account_id=d["account_id"], wave=wave,
                                     decision=d, requested_at=self.clock())
            self.proposals[ref]["status"] = "pending_approval"
            self._log("system", "approval_requested", ref, rec.approval_id,
                      note=f"exception above {self.approval_limit_pts:.1f} points")
        return ref

    def approve(self, approval_id: str, approver: str, comment: str = "") -> None:
        """A manager approves a pending exception; it is then executed."""
        rec = self.queue.approve(approval_id, approver, comment=comment, decided_at=self.clock())
        self._log("manager", "approved", rec.decision_ref, approval_id, note=f"{approver}: {comment}".rstrip(": "))
        self.execute(rec.decision_ref)

    def reject(self, approval_id: str, approver: str, comment: str = "") -> None:
        """A manager rejects a pending exception. Nothing is executed; propose again to retry."""
        rec = self.queue.reject(approval_id, approver, comment=comment, decided_at=self.clock())
        self.proposals[rec.decision_ref]["status"] = "rejected"
        self._log("manager", "rejected", rec.decision_ref, approval_id, note=f"{approver}: {comment}".rstrip(": "))

    def execute(self, ref: str) -> None:
        """Apply a proposal. Refuses an exception without an approved record."""
        p = self.proposals.get(ref)
        if p is None:
            raise ApprovalError(f"no proposal {ref!r}")
        if p["status"] == "executed":
            raise ApprovalError(f"{ref} was already executed")
        if p["status"] == "rejected":
            raise ApprovalError(f"{ref} was rejected")
        d = p["decision"]
        rec = self.queue.approved_for(ref)
        if (d["exception_pct"] > 0 or self.needs_manager(d)) and rec is None:
            raise ApprovalRequired(f"{ref}: a {d['exception_pct']}-point exception needs an approved record first")
        at = self.clock()
        p["status"] = "executed"
        self._log("system", "executed", ref, rec.approval_id if rec else None, note=d["action"])
        if d["action"] != "hold":
            self.ledger.add(ConcessionEntry(
                concession_id=f"CON-{ref}",
                decision_ref=ref,
                account_id=d["account_id"],
                wave=p["wave"],
                kind="exception" if d["action"] == "exception" else "trade",
                size_pct=d["exception_pct"],
                trade_offer=d["trade_offer"],
                increase_pct_offered=d["increase_pct_offered"],
                reason="; ".join(x for x in (p["reason"], d.get("rationale", "")) if x),
                granted_at=at,
                expiry_date=d["expiry_date"],
                approval_id=rec.approval_id if rec else None,
            ))

    def record_outcome(self, ref: str, outcome: str, note: str = "") -> ConcessionEntry:
        """Record what happened to a concession: accepted, account_lost, expired, renewed, withdrawn."""
        entry = self.ledger.for_decision(ref)
        if entry is None:
            raise ApprovalError(f"{ref} has no concession in the ledger")
        return self.ledger.record_outcome(entry.concession_id, outcome, self.clock(), note)

    def status(self, ref: str) -> str:
        return self.proposals[ref]["status"]

    # -- audit helper -------------------------------------------------------------

    def _log(self, actor: str, action: str, ref: str, approval_id: str | None = None, note: str = "") -> None:
        p = self.proposals[ref]
        d = p["decision"]
        self.audit.append(
            timestamp=self.clock(), actor=actor, action=action, account_id=d["account_id"],
            wave=p["wave"], decision_ref=ref, increase_pct=d["increase_pct_offered"],
            exception_pct=d["exception_pct"], approval_id=approval_id, note=note,
        )

    # -- storage ----------------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        return {
            "note": "Synthetic data. Local approval store: approvals, audit log, concession ledger.",
            "approval_limit_pts": self.approval_limit_pts,
            "announced_increase_pct": self.announced_increase_pct,
            "proposals": self.proposals,
            "approvals": self.queue.to_list(),
            "audit_log": self.audit.to_list(),
            "ledger": self.ledger.to_list(),
        }

    def _load(self, data: dict[str, Any]) -> None:
        self.proposals = data.get("proposals", {})
        self.queue = ApprovalQueue.from_list(data.get("approvals", []))
        self.audit = AuditLog.from_list(data.get("audit_log", []))
        self.ledger = ConcessionLedger.from_list(data.get("ledger", []))

    def save(self, path: str | Path | None = None) -> Path:
        """Write the store as JSON (atomic replace). Returns the path written."""
        target = Path(path) if path else self.path
        if target is None:
            raise ValueError("no path: pass one here or to ApprovalService(path=...)")
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=target.parent, suffix=".tmp")
        with os.fdopen(fd, "w") as fh:
            json.dump(self.to_dict(), fh, indent=2)
            fh.write("\n")
        os.replace(tmp, target)
        return target
