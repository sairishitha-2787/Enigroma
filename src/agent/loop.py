"""Agent loop (task A2, owner: Karthik).

Connects M2 memory recall, A1 prompt building/parsing, and the K4 LLM endpoint
into a simulator-compatible Policy:
    policy(account_public, pushback, wave, announced_pct) -> Decision

No retries or fallbacks here (those belong to A3).
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from src.agent.prompts import build_decision_prompt, build_retry_prompt
from src.agent.resistance import build_resistance_advice
from src.agent.schema import parse_decision
from src.contracts import Decision, Event
from src.memory.hindsight_memory import account_profile, recall_account
from src.simulator.waves import Policy

ENV_LLM_BASE_URL = "LLM_BASE_URL"
ENV_LLM_API_KEY = "LLM_API_KEY"
ENV_LLM_MODEL = "LLM_MODEL"
DEFAULT_MAX_RETRIES = 2


class LLMClient(Protocol):
    """Callable that sends chat messages to an LLM and returns the reply text."""

    def __call__(self, messages: list[dict[str, str]]) -> str: ...


def _load_dotenv() -> None:
    """Load .env from repo root into os.environ without overriding existing vars."""
    env_path = Path(__file__).resolve().parent.parent.parent / ".env"
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


@dataclass(frozen=True)
class LLMConfig:
    base_url: str
    api_key: str
    model: str

    @classmethod
    def from_env(cls) -> "LLMConfig":
        _load_dotenv()
        base_url = os.environ.get(ENV_LLM_BASE_URL, "").strip()
        api_key = os.environ.get(ENV_LLM_API_KEY, "").strip()
        model = os.environ.get(ENV_LLM_MODEL, "").strip()
        missing = [
            name
            for name, val in (
                (ENV_LLM_BASE_URL, base_url),
                (ENV_LLM_API_KEY, api_key),
                (ENV_LLM_MODEL, model),
            )
            if not val
        ]
        if missing:
            raise ValueError(
                f"Missing required LLM configuration: {', '.join(missing)}"
            )
        return cls(base_url=base_url, api_key=api_key, model=model)


RATE_LIMIT_RETRIES = 5
RATE_LIMIT_DEFAULT_WAIT = 20.0
RATE_LIMIT_PAD = 3.0
_sleep = time.sleep  # patched in tests


def _error_text(exc: urllib.error.HTTPError) -> str:
    try:
        return exc.read().decode("utf-8", "replace")
    except Exception:
        return ""


def _rate_limit_wait(headers: Any, body_text: str) -> float:
    """Seconds to wait after a 429: retry-after header, else 'try again in Xs', else default; plus pad."""
    value = headers.get("retry-after") if headers is not None else None
    if value:
        try:
            return float(value) + RATE_LIMIT_PAD
        except ValueError:
            pass
    m = re.search(r"try again in\s+(?:(\d+)m)?\s*([\d.]+)\s*(ms|s)\b", body_text, re.IGNORECASE)
    if m:
        secs = float(m.group(2)) / (1000 if m.group(3).lower() == "ms" else 1)
        return int(m.group(1) or 0) * 60 + secs + RATE_LIMIT_PAD
    return RATE_LIMIT_DEFAULT_WAIT + RATE_LIMIT_PAD


def call_llm(
    messages: list[dict[str, str]],
    config: LLMConfig | None = None,
    timeout: float = 30.0,
) -> str:
    """Call an OpenAI-compatible chat completions endpoint using standard library."""
    cfg = config or LLMConfig.from_env()
    url = f"{cfg.base_url.rstrip('/')}/chat/completions"
    payload = json.dumps(
        {
            "model": cfg.model,
            "messages": messages,
            "temperature": 0,
            "response_format": {"type": "json_object"},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Authorization": f"Bearer {cfg.api_key}",
            "Content-Type": "application/json",
            # Groq's Cloudflare front end returns 403 (error 1010) for the default Python-urllib agent.
            "User-Agent": "enigroma-eval/1.0",
        },
        method="POST",
    )
    attempt = 0
    while True:
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as exc:
            if exc.code != 429:
                raise RuntimeError(f"LLM request failed with HTTP {exc.code}") from None
            text = _error_text(exc)
            if "tokens per day" in text.lower() or "(tpd)" in text.lower():
                raise RuntimeError("LLM request failed with HTTP 429 (tokens per day limit)") from None
            attempt += 1
            if attempt > RATE_LIMIT_RETRIES:
                raise RuntimeError(
                    f"LLM request failed with HTTP 429 after {RATE_LIMIT_RETRIES} retries"
                ) from None
            wait = _rate_limit_wait(exc.headers, text)
            print(
                f"rate limited, waiting {wait:g}s (attempt {attempt}/{RATE_LIMIT_RETRIES})",
                file=sys.stderr,
                flush=True,
            )
            _sleep(wait)
        except urllib.error.URLError as exc:
            raise RuntimeError(f"LLM request failed: {exc.reason}") from None

    try:
        content = body["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("LLM response missing choices[0].message.content") from exc
    if not isinstance(content, str):
        raise RuntimeError("LLM response content must be a string")
    return content


def make_memory_agent_policy(
    client: LLMClient | None = None,
    bank: str | None = None,
    recall_limit: int = 10,
    max_retries: int = DEFAULT_MAX_RETRIES,
) -> Policy:
    """Build a simulator-compatible Policy backed by memory recall and an LLM."""
    if max_retries < 0:
        raise ValueError("max_retries must be >= 0")

    def policy(
        account_public: dict[str, Any],
        pushback: Event,
        wave: int,
        announced_pct: float,
    ) -> Decision:
        if "planted_behavior" in account_public:
            raise ValueError(
                "pass Account.public_dict(): the agent must not see planted_behavior"
            )
        memories = recall_account(
            account_public["account_id"],
            limit=recall_limit,
            bank=bank,
        )
        profile_text = account_profile(account_public["account_id"], bank=bank)
        resistance_advice = build_resistance_advice(
            account_public["account_id"],
            memories,
            profile_text=profile_text,
        )
        prompt = build_decision_prompt(
            account_public,
            pushback,
            memories,
            wave=wave,
            announced_pct=announced_pct,
        )
        prompt.user = f"{prompt.user.rstrip()}\n\n{resistance_advice}\n"
        llm = client or call_llm
        messages = prompt.messages()
        problems: list[str] = []
        total_attempts = max_retries + 1
        for attempt in range(total_attempts):
            raw_reply = llm(messages)
            data, problems = parse_decision(
                raw_reply,
                announced_increase_pct=announced_pct,
                approval_limit_pts=prompt.approval_limit_pts,
                account_id=prompt.account_id,
            )
            if not problems and data is not None:
                return Decision.from_dict(data)
            if attempt < max_retries:
                messages = [
                    {"role": "system", "content": prompt.system},
                    {"role": "user", "content": prompt.user},
                    {"role": "assistant", "content": raw_reply},
                    {"role": "user", "content": build_retry_prompt(raw_reply, problems)},
                ]
        raise ValueError(
            f"Invalid decision for {prompt.account_id} after {total_attempts} attempts: {problems}"
        )

    return policy


def memory_agent_policy(
    account_public: dict[str, Any],
    pushback: Event,
    wave: int,
    announced_pct: float,
) -> Decision:
    """Default A2 agent policy using configured memory backend and LLM."""
    return make_memory_agent_policy()(account_public, pushback, wave, announced_pct)
