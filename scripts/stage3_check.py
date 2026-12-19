"""Stage 3 check (task A5, owner: Karthik): verify that for a pushback event,
the A1-A3 agent pipeline returns valid Decision JSON citing recalled memories.

    python scripts/stage3_check.py

Uses local memory and a deterministic fake LLM client (no external API calls).
Exit code 0 means all checks passed.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agent.loop import make_memory_agent_policy  # noqa: E402
from src.agent.schema import parse_decision  # noqa: E402
from src.contracts import DECISION_KEYS, Account, Decision, Event, validate_decision  # noqa: E402
from src.memory import hindsight_memory  # noqa: E402


STAGE3_BANK = "stage3-check"


def run_stage3_check() -> tuple[bool, list[tuple[str, bool, str]]]:
    """Run all Stage 3 agent checks deterministically and return (passed, results)."""
    os.environ["MEMORY_BACKEND"] = "local"

    account = Account(
        account_id="A017",
        segment="Mid-market",
        annual_spend=120_000.0,
        starting_discount_pct=5.0,
        tenure_years=4,
        contract_end_date="2027-06-30",
        support_tickets_12m=3,
        planted_behavior="bluffer",
    )
    pushback = Event(
        event_id="W3-A017-01",
        wave=3,
        date="2027-01-15",
        account_id="A017",
        event_type="pushback",
        announced_increase_pct=8.0,
        reason="budget_cannot_absorb",
    )
    target_memory = Event(
        event_id="W2-A017-01",
        wave=2,
        date="2026-01-15",
        account_id="A017",
        event_type="increase_held",
        announced_increase_pct=8.0,
    )
    other_memory = Event(
        event_id="W2-A099-01",
        wave=2,
        date="2026-01-15",
        account_id="A099",
        event_type="increase_held",
        announced_increase_pct=8.0,
    )
    hindsight_memory.retain_events([target_memory, other_memory], bank=STAGE3_BANK)
    expected_memory_text = target_memory.to_retain_text()

    calls: list[list[dict[str, str]]] = []

    def fake_llm(messages: list[dict[str, str]]) -> str:
        calls.append(messages)
        if len(calls) == 1:
            return "not valid json"
        return json.dumps(
            {
                "account_id": "A017",
                "action": "trade",
                "increase_pct_offered": 8.0,
                "exception_pct": 0.0,
                "expiry_date": "2027-07-15",
                "trade_offer": "phased increase",
                "rationale": "Offered a phased increase because [M1] shows the account previously accepted after a hold.",
                "recalled_memories": [expected_memory_text],
                "draft_message": "We can offer a phased increase through 2027-07-15, after which standard pricing applies.",
                "needs_approval": False,
            }
        )

    policy = make_memory_agent_policy(client=fake_llm, bank=STAGE3_BANK, max_retries=2)
    decision = policy(account.public_dict(), pushback, wave=3, announced_pct=8.0)

    serialized = json.dumps(decision.to_dict())
    parsed_dict, parse_problems = parse_decision(
        serialized,
        announced_increase_pct=8.0,
        account_id="A017",
    )
    contract_problems = validate_decision(decision.to_dict(), announced_increase_pct=8.0)

    all_prompt_text = "\n".join(m["content"] for call in calls for m in call)
    user_prompt = calls[0][1]["content"] if calls else ""
    output_lower = serialized.lower()
    no_churn = (
        "churn probability" not in output_lower
        and "churn score" not in output_lower
        and "will leave" not in output_lower
        and not re.search(r"\b\d+%\s*(chance|probability|likelihood)\b", output_lower)
    )

    checks: list[tuple[str, bool, str]] = [
        ("Pushback event matches account", pushback.account_id == account.account_id, ""),
        ("Recalled memories included in prompt", expected_memory_text in user_prompt, ""),
        ("Output is Decision and valid JSON", isinstance(decision, Decision) and parsed_dict is not None, ""),
        ("Exact fixed Decision contract keys", tuple(decision.to_dict().keys()) == DECISION_KEYS, ""),
        ("Contract and parser validation pass", not contract_problems and not parse_problems, ""),
        ("Rationale cites [M1]", "[M1]" in decision.rationale, ""),
        ("recalled_memories has exact memory text", decision.recalled_memories == [expected_memory_text], ""),
        ("No memory from another account included", "A099" not in all_prompt_text and "A099" not in serialized, ""),
        ("planted_behavior not exposed to agent", "planted_behavior" not in all_prompt_text and account.planted_behavior not in all_prompt_text, ""),
        ("No churn predictions or probabilities", no_churn, ""),
        ("A3 retry triggered on invalid JSON", len(calls) == 2, f"calls={len(calls)}"),
    ]
    all_passed = all(ok for _, ok, _ in checks)
    return all_passed, checks


def main() -> int:
    all_passed, checks = run_stage3_check()
    for name, ok, detail in checks:
        label = "PASS" if ok else "FAIL"
        suffix = f" ({detail})" if detail else ""
        print(f"  [{label}] {name}{suffix}")
    print(f"Stage 3 check: {'PASS' if all_passed else 'FAIL'}")
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
