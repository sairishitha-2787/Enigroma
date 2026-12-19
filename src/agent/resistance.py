"""Qualitative resistance advice from an account's last increase (task A4, owner: Karthik).

Uses the M4 account profile (account_profile / profile_from_memories) to summarize
the most recent relevant increase and provide qualitative negotiation guidance.
Never outputs churn probabilities, churn scores, or claims that an account will leave.
"""

from __future__ import annotations

import re

from src.memory.hindsight_memory import profile_from_memories

_STEP_RE = re.compile(r"^Wave\s+(\d+):\s*(.+)$")


def _latest_wave_step(profile_text: str) -> tuple[int | None, str]:
    """Extract the highest-numbered 'Wave N: ...' step from the M4 profile."""
    for line in profile_text.splitlines():
        if line.startswith("What it did after each:"):
            body = line.split(":", 1)[1].strip()
            if not body or body.lower() == "none":
                return None, ""
            valid_steps: list[tuple[int, str]] = []
            for part in body.split(";"):
                cleaned = part.strip()
                if not cleaned:
                    continue
                m = _STEP_RE.match(cleaned)
                if m and m.group(2).strip():
                    valid_steps.append((int(m.group(1)), m.group(2).strip()))
            if not valid_steps:
                return None, ""
            return max(valid_steps, key=lambda item: item[0])
    return None, ""


def _wave_has_trade(wave_num: int | None, step: str, profile_text: str) -> bool:
    if "trade (" in step.lower():
        return True
    if wave_num is None:
        return False
    for line in profile_text.splitlines():
        if line.startswith("Trades:"):
            body = line.split(":", 1)[1].strip()
            if not body or body.lower() == "none":
                return False
            for part in body.split(";"):
                m = _STEP_RE.match(part.strip())
                if m and int(m.group(1)) == wave_num and m.group(2).strip():
                    return True
    return False


def _guidance_from_step(
    step: str,
    profile_text: str,
    wave_num: int | None = None,
) -> list[str]:
    """Generate qualitative negotiation guidance from observed resistance patterns."""
    lower = step.lower()
    guidance: list[str] = []

    if "budget cannot absorb" in lower or "budget_cannot_absorb" in lower:
        guidance.append(
            "Previous pushback cited budget constraints; consider a phased increase, "
            "prepayment/longer-term trade, or a small time-limited exception if needed."
        )
    elif "evaluating competitors" in lower or "evaluating_competitors" in lower:
        guidance.append(
            "Previous pushback cited competitor evaluation; emphasize product value or "
            "bundled-service trades before offering a targeted, time-bound exception."
        )
    elif "value" in lower:
        guidance.append(
            "Previous pushback asked for value evidence; lead with concrete value "
            "delivered and consider a bundled-service trade before any price exception."
        )
    elif "threatened to leave" in lower or "threatened_to_leave" in lower:
        guidance.append(
            "Previous pushback used strong exit language; weigh whether prior firmness "
            "held the account or whether a structured trade or sunset exception was needed."
        )

    has_exception = "point exception" in lower
    has_trade = _wave_has_trade(wave_num, step, profile_text)
    accepted = "accepted" in lower

    if "refused -> accepted" in lower:
        guidance.append(
            "The account previously accepted the full increase after a refusal, "
            "supporting a firmer stance or minimal concession."
        )
    elif has_exception and has_trade and accepted:
        guidance.append(
            "The account previously accepted after both a time-limited exception and "
            "a non-price trade; consider whether a trade alone or a smaller sunset "
            "exception can address the current pushback."
        )
    elif has_exception and accepted:
        guidance.append(
            "The account previously accepted after a time-limited exception; avoid "
            "repeating automatic exceptions that turn into a permanent discount."
        )
    elif has_trade and accepted:
        guidance.append(
            "A non-price trade previously resolved the pushback while preserving the "
            "headline increase; prioritize a similar trade structure."
        )
    elif "-> left" in lower:
        guidance.append(
            "The prior sequence ended with the account leaving; review whether a "
            "different trade or time-bound concession is warranted for this pushback."
        )

    if not guidance and "none" not in profile_text.lower():
        guidance.append(
            "Use the observed response pattern above to choose the smallest concession "
            "or trade that addresses the current pushback."
        )
    return guidance


def build_resistance_advice(
    account_id: str,
    memories: list[str],
    profile_text: str | None = None,
) -> str:
    """Build qualitative resistance advice grounded in the account's M4 profile."""
    resolved_profile = (
        profile_text
        if profile_text is not None
        else profile_from_memories(account_id, memories)
    )
    if not memories and resolved_profile.startswith("No retained history"):
        return (
            f"Resistance advice for {account_id}: Insufficient history for "
            "account-specific resistance advice (no previous increase events recalled)."
        )

    wave_num, latest_step = _latest_wave_step(resolved_profile)
    if not latest_step:
        return (
            f"Resistance advice for {account_id}: Insufficient history for "
            "account-specific resistance advice."
        )

    wave_label = f"Wave {wave_num}" if wave_num is not None else "Most recent increase"
    guidance = _guidance_from_step(latest_step, resolved_profile, wave_num=wave_num)
    lines = [
        f"Resistance advice for {account_id} (qualitative, grounded in prior history):",
        f"- Most recent relevant increase ({wave_label}): {latest_step}.",
    ]
    for item in guidance:
        lines.append(f"- Guidance: {item}")
    lines.append(f"- M4 profile summary:\n{resolved_profile}")
    return "\n".join(lines)
