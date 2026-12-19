"""Approval queue, audit log and concession ledger (tasks B1 to B5, owner: Samith).

Contract: ApprovalRecord and AuditLogEntry in src/contracts.py.
Rule: no exception is executed without an approved ApprovalRecord, and every proposal is logged.

- queue.py    B1: ApprovalQueue (pending -> approved or rejected)
- audit.py    B2: AuditLog (append-only, LOG-000001 ...)
- ledger.py   B3: ConcessionLedger (size, reason, expiry, outcome)
- feedback.py B4: decision_to_event, outcome_to_event, record_feedback
- budget.py   X1: ExceptionBudget (live exception budget vs cap)
- service.py  ApprovalService: the workflow and the local JSON store
- checks.py   B5: check_stage4(), used by scripts/stage4_check.py
"""

from src.approval.audit_log import DEFAULT_AUDIT_LOG_PATH, AuditLog
from src.approval.budget import DEFAULT_EXCEPTION_BUDGET_CAP_PCT, ExceptionBudget
from src.approval.checks import check_stage4
from src.approval.feedback import decision_to_event, outcome_to_event, record_feedback
from src.approval.ledger import DEFAULT_LEDGER_PATH, ConcessionEntry, ConcessionLedger
from src.approval.queue import (
    DEFAULT_APPROVAL_LIMIT_PCT,
    DEFAULT_QUEUE_PATH,
    ApprovalError,
    ApprovalQueue,
)
from src.approval.service import ApprovalRequired, ApprovalService, decision_ref

__all__ = [
    "ApprovalError",
    "ApprovalQueue",
    "ApprovalRequired",
    "ApprovalService",
    "AuditLog",
    "ConcessionEntry",
    "ConcessionLedger",
    "DEFAULT_APPROVAL_LIMIT_PCT",
    "DEFAULT_AUDIT_LOG_PATH",
    "DEFAULT_EXCEPTION_BUDGET_CAP_PCT",
    "DEFAULT_LEDGER_PATH",
    "DEFAULT_QUEUE_PATH",
    "ExceptionBudget",
    "check_stage4",
    "decision_ref",
    "decision_to_event",
    "outcome_to_event",
    "record_feedback",
]
