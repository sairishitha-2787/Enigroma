"""Hindsight memory wrapper (task M2, owner: Vedha).

Provides a backend-agnostic memory API over Hindsight (`HindsightBackend`) and
an in-memory fallback (`LocalBackend`, clearly labeled "local fallback, not Hindsight")
for offline tests and development.
"""

from __future__ import annotations

import importlib.util
import os
import re
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from src.contracts import Event

ENV_API_KEY = "HINDSIGHT_API_KEY"
ENV_BASE_URL = "HINDSIGHT_BASE_URL"
ENV_BANK_ID = "HINDSIGHT_BANK_ID"
ENV_BACKEND = "MEMORY_BACKEND"

_DEFAULT_CONTEXT = "price increase wave history"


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


_load_dotenv()


def bank_id() -> str:
    """The memory bank for the demo, from HINDSIGHT_BANK_ID."""
    return os.environ.get(ENV_BANK_ID, "").strip()


class MemoryBackend(Protocol):
    """Interface for memory storage backends."""

    name: str

    def retain(self, event: Event, bank: str) -> None: ...

    def recall(self, account_id: str, query: str, limit: int, bank: str) -> list[str]: ...

    def reflect(self, wave: int, account_ids: list[str] | None, bank: str) -> str: ...


@dataclass
class _StoredEvent:
    event: Event
    text: str
    seq: int


class LocalBackend:
    """In-memory store for tests and offline development.

    local fallback, not Hindsight.
    """

    name = "local fallback, not Hindsight"

    def __init__(self) -> None:
        self._by_id: dict[str, _StoredEvent] = {}
        self._seq = 0

    def clear_bank(self) -> None:
        """Test helper: clear all in-memory events (LocalBackend only)."""
        self._by_id.clear()
        self._seq = 0

    def retain(self, event: Event, bank: str) -> None:
        self._seq += 1
        self._by_id[event.event_id] = _StoredEvent(
            event=event,
            text=event.to_retain_text(),
            seq=self._seq,
        )

    def recall(self, account_id: str, query: str, limit: int, bank: str) -> list[str]:
        if limit <= 0:
            return []
        query_tokens = set(re.findall(r"[a-z0-9_]+", query.lower()))
        matches = [
            item for item in self._by_id.values() if item.event.account_id == account_id
        ]
        if not matches:
            return []

        def _score(item: _StoredEvent) -> tuple[int, int]:
            text_tokens = set(re.findall(r"[a-z0-9_]+", item.text.lower()))
            overlap = len(query_tokens & text_tokens)
            return (overlap, item.seq)

        matches.sort(key=_score, reverse=True)
        seen: set[str] = set()
        out: list[str] = []
        for item in matches:
            if item.text not in seen:
                seen.add(item.text)
                out.append(item.text)
                if len(out) >= limit:
                    break
        return out

    def reflect(self, wave: int, account_ids: list[str] | None, bank: str) -> str:
        items = [
            item.event
            for item in self._by_id.values()
            if item.event.wave == wave
            and (account_ids is None or item.event.account_id in account_ids)
        ]
        if not items:
            return f"Local fallback, not Hindsight: no events recorded for wave {wave}."

        by_acc: dict[str, list[Event]] = {}
        for ev in items:
            by_acc.setdefault(ev.account_id, []).append(ev)

        stats: dict[str, dict[str, dict[str, Any]]] = {}
        for acc_evs in by_acc.values():
            pb = next((e for e in acc_evs if e.event_type == "pushback"), None)
            if pb is None:
                continue
            reason = pb.reason or "unknown"
            bucket = stats.setdefault(
                reason,
                {
                    "refused": {"stayed": 0, "left": 0, "days": []},
                    "conceded": {"stayed": 0, "left": 0, "days": []},
                },
            )
            is_refused = any(e.event_type == "increase_held" for e in acc_evs)
            group = bucket["refused"] if is_refused else bucket["conceded"]
            outcome_ev = next(
                (e for e in acc_evs if e.event_type in ("increase_accepted", "account_lost")),
                None,
            )
            if outcome_ev is not None:
                if outcome_ev.event_type == "increase_accepted":
                    group["stayed"] += 1
                else:
                    group["left"] += 1
                if outcome_ev.days_to_respond is not None:
                    group["days"].append(outcome_ev.days_to_respond)

        def _fmt_group(g: dict[str, Any]) -> str:
            total = g["stayed"] + g["left"]
            avg = f"{sum(g['days']) / len(g['days']):.1f}d" if g["days"] else "n/a"
            return f"{total} (stayed={g['stayed']}, left={g['left']}, avg_days={avg})"

        parts = [
            f"Local fallback, not Hindsight: wave {wave} summary across {len(by_acc)} account(s) and {len(items)} event(s)."
        ]
        for reason in sorted(stats):
            r = stats[reason]
            parts.append(
                f"Reason {reason}: refused={_fmt_group(r['refused'])}; conceded={_fmt_group(r['conceded'])}."
            )
        return " ".join(parts)


class HindsightBackend:
    """Hindsight-backed memory store using hindsight-client (lazy import)."""

    name = "hindsight"

    def __init__(self, client: Any | None = None) -> None:
        self._client = client

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        try:
            from hindsight_client import Hindsight
        except ImportError as exc:
            raise RuntimeError(
                "hindsight-client is not installed. Install it or set MEMORY_BACKEND=local."
            ) from exc

        base_url = os.environ.get(ENV_BASE_URL, "").strip()
        api_key = os.environ.get(ENV_API_KEY, "").strip() or None
        if not base_url:
            raise ValueError(
                f"{ENV_BASE_URL} must be set when using HindsightBackend."
            )
        self._client = Hindsight(base_url=base_url, api_key=api_key)
        return self._client

    @staticmethod
    def _require_bank(bank: str) -> str:
        if not bank:
            raise ValueError(
                f"{ENV_BANK_ID} must be set (or pass bank=...) when using HindsightBackend."
            )
        return bank

    def retain(self, event: Event, bank: str) -> None:
        resolved_bank = self._require_bank(bank)
        client = self._get_client()
        client.retain(
            bank_id=resolved_bank,
            content=event.to_retain_text(),
            timestamp=event.date,
            context=_DEFAULT_CONTEXT,
            document_id=event.event_id,
            tags=[f"account:{event.account_id}", f"wave:{event.wave}"],
        )

    def recall(self, account_id: str, query: str, limit: int, bank: str) -> list[str]:
        if limit <= 0:
            return []
        resolved_bank = self._require_bank(bank)
        client = self._get_client()
        account_tag = f"account:{account_id}"
        response = _call_with_retry(
            lambda: client.recall(
                bank_id=resolved_bank,
                query=query,
                tags=[account_tag],
                tags_match="any",
                include_chunks=True,
            ),
            label=f"recall({account_id})",
        )
        results = getattr(response, "results", None) or []
        chunks = getattr(response, "chunks", None) or {}
        seen: set[str] = set()
        out: list[str] = []
        for item in results:
            chunk_id = getattr(item, "chunk_id", None)
            chunk_obj = chunks.get(chunk_id) if isinstance(chunks, dict) and chunk_id else None
            text = getattr(chunk_obj, "text", None) or getattr(item, "text", None)
            if not text:
                continue
            tags = getattr(item, "tags", None) or []
            if account_id not in text and account_tag not in tags:
                continue
            if text not in seen:
                seen.add(text)
                out.append(text)
                if len(out) >= limit:
                    break
        return out

    def reflect(self, wave: int, account_ids: list[str] | None, bank: str) -> str:
        resolved_bank = self._require_bank(bank)
        client = self._get_client()
        query = (
            f"What did wave {wave} teach about how accounts negotiate? "
            "For accounts the seller refused (held the full increase with no concession), "
            "report whether they stayed or left, grouped by pushback reason and by how many "
            "days they took to respond, and compare that with accounts that received a concession."
        )
        kwargs: dict[str, Any] = {
            "bank_id": resolved_bank,
            "query": query,
            "budget": "low",
            "max_tokens": 256,
            "exclude_mental_models": True,
        }
        if account_ids:
            kwargs["tags"] = [f"account:{aid}" for aid in account_ids]
            kwargs["tags_match"] = "any"
        try:
            response = _call_with_retry(
                lambda: client.reflect(**kwargs),
                label=f"reflect(wave={wave})",
            )
        except Exception as exc:
            raise RuntimeError(f"Hindsight reflect failed for wave {wave}: {exc}") from exc

        text = getattr(response, "text", None)
        if not text:
            raise RuntimeError(f"Hindsight reflect returned empty text for wave {wave}.")
        return text


_local_backend = LocalBackend()
_hindsight_backend: HindsightBackend | None = None
_events_retained_this_process = 0


def _hindsight_package_available() -> bool:
    return importlib.util.find_spec("hindsight_client") is not None


def _resolve_backend_name() -> str:
    explicit = os.environ.get(ENV_BACKEND, "").strip().lower()
    if explicit in ("hindsight", "local"):
        return explicit
    has_creds = bool(
        os.environ.get(ENV_API_KEY, "").strip()
        or os.environ.get(ENV_BASE_URL, "").strip()
    )
    if has_creds and _hindsight_package_available():
        return "hindsight"
    return "local"


def _get_backend() -> MemoryBackend:
    global _hindsight_backend
    if _resolve_backend_name() == "hindsight":
        if _hindsight_backend is None:
            _hindsight_backend = HindsightBackend()
        return _hindsight_backend
    return _local_backend


def memory_status() -> dict[str, Any]:
    """Return current memory backend status without exposing secrets."""
    backend_name = _resolve_backend_name()
    current_bank = bank_id()
    if backend_name == "hindsight":
        configured = bool(
            current_bank
            and os.environ.get(ENV_BASE_URL, "").strip()
            and _hindsight_package_available()
        )
        label = HindsightBackend.name
    else:
        configured = True
        label = LocalBackend.name
    return {
        "backend": label,
        "bank_id": current_bank,
        "configured": configured,
        "events_retained_this_process": _events_retained_this_process,
    }


def retain_event(event: Event, bank: str | None = None) -> None:
    """Store one event in memory as one line of plain text (event.to_retain_text())."""
    global _events_retained_this_process
    resolved_bank = bank if bank is not None else bank_id()
    _get_backend().retain(event, resolved_bank)
    _events_retained_this_process += 1


def _http_status_code(exc: Exception) -> int | None:
    """Extract HTTP status code from an exception if present."""
    for attr in ("status", "status_code", "code"):
        val = getattr(exc, attr, None)
        if isinstance(val, int):
            return val
    return None


def _is_transient_error(exc: Exception) -> bool:
    """Retry only transient failures: network/timeout errors, HTTP 429, and 5xx."""
    status = _http_status_code(exc)
    if status is not None:
        return status == 429 or 500 <= status < 600
    if isinstance(exc, (TimeoutError, ConnectionError, OSError)):
        return True
    name = type(exc).__name__.lower()
    return any(tok in name for tok in ("timeout", "connection", "network", "clienterror"))


def _error_text(exc: Exception) -> str:
    body = getattr(exc, "body", "") or ""
    return f"{exc} {body}".lower()


def _is_rate_limit_error(exc: Exception) -> bool:
    if _http_status_code(exc) == 429:
        return True
    txt = _error_text(exc)
    return any(
        tok in txt
        for tok in ("429", "rate limit", "rate_limit", "tokens per minute", "try again in")
    )


def _retry_after_seconds(exc: Exception) -> float | None:
    """Extract Retry-After or 'try again in Xs' (+2s) from an exception."""
    headers = getattr(exc, "headers", None) or getattr(exc, "http_resp", None)
    if headers is not None and hasattr(headers, "get"):
        val = headers.get("Retry-After") or headers.get("retry-after")
        if val is not None:
            try:
                return max(0.0, float(val))
            except (TypeError, ValueError):
                pass
    m = re.search(r"try again in ([\d.]+)\s*s", _error_text(exc))
    if m:
        return max(0.0, float(m.group(1))) + 2.0
    return None


def _retain_delay_seconds() -> float:
    raw = os.environ.get("MEMORY_RETAIN_DELAY_SECONDS")
    if raw is not None and raw.strip() != "":
        try:
            return max(0.0, float(raw.strip()))
        except ValueError:
            return 0.0
    if _resolve_backend_name() == "hindsight":
        base_url = os.environ.get(ENV_BASE_URL, "").lower()
        if "localhost" in base_url or "127.0.0.1" in base_url:
            return 30.0
    return 0.0


def _call_with_retry(fn: Any, label: str) -> Any:
    """Call fn() with 429/rate-limit wait-and-retry (max 6) and fail-fast on 4xx."""
    attempt = 0
    while True:
        try:
            return fn()
        except ValueError:
            raise
        except Exception as exc:
            status = _http_status_code(exc)
            if _is_rate_limit_error(exc):
                if attempt >= 6:
                    detail = f"HTTP {status}" if status is not None else type(exc).__name__
                    raise RuntimeError(
                        f"{label} failed after {attempt + 1} attempts ({detail})."
                    ) from exc
                wait_s = _retry_after_seconds(exc)
                if wait_s is None:
                    wait_s = 2.0 * (2**attempt)
                time.sleep(wait_s)
                attempt += 1
                continue
            if status is not None and 400 <= status < 500:
                raise RuntimeError(
                    f"{label} failed with HTTP {status} (non-retryable)."
                ) from exc
            if not _is_transient_error(exc):
                raise RuntimeError(f"{label} failed: {type(exc).__name__}") from exc
            if attempt >= 2:
                detail = f"HTTP {status}" if status is not None else type(exc).__name__
                raise RuntimeError(
                    f"{label} failed after {attempt + 1} attempts ({detail})."
                ) from exc
            time.sleep(0.05 * (attempt + 1))
            attempt += 1


def retain_events(events: list[Event], bank: str | None = None) -> int:
    """Store many events, one retain call each. Returns how many were stored."""
    pace_delay = _retain_delay_seconds()
    for idx, ev in enumerate(events):
        last_exc: Exception | None = None
        attempt = 0
        while True:
            try:
                retain_event(ev, bank)
                last_exc = None
                break
            except ValueError:
                raise
            except Exception as exc:
                status = _http_status_code(exc)
                if _is_rate_limit_error(exc):
                    if attempt >= 6:
                        last_exc = exc
                        break
                    wait_s = _retry_after_seconds(exc)
                    if wait_s is None:
                        wait_s = 2.0 * (2**attempt)
                    time.sleep(wait_s)
                    attempt += 1
                    continue
                if status is not None and 400 <= status < 500:
                    raise RuntimeError(
                        f"Retain failed for event {ev.event_id} with HTTP {status} (non-retryable)."
                    ) from exc
                if not _is_transient_error(exc):
                    raise RuntimeError(
                        f"Retain failed for event {ev.event_id}: {type(exc).__name__}"
                    ) from exc
                if attempt >= 2:
                    last_exc = exc
                    break
                time.sleep(0.05 * (attempt + 1))
                attempt += 1
        if last_exc is not None:
            status = _http_status_code(last_exc)
            detail = f"HTTP {status}" if status is not None else type(last_exc).__name__
            raise RuntimeError(
                f"Failed to retain event {ev.event_id} after {attempt + 1} attempts ({detail})."
            ) from last_exc
        if pace_delay > 0 and idx < len(events) - 1:
            time.sleep(pace_delay)
    return len(events)


def recall_account(
    account_id: str,
    query: str | None = None,
    limit: int = 10,
    bank: str | None = None,
) -> list[str]:
    """Return the memory texts for one account, most relevant first.

    Stage 2 check: after a run, recall_account("A017") returns that account's events.
    """
    resolved_bank = bank if bank is not None else bank_id()
    resolved_query = (
        query
        if query is not None
        else f"History of account {account_id}: pushbacks, concessions, trades, and outcomes"
    )
    return _get_backend().recall(account_id, resolved_query, limit, resolved_bank)


def reflect_wave(
    wave: int,
    account_ids: list[str] | None = None,
    bank: str | None = None,
) -> str:
    """Summarize what a wave taught about how accounts negotiate. Returns plain text."""
    resolved_bank = bank if bank is not None else bank_id()
    return _get_backend().reflect(wave, account_ids, resolved_bank)


_LINE_RE = re.compile(r"^Wave (\d+) \([^)]+\), account ([A-Z0-9]+): (.+)$")
_PUSHBACK_RE = re.compile(r"^pushed back on the announced [\d.]+% increase and (.+)\.$")
_HELD_RE = re.compile(r"^seller held the full [\d.]+% increase with no concession")
_EXC_RE = re.compile(
    r"^seller granted a ([\d.]+)-point exception \([^)]+\), (expires [^(\s]+|no expiry)"
)
_TRADE_RE = re.compile(
    r"^seller offered a trade \(([^)]+)\) on the [\d.]+% increase(?:, (expires [^(\s]+))?"
)
_ACCEPT_RE = re.compile(
    r"^accepted a ([\d.]+)% increase(?: after (\d+) days)? and stayed\.$"
)
_LEFT_RE = re.compile(r"^left(?: after (\d+) days)? after the seller's response")


def profile_from_memories(
    account_id: str,
    texts: list[str],
    source_label: str = "retained memory",
) -> str:
    """Build a deterministic plain-text profile from recalled memory lines."""
    if not texts:
        return f"No retained history for account {account_id}."

    waves: dict[int, dict[str, Any]] = {}
    unparsed: list[str] = []
    parsed_count = 0

    for line in texts:
        m = _LINE_RE.match(line.strip())
        if not m or m.group(2) != account_id:
            unparsed.append(line.strip())
            continue
        wave = int(m.group(1))
        body = m.group(3)
        w = waves.setdefault(
            wave,
            {
                "pushbacks": [],
                "concessions": [],
                "trades": [],
                "held": False,
                "outcome": None,
                "days": None,
            },
        )
        if pm := _PUSHBACK_RE.match(body):
            w["pushbacks"].append(pm.group(1))
            parsed_count += 1
        elif _HELD_RE.match(body):
            w["held"] = True
            parsed_count += 1
        elif em := _EXC_RE.match(body):
            w["concessions"].append(f"{em.group(1)}-point exception ({em.group(2)})")
            parsed_count += 1
        elif tm := _TRADE_RE.match(body):
            exp = f" ({tm.group(2)})" if tm.group(2) else ""
            w["trades"].append(f"{tm.group(1)}{exp}")
            parsed_count += 1
        elif am := _ACCEPT_RE.match(body):
            w["outcome"] = f"accepted {am.group(1)}%"
            w["days"] = am.group(2)
            parsed_count += 1
        elif lm := _LEFT_RE.match(body):
            w["outcome"] = "left"
            w["days"] = lm.group(1)
            parsed_count += 1
        else:
            unparsed.append(line.strip())

    lines: list[str] = [
        f"Account {account_id} profile ({source_label})",
        f"Parsed {parsed_count} event line(s); {len(unparsed)} unparsed line(s) listed verbatim.",
    ]

    pushback_parts: list[str] = []
    refusal_parts: list[str] = []
    concession_parts: list[str] = []
    trade_parts: list[str] = []
    response_parts: list[str] = []
    after_parts: list[str] = []

    for wave in sorted(waves):
        w = waves[wave]
        if w["pushbacks"]:
            pushback_parts.append(f"Wave {wave}: {', '.join(w['pushbacks'])}")
        if w["held"]:
            refusal_parts.append(f"Wave {wave}: held full increase")
        if w["concessions"]:
            concession_parts.append(f"Wave {wave}: {', '.join(w['concessions'])}")
        if w["trades"]:
            trade_parts.append(f"Wave {wave}: {', '.join(w['trades'])}")

        if w["days"] is not None:
            unit = "day" if str(w["days"]) == "1" else "days"
            days_str = f" after {w['days']} {unit}"
        else:
            days_str = ""
        if w["outcome"]:
            response_parts.append(f"Wave {wave}: {w['outcome']}{days_str}")

        step_pb = f"pushback ({', '.join(w['pushbacks'])})" if w["pushbacks"] else "no pushback"
        if w["concessions"]:
            step_move = ", ".join(w["concessions"])
        elif w["trades"]:
            step_move = f"trade ({', '.join(w['trades'])})"
        elif w["held"]:
            step_move = "refused"
        else:
            step_move = "no concession"
        step_out = f"{w['outcome']}{days_str}" if w["outcome"] else "pending"
        after_parts.append(f"Wave {wave}: {step_pb} -> {step_move} -> {step_out}")

    total_pb = sum(len(w["pushbacks"]) for w in waves.values())
    total_refusals = sum(1 for w in waves.values() if w["held"])
    lines.append(
        f"Pushbacks ({total_pb}): " + ("; ".join(pushback_parts) if pushback_parts else "none")
    )
    lines.append(
        f"Refusals ({total_refusals}): " + ("; ".join(refusal_parts) if refusal_parts else "none")
    )
    lines.append(
        "Concessions: " + ("; ".join(concession_parts) if concession_parts else "none")
    )
    lines.append("Trades: " + ("; ".join(trade_parts) if trade_parts else "none"))
    lines.append(
        "Response: " + ("; ".join(response_parts) if response_parts else "none")
    )
    lines.append(
        "What it did after each: " + ("; ".join(after_parts) if after_parts else "none")
    )

    if unparsed:
        lines.append("Other recalled memory:")
        for u in unparsed:
            lines.append(f"- {u}")

    return "\n".join(lines)


def account_profile(account_id: str, bank: str | None = None) -> str:
    """Build a deterministic per-account profile from recalled memory (no LLM call)."""
    texts = recall_account(account_id, limit=50, bank=bank)
    backend_name = _resolve_backend_name()
    label = (
        "local fallback, not Hindsight"
        if backend_name == "local"
        else "from Hindsight"
    )
    return profile_from_memories(account_id, texts, source_label=label)
