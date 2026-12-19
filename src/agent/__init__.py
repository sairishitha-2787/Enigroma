"""Agent (tasks A1 to A5, owner: Karthik).

Contract: an agent is a Policy (see src/simulator/waves.py):
    policy(account_public_dict, pushback_event, wave, announced_pct) -> Decision
Return the Decision format in src/contracts.py and check it with validate_decision().

Modules:
- A1: decision prompt template (prompts.py) and JSON schema / reply parser (schema.py).
- A2/A3: memory-backed agent loop and bounded retry/validation loop (loop.py).
- A4: qualitative resistance advice from the account's last increase (resistance.py).
"""

from src.agent.loop import LLMClient, make_memory_agent_policy, memory_agent_policy
from src.agent.prompts import DecisionPrompt, build_decision_prompt, build_retry_prompt
from src.agent.resistance import build_resistance_advice
from src.agent.schema import DECISION_JSON_SCHEMA, check_decision, parse_decision

__all__ = [
    "DECISION_JSON_SCHEMA",
    "DecisionPrompt",
    "LLMClient",
    "build_decision_prompt",
    "build_resistance_advice",
    "build_retry_prompt",
    "check_decision",
    "make_memory_agent_policy",
    "memory_agent_policy",
    "parse_decision",
]
