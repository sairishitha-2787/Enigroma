"""Wave runner and baseline policy (task S3).

A wave announces the same increase to every remaining account. Accounts that push
back get a Decision from the policy, then respond. Every step emits an Event in the
K1 format. Accounts that leave are not in later waves.

Waves 1 and 2 run with the baseline policy; their events are what memory retains.
In those waves the baseline holds the full increase on a seeded share of pushbacks
(config.BASELINE_REFUSAL_SHARE), so memory sees how accounts react to a refusal.
In wave 3 the baseline concedes on every pushback, and it and the memory agent handle
the same accounts.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Callable

from src.contracts import Account, AccountOutcome, Decision, Event
from src.simulator import config
from src.simulator.accounts import generate_accounts
from src.simulator.behaviors import pushback_reason, pushes_back, respond

# A policy sees only public account fields and the pushback event, never the planted behavior.
Policy = Callable[[dict[str, Any], Event, int, float], Decision]


def baseline_policy(account: dict[str, Any], pushback: Event, wave: int, announced: float) -> Decision:
    """No memory: concede BASELINE_CONCESSION_PTS to any account that pushes back."""
    pts = config.BASELINE_CONCESSION_PTS
    offered = round(announced - pts, 2)
    next_wave = config.WAVE_DATES.get(wave + 1)
    expiry = next_wave or _add_months(config.WAVE_DATES[wave], 12)
    return Decision(
        account_id=account["account_id"],
        action="exception",
        increase_pct_offered=offered,
        exception_pct=pts,
        expiry_date=expiry,
        trade_offer="none",
        rationale=f"Baseline policy (no memory): concede {pts:.1f} points on any pushback.",
        recalled_memories=[],
        draft_message=(
            f"Thanks for your feedback on the {announced:.1f}% increase. We can apply "
            f"{offered:.1f}% at your renewal instead."
        ),
        needs_approval=pts > config.APPROVAL_LIMIT_PTS,
    )


def baseline_hold(account: dict[str, Any], pushback: Event, wave: int, announced: float) -> Decision:
    """No memory: hold the full increase with no concession (a refusal)."""
    return Decision(
        account_id=account["account_id"],
        action="hold",
        increase_pct_offered=announced,
        exception_pct=0.0,
        expiry_date=None,
        trade_offer="none",
        rationale="Baseline policy (no memory): seeded refusal, holds the full increase.",
        recalled_memories=[],
        draft_message=(
            f"Thanks for your feedback on the {announced:.1f}% increase. We're keeping the "
            f"{announced:.1f}% increase at your renewal."
        ),
        needs_approval=False,
    )


def baseline_refuses(
    seed: int,
    wave: int,
    account_id: str,
    share: float = config.BASELINE_REFUSAL_SHARE,
    waves: tuple[int, ...] = config.BASELINE_REFUSAL_WAVES,
) -> bool:
    """Whether the baseline refuses this account's pushback in this wave.

    Its own random stream (seed, wave, account), so it never shifts the customer randomness.
    """
    if wave not in waves or share <= 0:
        return False
    return random.Random(f"{seed}-{wave}-{account_id}-refusal").random() < share


def make_baseline_policy(
    seed: int = config.DEFAULT_SEED,
    refusal_share: float = config.BASELINE_REFUSAL_SHARE,
    refusal_waves: tuple[int, ...] = config.BASELINE_REFUSAL_WAVES,
) -> Policy:
    """The baseline used by run_simulation: refuses a seeded share of pushbacks in
    refusal_waves and concedes BASELINE_CONCESSION_PTS on every other pushback."""

    def policy(account: dict[str, Any], pushback: Event, wave: int, announced: float) -> Decision:
        if baseline_refuses(seed, wave, account["account_id"], refusal_share, refusal_waves):
            return baseline_hold(account, pushback, wave, announced)
        return baseline_policy(account, pushback, wave, announced)

    return policy


def _add_months(iso: str, months: int) -> str:
    y, m, d = (int(x) for x in iso.split("-"))
    m += months
    y += (m - 1) // 12
    m = (m - 1) % 12 + 1
    return f"{y:04d}-{m:02d}-{min(d, 28):02d}"


@dataclass
class WaveResult:
    wave: int
    policy: str
    events: list[Event] = field(default_factory=list)
    decisions: list[Decision] = field(default_factory=list)
    outcomes: list[AccountOutcome] = field(default_factory=list)


def _account_rng(seed: int, wave: int, account_id: str) -> random.Random:
    # Per-account stream, so two policies in the same wave see the same customer randomness.
    return random.Random(f"{seed}-{wave}-{account_id}")


def run_wave(
    accounts: list[Account],
    wave: int,
    policy: Policy | None = None,
    policy_name: str = "baseline",
    seed: int = config.DEFAULT_SEED,
    announced: float = config.ANNOUNCED_INCREASE_PCT,
) -> WaveResult:
    if policy is None:
        policy = make_baseline_policy(seed)
    result = WaveResult(wave=wave, policy=policy_name)
    day = config.WAVE_DATES.get(wave, _add_months(config.WAVE_DATES[1], 12 * (wave - 1)))

    for acc in accounts:
        rng = _account_rng(seed, wave, acc.account_id)
        seq = 0

        def emit(**kw: Any) -> Event:
            nonlocal seq
            seq += 1
            ev = Event(
                event_id=f"W{wave}-{acc.account_id}-{seq:02d}",
                wave=wave,
                date=day,
                account_id=acc.account_id,
                announced_increase_pct=announced,
                policy=policy_name,
                **kw,
            )
            result.events.append(ev)
            return ev

        decision: Decision | None = None
        if pushes_back(acc):
            pb = emit(event_type="pushback", reason=pushback_reason(acc, rng))
            decision = policy(acc.public_dict(), pb, wave, announced)
            result.decisions.append(decision)
            if decision.action == "hold":
                emit(event_type="increase_held")
            elif decision.action == "exception":
                emit(event_type="exception_granted", exception_pct=decision.exception_pct,
                     expiry_date=decision.expiry_date)
            else:
                emit(event_type="trade_agreed", exception_pct=decision.exception_pct,
                     trade_offer=decision.trade_offer, expiry_date=decision.expiry_date)

        resp = respond(acc, decision, announced, rng)
        if resp.stayed:
            emit(event_type="increase_accepted", final_increase_pct=resp.final_increase_pct,
                 days_to_respond=resp.days_to_respond)
        else:
            emit(event_type="account_lost", days_to_respond=resp.days_to_respond)

        result.outcomes.append(
            AccountOutcome(
                wave=wave,
                account_id=acc.account_id,
                policy=policy_name,
                annual_spend=acc.annual_spend,
                announced_increase_pct=announced,
                pushed_back=decision is not None,
                action=decision.action if decision else None,
                exception_pct=decision.exception_pct if decision else 0.0,
                trade_offer=decision.trade_offer if decision else "none",
                stayed=resp.stayed,
                final_increase_pct=resp.final_increase_pct if resp.stayed else 0.0,
            )
        )
    return result


@dataclass
class SimulationRun:
    seed: int
    accounts: list[Account]
    waves: list[WaveResult]

    @property
    def events(self) -> list[Event]:
        return [e for w in self.waves for e in w.events]

    def memory_events(self, waves: tuple[int, ...] = (1, 2)) -> list[Event]:
        """The events memory retains: waves 1 and 2 by default."""
        return [e for w in self.waves if w.wave in waves for e in w.events]


def run_simulation(
    seed: int = config.DEFAULT_SEED,
    waves: tuple[int, ...] = (1, 2, 3),
    policies: dict[int, tuple[str, Policy]] | None = None,
    announced: float = config.ANNOUNCED_INCREASE_PCT,
) -> SimulationRun:
    """Run waves in order. policies maps wave -> (name, policy); baseline by default.

    Each account's starting spend stays the same across waves so every wave measures
    the same announced increase on the same base (open default, see docs/DEFAULTS.md).
    """
    policies = policies or {}
    baseline = make_baseline_policy(seed)
    accounts = generate_accounts(seed)
    remaining = list(accounts)
    results: list[WaveResult] = []
    for w in waves:
        name, pol = policies.get(w, ("baseline", baseline))
        res = run_wave(remaining, w, pol, name, seed, announced)
        results.append(res)
        lost = {o.account_id for o in res.outcomes if not o.stayed}
        remaining = [a for a in remaining if a.account_id not in lost]
    return SimulationRun(seed=seed, accounts=accounts, waves=results)


def wave3_accounts(seed: int = config.DEFAULT_SEED) -> list[Account]:
    """Accounts still present after baseline waves 1 and 2: the wave 3 comparison set."""
    run = run_simulation(seed, waves=(1, 2))
    lost = {o.account_id for w in run.waves for o in w.outcomes if not o.stayed}
    return [a for a in run.accounts if a.account_id not in lost]
