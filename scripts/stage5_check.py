"""Stage 5 check (task F5): every screen of the Streamlit app works.

    python scripts/stage5_check.py

Drives src/app/streamlit_app.py with Streamlit's test runner: account list, memory panel,
proposal view, approve and reject buttons, and wave chart. It also reports whether the app
is showing the evaluation's results or still waiting for data/eval_wave3.json.
Exit code 0 only when the screens work and the results are loaded. Synthetic data only.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# The check never calls a model: an empty value also stops .env from filling these in.
MODEL_SETTINGS = ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL")

from streamlit.testing.v1 import AppTest  # noqa: E402

from src.app import live, views  # noqa: E402

APP = str(ROOT / "src" / "app" / "streamlit_app.py")


def _page(name: str) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.sidebar.radio[0].set_value(name).run()
    _no_errors(at)
    return at


def _no_errors(at: AppTest) -> None:
    problems = [e.value for e in at.exception]
    assert not problems, f"the page raised: {problems}"


def account_list() -> str:
    at = _page("Accounts")
    rows, expected = len(at.dataframe[0].value), len(live.load_portfolio()[0])
    assert rows == expected, f"table has {rows} rows, expected {expected}"
    return f"{rows} accounts listed"


def memory_panel() -> str:
    at = _page("Memory")
    assert not at.error, [e.value for e in at.error]
    profile = [t.value for t in at.text if "profile" in t.value]
    assert profile, "no account profile shown"
    assert any(m.value.startswith("- Wave") for m in at.markdown), "no recalled memories shown"
    return profile[0].splitlines()[0]


def _decisions() -> list[dict]:
    return live.proposal_source()[1]


def proposal_view() -> str:
    at = _page("Proposals")
    text = [m.value for m in at.markdown]
    assert "**Rationale**" in text and "**Draft message to the customer**" in text, "fields missing"
    assert [m.label for m in at.metric] == ["Action", "Expires", "Needs approval", "Status"]
    return f"{len(_decisions())} proposals, showing {at.selectbox[0].value}"


def _click(verb: str, approver: str) -> tuple[AppTest, str]:
    account = next((d["account_id"] for d in _decisions() if d["needs_approval"]), None)
    if account is None:
        raise LookupError("no proposal is above the approval limit, so there is no button to press")
    at = _page("Proposals")
    at.selectbox[0].set_value(account).run()
    at.text_input(key=f"approver_{account}").set_value(approver).run()
    at.button(key=f"{verb}_{account}").click().run()
    _no_errors(at)
    return at, account


def _decided(at: AppTest, status: str) -> None:
    shown = next(m.value for m in at.metric if m.label == "Status")
    assert shown == status, f"status still shows {shown!r} after the decision"
    assert not [b for b in at.button if b.label in ("Approve", "Reject")], "buttons still shown"


def approve_button() -> str:
    at, account = _click("approve", "Stage check manager")
    assert any("Approved and executed" in s.value for s in at.success), "approval not confirmed"
    _decided(at, "executed")
    at, _ = _click("approve", "")
    assert at.error, "approval went through without an approver name"
    return f"{account} approved and executed; blocked without a name"


def reject_button() -> str:
    at, account = _click("reject", "Stage check manager")
    assert any("Rejected" in w.value for w in at.warning), "rejection not confirmed"
    _decided(at, "rejected")
    return f"{account} rejected, nothing executed"


def wave_chart() -> str:
    at = _page("Wave chart")
    rows = len(at.dataframe[0].value)
    assert rows > 0, "the table behind the chart is empty"
    return f"{rows} rows behind the chart"


CHECKS = [account_list, memory_panel, proposal_view, approve_button, reject_button, wave_chart]


def pending_results() -> list[str]:
    pending = []
    saved, note = views.load_saved_proposals()
    if saved is None:
        pending.append(f"Proposals are MOCK: {note}.")
    memory, note = views.load_memory_agent_results()
    if memory is None:
        pending.append(f"Wave chart has no memory agent line. {note}")
    return pending


def main() -> int:
    os.environ.update({name: "" for name in MODEL_SETTINGS})
    failed = 0
    for check in CHECKS:
        name = check.__name__.replace("_", " ")
        try:
            print(f"PASS  {name}: {check()}")
        except Exception as exc:  # report every screen, not just the first failure
            failed += 1
            print(f"FAIL  {name}: {type(exc).__name__}: {exc}")
    pending = pending_results()
    for line in pending:
        print(f"WAIT  {line}")
    if failed:
        print(f"\nStage 5 check: FAIL ({failed} screen checks)")
    elif pending:
        print("\nStage 5 check: NOT COMPLETE (screens work, evaluation results not loaded)")
    else:
        print("\nStage 5 check: PASS")
    return 1 if failed or pending else 0


if __name__ == "__main__":
    raise SystemExit(main())
