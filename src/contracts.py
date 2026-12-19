"""Shared data contracts (task K1). DRAFT: the team confirms these on day 1.

Every module passes these shapes around, and every JSON file in data/ uses them.
docs/CONTRACTS.md describes the same shapes in plain words.

Standard library only. Each dataclass has to_dict() and from_dict() so it can be
written to and read from JSON without extra packages.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from typing import Any, Literal, Optional, get_args

# ---------------------------------------------------------------------------
# Allowed values
# ---------------------------------------------------------------------------

Segment = Literal["SMB", "Mid-market", "Enterprise"]

# Planted behaviors. Simulator-only: never shown to the agent or written to memory.
Behavior = Literal["quiet_accepter", "bluffer", "flight_risk", "value_responder"]

EventType = Literal[
    "pushback",           # customer objects to the announced increase
    "increase_held",      # seller refused any concession
    "exception_granted",  # seller gave a price exception (points off the increase)
    "trade_agreed",       # seller gave a trade instead of (or with) an exception
    "increase_accepted",  # customer accepted a final increase and stayed
    "account_lost",       # customer left
]

Action = Literal["hold", "trade", "exception"]
TradeOffer = Literal["none", "longer term", "prepayment", "bundled service", "phased increase"]
PushbackReason = Literal[
    "threatened_to_leave",
    "budget_cannot_absorb",
    "evaluating_competitors",
    "asked_for_value_evidence",
]

ApprovalStatus = Literal["pending", "approved", "rejected"]
AuditActor = Literal["baseline_policy", "memory_agent", "manager", "system"]
AuditAction = Literal["proposed", "approval_requested", "approved", "rejected", "executed"]

ACTIONS: tuple[str, ...] = get_args(Action)
TRADE_OFFERS: tuple[str, ...] = get_args(TradeOffer)
EVENT_TYPES: tuple[str, ...] = get_args(EventType)
BEHAVIORS: tuple[str, ...] = get_args(Behavior)
SEGMENTS: tuple[str, ...] = get_args(Segment)
PUSHBACK_REASONS: tuple[str, ...] = get_args(PushbackReason)

REASON_TEXT: dict[str, str] = {
    "threatened_to_leave": "threatened to leave",
    "budget_cannot_absorb": "said their budget cannot absorb it this year",
    "evaluating_competitors": "said they are evaluating competitors",
    "asked_for_value_evidence": "asked for evidence of the value they get",
}


class _Base:
    """to_dict / from_dict helpers shared by every contract."""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)  # type: ignore[arg-type]

    @classmethod
    def from_dict(cls, data: dict[str, Any]):
        names = {f.name for f in fields(cls)}  # type: ignore[arg-type]
        return cls(**{k: v for k, v in data.items() if k in names})


# ---------------------------------------------------------------------------
# Account
# ---------------------------------------------------------------------------


@dataclass
class Account(_Base):
    account_id: str                 # "A001" .. "A060"
    segment: Segment
    annual_spend: float             # synthetic, in USD, before the increase
    starting_discount_pct: float    # discount already off list price, 0..20
    tenure_years: int
    contract_end_date: str          # ISO date, "2027-06-30"
    support_tickets_12m: int
    planted_behavior: Behavior      # HIDDEN. Simulator and evaluation only.

    def public_dict(self) -> dict[str, Any]:
        """Everything except the planted behavior. Use this for the agent, memory and UI."""
        d = self.to_dict()
        d.pop("planted_behavior")
        return d


# ---------------------------------------------------------------------------
# Event (what memory retains, one event per retain call)
# ---------------------------------------------------------------------------


@dataclass
class Event(_Base):
    event_id: str                   # "W1-A017-01"
    wave: int                       # 1, 2 or 3
    date: str                       # ISO date of the wave
    account_id: str
    event_type: EventType
    announced_increase_pct: float   # e.g. 8.0
    policy: str = "baseline"        # which policy handled the account ("baseline", "memory_agent")
    reason: Optional[PushbackReason] = None   # only on "pushback"
    exception_pct: float = 0.0      # points off the announced increase
    trade_offer: TradeOffer = "none"
    final_increase_pct: Optional[float] = None  # on "increase_accepted"
    expiry_date: Optional[str] = None           # on "exception_granted" / "trade_agreed"
    days_to_respond: Optional[int] = None       # on "increase_accepted" / "account_lost"

    def to_retain_text(self) -> str:
        """One line of plain text for Hindsight retain. Always names the account id."""
        head = f"Wave {self.wave} ({self.date}), account {self.account_id}:"
        inc = f"{self.announced_increase_pct:.1f}%"
        if self.event_type == "pushback":
            why = REASON_TEXT.get(self.reason or "", "objected")
            return f"{head} pushed back on the announced {inc} increase and {why}."
        if self.event_type == "increase_held":
            return f"{head} seller held the full {inc} increase with no concession ({self.policy} policy)."
        if self.event_type == "exception_granted":
            offered = self.announced_increase_pct - self.exception_pct
            exp = f"expires {self.expiry_date}" if self.expiry_date else "no expiry"
            return (f"{head} seller granted a {self.exception_pct:.1f}-point exception "
                    f"({offered:.1f}% instead of {inc}), {exp} ({self.policy} policy).")
        if self.event_type == "trade_agreed":
            exp = f", expires {self.expiry_date}" if self.expiry_date else ""
            return f"{head} seller offered a trade ({self.trade_offer}) on the {inc} increase{exp} ({self.policy} policy)."
        if self.event_type == "increase_accepted":
            days = f" after {self.days_to_respond} days" if self.days_to_respond is not None else ""
            return f"{head} accepted a {self.final_increase_pct:.1f}% increase{days} and stayed."
        if self.event_type == "account_lost":
            days = f" after {self.days_to_respond} days" if self.days_to_respond is not None else ""
            return f"{head} left{days} after the seller's response to the {inc} increase."
        raise ValueError(f"unknown event_type {self.event_type!r}")


# ---------------------------------------------------------------------------
# Decision (fixed format from the brief; the agent returns this JSON only)
# ---------------------------------------------------------------------------


@dataclass
class Decision(_Base):
    account_id: str
    action: Action
    increase_pct_offered: float     # announced increase minus exception_pct
    exception_pct: float            # 0.0 for hold
    expiry_date: Optional[str]      # ISO date; null only when action is "hold"
    trade_offer: TradeOffer
    rationale: str                  # short, cites the recalled memories used
    recalled_memories: list[str]
    draft_message: str
    needs_approval: bool


DECISION_KEYS: tuple[str, ...] = tuple(f.name for f in fields(Decision))


def validate_decision(
    data: dict[str, Any],
    announced_increase_pct: float = 8.0,
    approval_limit_pts: float | None = None,
) -> list[str]:
    """Return a list of problems with a decision dict. Empty list means valid.

    Karthik's A3 retry loop can call this on the model's parsed JSON.

    needs_approval must be true exactly when exception_pct is above the approval limit.
    The limit defaults to APPROVAL_LIMIT_PTS in src/simulator/config.py (2.0 points), the
    one value the approval queue also uses. Holds and trades with no exception therefore
    have needs_approval false.
    """
    if approval_limit_pts is None:
        # Imported here: src.simulator imports this module, so a top-level import would loop.
        from src.simulator.config import APPROVAL_LIMIT_PTS

        approval_limit_pts = APPROVAL_LIMIT_PTS
    problems: list[str] = []
    missing = [k for k in DECISION_KEYS if k not in data]
    extra = [k for k in data if k not in DECISION_KEYS]
    if missing:
        problems.append(f"missing keys: {missing}")
    if extra:
        problems.append(f"unexpected keys: {extra}")
    if missing:
        return problems
    if data["action"] not in ACTIONS:
        problems.append(f"action must be one of {ACTIONS}")
    if data["trade_offer"] not in TRADE_OFFERS:
        problems.append(f"trade_offer must be one of {TRADE_OFFERS}")
    for key in ("increase_pct_offered", "exception_pct"):
        if not isinstance(data[key], (int, float)) or isinstance(data[key], bool):
            problems.append(f"{key} must be a number")
    if not problems:
        if data["exception_pct"] < 0 or data["exception_pct"] > announced_increase_pct:
            problems.append("exception_pct must be between 0 and the announced increase")
        if abs(data["increase_pct_offered"] + data["exception_pct"] - announced_increase_pct) > 0.01:
            problems.append("increase_pct_offered + exception_pct must equal the announced increase")
        if data["action"] == "hold" and (data["exception_pct"] != 0 or data["trade_offer"] != "none"):
            problems.append("hold means exception_pct 0 and trade_offer 'none'")
        if data["action"] == "exception" and data["exception_pct"] <= 0:
            problems.append("exception needs exception_pct > 0")
        if data["action"] == "trade" and data["trade_offer"] == "none":
            problems.append("trade needs a trade_offer")
        if data["action"] != "hold" and not data["expiry_date"]:
            problems.append("every exception or trade needs an expiry_date (sunset by default)")
    if not isinstance(data["recalled_memories"], list):
        problems.append("recalled_memories must be a list of strings")
    if not isinstance(data["needs_approval"], bool):
        problems.append("needs_approval must be true or false")
    elif not problems:
        should = data["exception_pct"] > approval_limit_pts
        if data["needs_approval"] != should:
            problems.append(
                f"needs_approval must be {str(should).lower()} when exception_pct is "
                f"{data['exception_pct']} (approval limit {approval_limit_pts} points)"
            )
    return problems


# ---------------------------------------------------------------------------
# Outcome of one account in one wave (simulator output, used by metrics)
# ---------------------------------------------------------------------------


@dataclass
class AccountOutcome(_Base):
    wave: int
    account_id: str
    policy: str
    annual_spend: float
    announced_increase_pct: float
    pushed_back: bool
    action: Optional[Action]        # None when the account did not push back
    exception_pct: float
    trade_offer: TradeOffer
    stayed: bool
    final_increase_pct: float       # 0.0 when the account left


# ---------------------------------------------------------------------------
# Metrics output
# ---------------------------------------------------------------------------


@dataclass
class WaveMetrics(_Base):
    policy: str
    wave: int
    accounts: int                   # accounts that received the increase this wave
    realization_rate: float         # increase collected / increase intended, 0..1
    exception_rate: float           # share of accounts granted an exception, 0..1
    avg_exception_pct: float        # mean points, among accounts granted one (0 if none)
    trade_rate: float               # share of accounts given a trade, 0..1
    accounts_lost: int
    revenue_before: float           # annual spend of these accounts before the wave
    revenue_retained: float         # annual revenue after the wave, from accounts that stayed
    revenue_retained_pct: float     # revenue_retained / revenue_before
    increase_intended: float        # revenue the full announced increase would add
    increase_collected: float       # revenue the increase actually added


@dataclass
class RunMetrics(_Base):
    seed: int
    policy: str
    announced_increase_pct: float
    waves: list[WaveMetrics] = field(default_factory=list)

    @property
    def learning_curve(self) -> list[float]:
        """Realization rate per wave, in wave order."""
        return [w.realization_rate for w in sorted(self.waves, key=lambda w: w.wave)]

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["learning_curve"] = self.learning_curve
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RunMetrics":
        return cls(
            seed=data["seed"],
            policy=data["policy"],
            announced_increase_pct=data["announced_increase_pct"],
            waves=[WaveMetrics.from_dict(w) for w in data["waves"]],
        )


# ---------------------------------------------------------------------------
# Approval record and audit log entry (Samith, B1/B2)
# ---------------------------------------------------------------------------


@dataclass
class ApprovalRecord(_Base):
    approval_id: str                # "APR-W3-A017"
    decision_ref: str               # "W3-A017": wave + account
    account_id: str
    wave: int
    decision: dict[str, Any]        # the Decision as proposed (Decision.to_dict())
    status: ApprovalStatus
    requested_at: str               # ISO datetime
    approver: Optional[str] = None
    decided_at: Optional[str] = None
    comment: str = ""


@dataclass
class AuditLogEntry(_Base):
    entry_id: str                   # "LOG-000001", increasing
    timestamp: str                  # ISO datetime
    actor: AuditActor
    action: AuditAction
    account_id: str
    wave: int
    decision_ref: str
    increase_pct: float             # price change proposed or executed, in percent
    exception_pct: float
    approval_id: Optional[str] = None  # required when action is "executed" and exception_pct > 0
    note: str = ""
