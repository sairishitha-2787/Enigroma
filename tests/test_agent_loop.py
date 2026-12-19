"""Tests for the A2 agent loop (src/agent/loop.py)."""

from __future__ import annotations

import json
import urllib.error

import pytest

from src.agent import make_memory_agent_policy, memory_agent_policy
from src.agent.loop import LLMConfig, call_llm
from src.contracts import Account, Decision, Event, validate_decision
from src.memory import hindsight_memory


@pytest.fixture(autouse=True)
def _isolated_local_memory(monkeypatch):
    monkeypatch.setenv("MEMORY_BACKEND", "local")
    hindsight_memory._local_backend.clear_bank()
    yield
    hindsight_memory._local_backend.clear_bank()


def _sample_account(account_id: str = "A017") -> Account:
    return Account(
        account_id=account_id,
        segment="Mid-market",
        annual_spend=120_000.0,
        starting_discount_pct=5.0,
        tenure_years=4,
        contract_end_date="2027-06-30",
        support_tickets_12m=3,
        planted_behavior="bluffer",
    )


def _sample_pushback(account_id: str = "A017") -> Event:
    return Event(
        event_id=f"W3-{account_id}-01",
        wave=3,
        date="2027-01-15",
        account_id=account_id,
        event_type="pushback",
        announced_increase_pct=8.0,
        reason="threatened_to_leave",
    )


def _valid_decision_json(account_id: str = "A017", memories: list[str] | None = None) -> str:
    return json.dumps(
        {
            "account_id": account_id,
            "action": "hold",
            "increase_pct_offered": 8.0,
            "exception_pct": 0.0,
            "expiry_date": None,
            "trade_offer": "none",
            "rationale": "Held full increase based on [M1]." if memories else "No prior memories; held increase.",
            "recalled_memories": memories or [],
            "draft_message": "We are maintaining the 8.0% renewal adjustment.",
            "needs_approval": False,
        }
    )


def test_valid_model_response_produces_valid_decision():
    acc = _sample_account()
    pb = _sample_pushback()
    policy = make_memory_agent_policy(client=lambda _msgs: _valid_decision_json("A017"))

    decision = policy(acc.public_dict(), pb, wave=3, announced_pct=8.0)

    assert isinstance(decision, Decision)
    assert decision.account_id == "A017"
    assert decision.action == "hold"
    assert validate_decision(decision.to_dict(), announced_increase_pct=8.0) == []


def test_recalled_memories_are_included_in_prompt():
    acc = _sample_account("A017")
    pb = _sample_pushback("A017")
    past = Event(
        event_id="W1-A017-01",
        wave=1,
        date="2025-01-15",
        account_id="A017",
        event_type="increase_held",
        announced_increase_pct=8.0,
    )
    hindsight_memory.retain_event(past)
    expected_text = past.to_retain_text()

    captured: list[list[dict[str, str]]] = []

    def fake_client(messages: list[dict[str, str]]) -> str:
        captured.append(messages)
        return _valid_decision_json("A017", memories=[expected_text])

    policy = make_memory_agent_policy(client=fake_client)
    decision = policy(acc.public_dict(), pb, wave=3, announced_pct=8.0)

    assert len(captured) == 1
    user_msg = captured[0][1]["content"]
    assert expected_text in user_msg
    assert decision.recalled_memories == [expected_text]


def test_empty_memory_results_handled_correctly():
    acc = _sample_account("A017")
    pb = _sample_pushback("A017")
    captured: list[list[dict[str, str]]] = []

    def fake_client(messages: list[dict[str, str]]) -> str:
        captured.append(messages)
        return _valid_decision_json("A017", memories=[])

    policy = make_memory_agent_policy(client=fake_client)
    decision = policy(acc.public_dict(), pb, wave=3, announced_pct=8.0)

    assert "(none:" in captured[0][1]["content"]
    assert decision.recalled_memories == []


def test_memories_remain_scoped_to_current_account():
    acc = _sample_account("A017")
    pb = _sample_pushback("A017")
    other_ev = Event(
        event_id="W1-A099-01",
        wave=1,
        date="2025-01-15",
        account_id="A099",
        event_type="increase_held",
        announced_increase_pct=8.0,
    )
    hindsight_memory.retain_event(other_ev)

    captured: list[list[dict[str, str]]] = []

    def fake_client(messages: list[dict[str, str]]) -> str:
        captured.append(messages)
        return _valid_decision_json("A017")

    policy = make_memory_agent_policy(client=fake_client)
    policy(acc.public_dict(), pb, wave=3, announced_pct=8.0)

    user_msg = captured[0][1]["content"]
    assert "A099" not in user_msg
    assert "(none:" in user_msg


def test_account_with_planted_behavior_is_rejected():
    acc = _sample_account("A017")
    pb = _sample_pushback("A017")
    called = False

    def fake_client(_messages: list[dict[str, str]]) -> str:
        nonlocal called
        called = True
        return _valid_decision_json("A017")

    policy = make_memory_agent_policy(client=fake_client)
    with pytest.raises(ValueError, match="planted_behavior"):
        policy(acc.to_dict(), pb, wave=3, announced_pct=8.0)
    assert called is False


@pytest.mark.parametrize(
    "bad_reply",
    [
        "not valid json",
        json.dumps(
            {
                "account_id": "A017",
                "action": "exception",
                "increase_pct_offered": 5.0,
                "exception_pct": 3.0,
                "expiry_date": "2027-07-15",
                "trade_offer": "none",
                "rationale": "Granted exception.",
                "recalled_memories": [],
                "draft_message": "We can offer 5.0%.",
                "needs_approval": False,  # invalid: 3.0 > 2.0
            }
        ),
    ],
)
def test_invalid_json_or_decision_raises_clear_exception(bad_reply: str):
    acc = _sample_account("A017")
    pb = _sample_pushback("A017")
    policy = make_memory_agent_policy(client=lambda _msgs: bad_reply)

    with pytest.raises(ValueError, match="Invalid decision for A017"):
        policy(acc.public_dict(), pb, wave=3, announced_pct=8.0)


def test_default_policy_is_callable_with_mocked_llm(monkeypatch):
    acc = _sample_account("A017")
    pb = _sample_pushback("A017")
    monkeypatch.setattr("src.agent.loop.call_llm", lambda _msgs: _valid_decision_json("A017"))

    decision = memory_agent_policy(acc.public_dict(), pb, wave=3, announced_pct=8.0)
    assert isinstance(decision, Decision)
    assert validate_decision(decision.to_dict(), announced_increase_pct=8.0) == []


def test_missing_llm_config_produces_safe_error(monkeypatch):
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("LLM_MODEL", raising=False)
    monkeypatch.setattr("src.agent.loop._load_dotenv", lambda: None)

    with pytest.raises(ValueError, match="Missing required LLM configuration"):
        LLMConfig.from_env()


def test_api_key_never_included_in_exception_messages(monkeypatch):
    secret = "gsk_super_secret_test_key_12345"
    cfg = LLMConfig(base_url="https://example.invalid/v1", api_key=secret, model="test-model")

    def fake_urlopen(_req, timeout=30.0):
        raise urllib.error.HTTPError(
            url="https://example.invalid/v1/chat/completions",
            code=401,
            msg="Unauthorized",
            hdrs=None,  # type: ignore[arg-type]
            fp=None,
        )

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(RuntimeError) as exc_info:
        call_llm([{"role": "user", "content": "hi"}], config=cfg)

    assert "401" in str(exc_info.value)
    assert secret not in str(exc_info.value)


def test_retry_succeeds_after_invalid_json_and_preserves_context():
    acc = _sample_account("A017")
    pb = _sample_pushback("A017")
    calls: list[list[dict[str, str]]] = []
    bad_reply = "not valid json"

    def fake_client(messages: list[dict[str, str]]) -> str:
        calls.append(messages)
        if len(calls) == 1:
            return bad_reply
        return _valid_decision_json("A017")

    policy = make_memory_agent_policy(client=fake_client, max_retries=2)
    decision = policy(acc.public_dict(), pb, wave=3, announced_pct=8.0)

    assert len(calls) == 2
    assert validate_decision(decision.to_dict(), announced_increase_pct=8.0) == []
    retry_msgs = calls[1]
    assert [m["role"] for m in retry_msgs] == ["system", "user", "assistant", "user"]
    assert retry_msgs[0]["content"] == calls[0][0]["content"]
    assert retry_msgs[1]["content"] == calls[0][1]["content"]
    assert retry_msgs[2]["content"] == bad_reply
    assert "not valid JSON" in retry_msgs[3]["content"]


def test_retry_exhausted_raises_value_error_with_attempt_count():
    acc = _sample_account("A017")
    pb = _sample_pushback("A017")
    attempts = 0

    def fake_client(_messages: list[dict[str, str]]) -> str:
        nonlocal attempts
        attempts += 1
        return "not valid json"

    policy = make_memory_agent_policy(client=fake_client, max_retries=2)
    with pytest.raises(ValueError, match="Invalid decision for A017 after 3 attempts"):
        policy(acc.public_dict(), pb, wave=3, announced_pct=8.0)
    assert attempts == 3


def test_zero_retries_calls_client_once():
    acc = _sample_account("A017")
    pb = _sample_pushback("A017")
    attempts = 0

    def fake_client(_messages: list[dict[str, str]]) -> str:
        nonlocal attempts
        attempts += 1
        return "not valid json"

    policy = make_memory_agent_policy(client=fake_client, max_retries=0)
    with pytest.raises(ValueError, match="Invalid decision for A017 after 1 attempts"):
        policy(acc.public_dict(), pb, wave=3, announced_pct=8.0)
    assert attempts == 1


def test_negative_max_retries_rejected():
    with pytest.raises(ValueError, match="max_retries must be >= 0"):
        make_memory_agent_policy(client=lambda _msgs: _valid_decision_json("A017"), max_retries=-1)


@pytest.mark.parametrize(
    "exc_factory",
    [
        lambda: RuntimeError("LLM request failed with HTTP 503"),
        lambda: ValueError("Missing required LLM configuration: LLM_API_KEY"),
    ],
)
def test_no_retry_on_transport_or_config_error(exc_factory):
    acc = _sample_account("A017")
    pb = _sample_pushback("A017")
    attempts = 0

    def fake_client(_messages: list[dict[str, str]]) -> str:
        nonlocal attempts
        attempts += 1
        raise exc_factory()

    policy = make_memory_agent_policy(client=fake_client, max_retries=2)
    with pytest.raises(type(exc_factory())):
        policy(acc.public_dict(), pb, wave=3, announced_pct=8.0)
    assert attempts == 1


# -- 429 retry ------------------------------------------------------------------------


def _http_429(headers=None, body=b""):
    import email.message
    import io

    msg = email.message.Message()
    for k, v in (headers or {}).items():
        msg[k] = v
    return urllib.error.HTTPError("https://example.invalid", 429, "Too Many Requests", msg, io.BytesIO(body))


def _ok_response():
    import io

    class R(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    return R(json.dumps({"choices": [{"message": {"content": "{}"}}]}).encode())


CFG = LLMConfig(base_url="https://example.invalid", api_key="sk-secret-test-key", model="m")


def test_429_waits_and_retries_using_retry_after(monkeypatch, capsys):
    from src.agent import loop

    errors = [_http_429({"retry-after": "4"}), _http_429(body=b'{"error":{"message":"Please try again in 1.5s."}}'),
              _http_429()]
    waits = []

    def fake_urlopen(req, timeout=None):
        if errors:
            raise errors.pop(0)
        return _ok_response()

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(loop, "_sleep", waits.append)
    assert call_llm([{"role": "user", "content": "x"}], config=CFG) == "{}"
    assert waits == [7.0, 4.5, 23.0]
    err = capsys.readouterr().err
    assert "rate limited, waiting 7s (attempt 1/5)" in err
    assert "attempt 3/5" in err


def test_429_gives_up_after_five_retries_without_leaking_key(monkeypatch):
    from src.agent import loop

    n = []

    def fake_urlopen(req, timeout=None):
        n.append(1)
        raise _http_429({"retry-after": "1"})

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(loop, "_sleep", lambda s: None)
    with pytest.raises(RuntimeError) as ei:
        call_llm([{"role": "user", "content": "x"}], config=CFG)
    assert len(n) == 6
    assert "429" in str(ei.value)
    assert "sk-secret" not in str(ei.value)


def test_429_tokens_per_day_fails_without_retrying(monkeypatch):
    from src.agent import loop

    n = []

    def fake_urlopen(req, timeout=None):
        n.append(1)
        raise _http_429(body=b'{"error":{"message":"Rate limit reached on tokens per day (TPD). Please try again in 7m."}}')

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(loop, "_sleep", lambda s: pytest.fail("should not wait"))
    with pytest.raises(RuntimeError, match="tokens per day"):
        call_llm([{"role": "user", "content": "x"}], config=CFG)
    assert len(n) == 1
