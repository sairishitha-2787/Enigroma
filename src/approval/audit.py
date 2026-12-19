"""Backwards-compatible re-export of AuditLog (task B2, owner: Samith).

The implementation lives in ``src/approval/audit_log.py``.
"""

from src.approval.audit_log import DEFAULT_AUDIT_LOG_PATH, AuditLog

__all__ = ["AuditLog", "DEFAULT_AUDIT_LOG_PATH"]
