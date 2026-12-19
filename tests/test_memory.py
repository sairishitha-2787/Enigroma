"""Tests for the memory layer (M2, owner: Vedha). No network, no API keys."""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from src.contracts import BEHAVIORS, Event
from src.memory import hindsight_memory as hm
from src.memory.hindsight_memory import (
    HindsightBackend,
    LocalBackend,
    memory_status,
    recall_account,
    reflect_wave,
    retain_event,
    retain_events,
)
from src.simulator.waves import run_simulation


def _event(
    event_id: str = "W1-A017-01",
    account_id: str = "A017",
    wave: int = 1,
    event_type: str = "pushback",
    reason: str | None = "asked_for_value_evidence",
) -> Event:
    return Event(
        event_id=event_id,
        wave=wave,
        date=f"202{4 + wave}-01-15",
        account_id=account_id,
        event_type=event_type,  # type: ignore[arg-type]
        announced_increase_pct=8.0,
        policy="baseline",
        reason=reason,  # type: ignore[arg-type]
    )


def test_local_backend_retain_and_recall_isolates_accounts():
    backend = LocalBackend()
    ev_a = _event("W1-A017-01", "A017")
    ev_b = _event("W1-A018-01", "A018")
    backend.retain(ev_a, "test-bank")
    backend.retain(ev_b, "test-bank")

    res_a = backend.recall("A017", "pushback", 10, "test-bank")
    assert len(res_a) == 1
    assert "A017" in res_a[0]
    assert "A018" not in res_a[0]


def test_retain_text_contains_account_id_and_never_planted_behavior():
    forbidden = set(BEHAVIORS) | {"planted_behavior"}
    run = run_simulation(waves=(1, 2))
    for wave_res in run.waves:
        for ev in wave_res.events:
            text = ev.to_retain_text()
            assert ev.account_id in text
            for word in forbidden:
                assert word not in text


def test_local_backend_duplicate_event_id_does_not_duplicate():
    backend = LocalBackend()
    ev = _event("W1-A017-01", "A017")
    backend.retain(ev, "test-bank")
    backend.retain(ev, "test-bank")

    res = backend.recall("A017", "pushback", 10, "test-bank")
    assert len(res) == 1


def test_local_backend_limit_and_unknown_account():
    backend = LocalBackend()
    for i in range(1, 5):
        backend.retain(
            _event(f"W{i}-A017-01", "A017", wave=i, event_type="increase_held", reason=None),
            "test-bank",
        )

    assert len(backend.recall("A017", "increase", 2, "test-bank")) == 2
    assert backend.recall("A999", "anything", 10, "test-bank") == []


def test_hindsight_backend_passes_exact_kwargs_and_isolates_accounts():
    fake_client = MagicMock()
    fake_client.recall.return_value = SimpleNamespace(
        results=[
            SimpleNamespace(
                text="Wave 1 (2025-01-15), account A017: pushed back.",
                tags=["account:A017"],
            ),
            SimpleNamespace(
                text="Wave 1 (2025-01-15), account A099: leaked from other account.",
                tags=["account:A099"],
            ),
        ]
    )
    fake_client.reflect.return_value = SimpleNamespace(text="Wave 1 reflection summary.")

    backend = HindsightBackend(client=fake_client)
    ev = _event("W1-A017-01", "A017")
    backend.retain(ev, "demo-bank")

    fake_client.retain.assert_called_once_with(
        bank_id="demo-bank",
        content=ev.to_retain_text(),
        timestamp="2025-01-15",
        context="price increase wave history",
        document_id="W1-A017-01",
        tags=["account:A017", "wave:1"],
    )

    recalled = backend.recall("A017", "pushback history", 5, "demo-bank")
    fake_client.recall.assert_called_once_with(
        bank_id="demo-bank",
        query="pushback history",
        tags=["account:A017"],
        tags_match="any",
        include_chunks=True,
    )
    assert recalled == ["Wave 1 (2025-01-15), account A017: pushed back."]

    reflected = backend.reflect(1, ["A017"], "demo-bank")
    fake_client.reflect.assert_called_once_with(
        bank_id="demo-bank",
        query=(
            "What did wave 1 teach about how accounts negotiate? "
            "For accounts the seller refused (held the full increase with no concession), "
            "report whether they stayed or left, grouped by pushback reason and by how many "
            "days they took to respond, and compare that with accounts that received a concession."
        ),
        tags=["account:A017"],
        tags_match="any",
        budget="low",
        max_tokens=256,
        exclude_mental_models=True,
    )
    assert reflected == "Wave 1 reflection summary."


def test_backend_selection_with_env_vars(monkeypatch):
    monkeypatch.delenv("MEMORY_BACKEND", raising=False)
    monkeypatch.delenv("HINDSIGHT_API_KEY", raising=False)
    monkeypatch.delenv("HINDSIGHT_BASE_URL", raising=False)
    monkeypatch.delenv("HINDSIGHT_BANK_ID", raising=False)

    assert hm._resolve_backend_name() == "local"
    status = memory_status()
    assert status["backend"] == "local fallback, not Hindsight"
    assert status["configured"] is True

    monkeypatch.setenv("HINDSIGHT_API_KEY", "test-key")
    monkeypatch.setenv("HINDSIGHT_BASE_URL", "https://example.invalid")
    monkeypatch.setenv("HINDSIGHT_BANK_ID", "demo-bank")
    monkeypatch.setattr(hm, "_hindsight_package_available", lambda: True)

    assert hm._resolve_backend_name() == "hindsight"
    status = memory_status()
    assert status["backend"] == "hindsight"
    assert status["bank_id"] == "demo-bank"
    assert status["configured"] is True

    monkeypatch.setenv("MEMORY_BACKEND", "local")
    assert hm._resolve_backend_name() == "local"


def test_wrapper_end_to_end_with_local_backend(monkeypatch):
    monkeypatch.setenv("MEMORY_BACKEND", "local")
    hm._local_backend.clear_bank()

    ev = _event("W1-A017-01", "A017")
    retain_event(ev)
    assert retain_events([_event("W1-A017-02", "A017", event_type="increase_held", reason=None)]) == 1
    assert len(recall_account("A017")) == 2
    summary = reflect_wave(1)
    assert "Local fallback, not Hindsight" in summary


def test_retain_events_fails_fast_on_402_without_retry(monkeypatch):
    class _Fake402(Exception):
        status = 402

    fake_client = MagicMock()
    fake_client.retain.side_effect = _Fake402("Payment Required")

    monkeypatch.setenv("MEMORY_BACKEND", "hindsight")
    monkeypatch.setenv("HINDSIGHT_BANK_ID", "demo-bank")
    monkeypatch.setattr(hm, "_hindsight_backend", HindsightBackend(client=fake_client))

    ev = _event("W1-A017-01", "A017")
    with pytest.raises(RuntimeError) as exc_info:
        retain_events([ev], bank="demo-bank")

    assert fake_client.retain.call_count == 1
    msg = str(exc_info.value)
    assert "402" in msg
    assert "W1-A017-01" in msg


def test_account_profile_signature():
    import inspect

    sig = inspect.signature(hm.account_profile)
    params = [(p.name, p.default) for p in sig.parameters.values()]
    assert params == [("account_id", inspect.Parameter.empty), ("bank", None)]


def test_account_profile_pushback_and_quiet_and_unknown(monkeypatch):
    monkeypatch.setenv("MEMORY_BACKEND", "local")
    hm._local_backend.clear_bank()

    run = run_simulation(waves=(1, 2))
    retain_events(run.memory_events())

    # Account that pushed back (A001)
    p_a001 = hm.account_profile("A001")
    assert "Account A001 profile (local fallback, not Hindsight)" in p_a001
    assert "Pushbacks (2):" in p_a001
    assert "3.0-point exception" in p_a001
    assert "accepted 5.0%" in p_a001
    assert "Wave 1:" in p_a001 and "Wave 2:" in p_a001

    # Quiet account (find one with no pushback events)
    pb_ids = {ev.account_id for ev in run.memory_events() if ev.event_type == "pushback"}
    quiet_id = next(f"A{i:03d}" for i in range(1, 61) if f"A{i:03d}" not in pb_ids)
    p_quiet = hm.account_profile(quiet_id)
    assert "Pushbacks (0): none" in p_quiet

    # Unknown account
    assert hm.account_profile("A999") == "No retained history for account A999."


def test_account_profile_isolation_determinism_length_and_no_leaks(monkeypatch):
    monkeypatch.setenv("MEMORY_BACKEND", "local")
    hm._local_backend.clear_bank()

    run = run_simulation(waves=(1, 2))
    retain_events(run.memory_events())

    forbidden = set(BEHAVIORS) | {"planted_behavior"}
    for i in range(1, 61):
        aid = f"A{i:03d}"
        prof1 = hm.account_profile(aid)
        prof2 = hm.account_profile(aid)
        assert prof1 == prof2
        assert len(prof1) <= 1200
        for word in forbidden:
            assert word not in prof1
        other = f"A{(i % 60) + 1:03d}"
        assert other not in prof1


def test_account_profile_unparsed_lines_from_fake_hindsight(monkeypatch):
    fake_client = MagicMock()
    fake_client.recall.return_value = SimpleNamespace(
        results=[
            SimpleNamespace(
                text="Account A017 previously asked for value evidence and got 3 points.",
                tags=["account:A017"],
            )
        ]
    )
    monkeypatch.setenv("MEMORY_BACKEND", "hindsight")
    monkeypatch.setenv("HINDSIGHT_BANK_ID", "demo-bank")
    monkeypatch.setattr(hm, "_hindsight_backend", HindsightBackend(client=fake_client))

    prof = hm.account_profile("A017")
    assert "Account A017 profile (from Hindsight)" in prof
    assert "0 event line(s); 1 unparsed line(s) listed verbatim." in prof
    assert "Other recalled memory:" in prof
    assert "Account A017 previously asked for value evidence and got 3 points." in prof


def test_x2_refusal_profiles_and_reflect_counts(monkeypatch):
    monkeypatch.setenv("MEMORY_BACKEND", "local")
    hm._local_backend.clear_bank()

    run = run_simulation(waves=(1, 2))
    evs = run.memory_events()
    retain_events(evs)

    # Find refused-and-stayed, refused-and-left, and conceded accounts
    by_wave_acc: dict[tuple[int, str], list[Event]] = {}
    for e in evs:
        by_wave_acc.setdefault((e.wave, e.account_id), []).append(e)

    refused_stayed = next(
        aid
        for (_, aid), group in by_wave_acc.items()
        if any(e.event_type == "increase_held" for e in group)
        and any(e.event_type == "increase_accepted" for e in group)
    )
    refused_left = next(
        aid
        for (_, aid), group in by_wave_acc.items()
        if any(e.event_type == "increase_held" for e in group)
        and any(e.event_type == "account_lost" for e in group)
    )
    conceded = next(
        aid
        for (_, aid), group in by_wave_acc.items()
        if any(e.event_type == "exception_granted" for e in group)
    )

    p_stayed = hm.account_profile(refused_stayed)
    assert "Refusals (" in p_stayed and "-> refused -> accepted" in p_stayed
    assert "1 days" not in p_stayed
    p_left = hm.account_profile(refused_left)
    assert "Refusals (" in p_left and "-> refused -> left" in p_left
    p_conceded = hm.account_profile(conceded)
    assert "Concessions:" in p_conceded

    # reflect_wave(2) deterministic & matches independent simulator counts
    r1 = reflect_wave(2)
    r2 = reflect_wave(2)
    assert r1 == r2
    assert "local fallback, not hindsight" in r1.lower()
    assert "refused=" in r1

    w2_held_threat = sum(
        1
        for (w, _), group in by_wave_acc.items()
        if w == 2
        and any(e.event_type == "pushback" and e.reason == "threatened_to_leave" for e in group)
        and any(e.event_type == "increase_held" for e in group)
    )
    assert f"Reason threatened_to_leave: refused={w2_held_threat} (" in r1

    forbidden = set(BEHAVIORS) | {"planted_behavior"}
    for word in forbidden:
        assert word not in r1


def test_memory_status_configured_with_empty_api_key(monkeypatch):
    monkeypatch.delenv("MEMORY_BACKEND", raising=False)
    monkeypatch.setenv("HINDSIGHT_API_KEY", "")
    monkeypatch.setenv("HINDSIGHT_BASE_URL", "http://localhost:8888")
    monkeypatch.setenv("HINDSIGHT_BANK_ID", "artemis-demo-1")
    monkeypatch.setattr(hm, "_hindsight_package_available", lambda: True)

    status = memory_status()
    assert status["backend"] == "hindsight"
    assert status["configured"] is True


def test_retain_events_retries_429_with_retry_after_and_pacing(monkeypatch):
    class _Fake429(Exception):
        status = 429
        headers = {"Retry-After": "0.01"}

    fake_client = MagicMock()
    fake_client.retain.side_effect = [_Fake429("rate limit"), _Fake429("rate limit"), None, None]

    monkeypatch.setenv("MEMORY_BACKEND", "hindsight")
    monkeypatch.setenv("HINDSIGHT_BANK_ID", "demo-bank")
    monkeypatch.setenv("MEMORY_RETAIN_DELAY_SECONDS", "0.01")
    monkeypatch.setattr(hm, "_hindsight_backend", HindsightBackend(client=fake_client))

    evs = [_event("W1-A017-01", "A017"), _event("W1-A017-02", "A017", event_type="increase_held", reason=None)]
    assert retain_events(evs, bank="demo-bank") == 2
    assert fake_client.retain.call_count == 4


def test_retain_events_retries_http_500_wrapping_429_try_again_in(monkeypatch):
    class _Fake500RateLimit(Exception):
        status = 500
        body = '{"detail":"Rate limit reached ... Please try again in 3.0s."}'

    fake_client = MagicMock()
    fake_client.retain.side_effect = [_Fake500RateLimit("Internal Server Error"), None]
    slept: list[float] = []

    monkeypatch.setenv("MEMORY_BACKEND", "hindsight")
    monkeypatch.setenv("HINDSIGHT_BANK_ID", "demo-bank")
    monkeypatch.setenv("MEMORY_RETAIN_DELAY_SECONDS", "0")
    monkeypatch.setattr(hm, "_hindsight_backend", HindsightBackend(client=fake_client))
    monkeypatch.setattr(hm.time, "sleep", lambda s: slept.append(s))

    ev = _event("W1-A017-01", "A017")
    assert retain_events([ev], bank="demo-bank") == 1
    assert fake_client.retain.call_count == 2
    assert slept == [5.0]


def test_recall_and_reflect_retry_rate_limit_and_fail_fast_on_402(monkeypatch):
    class _Fake500RateLimit(Exception):
        status = 500
        body = '{"detail":"Rate limit reached ... Please try again in 2.0s."}'

    class _Fake402(Exception):
        status = 402

    fake_client = MagicMock()
    fake_client.recall.side_effect = [
        _Fake500RateLimit("Internal Server Error"),
        SimpleNamespace(
            results=[SimpleNamespace(text="Account A017 pushed back.", tags=["account:A017"], chunk_id=None)],
            chunks={},
        ),
    ]
    fake_client.reflect.side_effect = [
        _Fake500RateLimit("Internal Server Error"),
        SimpleNamespace(text="Wave 2 reflection."),
    ]
    slept: list[float] = []

    monkeypatch.setenv("MEMORY_BACKEND", "hindsight")
    monkeypatch.setenv("HINDSIGHT_BANK_ID", "demo-bank")
    monkeypatch.setattr(hm, "_hindsight_backend", HindsightBackend(client=fake_client))
    monkeypatch.setattr(hm.time, "sleep", lambda s: slept.append(s))

    assert hm.recall_account("A017") == ["Account A017 pushed back."]
    assert hm.reflect_wave(2, account_ids=["A017"]) == "Wave 2 reflection."
    assert slept == [4.0, 4.0]

    fake_client.recall.side_effect = _Fake402("Payment Required")
    with pytest.raises(RuntimeError) as exc_info:
        hm.recall_account("A017")
    assert "402" in str(exc_info.value)
