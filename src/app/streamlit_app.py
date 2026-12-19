"""Enigroma interface (tasks F1 to F4, owner: Snehitha).

    pip install -r requirements.txt
    streamlit run src/app/streamlit_app.py

Pages: account list (F1), memory panel (F2), proposal view with the approve button (F3),
approval queue and audit log (F3), and the wave chart (F4). Layout only: the logic is in
src/app/data.py and src/app/views.py, which the tests cover without Streamlit.
Synthetic data only.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import streamlit as st  # noqa: E402

from src.app import data, live, views  # noqa: E402
from src.approval.queue import ApprovalError  # noqa: E402
from src.simulator import config  # noqa: E402

PAGES = ["Accounts", "Memory", "Proposals", "Approvals", "Wave chart"]


@st.cache_data
def _load():
    return live.load_portfolio()


@st.cache_data
def _pushback_ids():
    return list(live.wave3_pushbacks())


def _proposals():
    """(source, decisions). Agent decisions are the ones asked for in this session."""
    source, decisions, note = live.proposal_source()
    if source == live.MOCK:
        st.warning(f"Decisions and approvals are MOCK placeholders from data/mock/, not agent output: {note}.")
    else:
        st.caption(note)
    if source == live.AGENT:
        decisions = list(st.session_state.get("agent_decisions", {}).values())
    return source, decisions


@st.cache_data
def _baseline(seed: int):
    return views.baseline_run_metrics(seed)


@st.cache_resource
def _memory_ready(seed: int):
    return views.ensure_memory(seed)


def _service(decisions, mock):
    """One approval store per browser session, kept in memory (nothing is written to disk)."""
    if "approval_service" not in st.session_state:
        st.session_state["approval_service"] = views.build_approval_service(decisions, mock=mock)
    return st.session_state["approval_service"]


def _pick_account(accounts, key: str, ids: list[str] | None = None) -> str:
    """Account picker shared across pages through session state."""
    options = ids or [a["account_id"] for a in accounts]
    current = st.session_state.get("account")
    index = options.index(current) if current in options else 0
    choice = st.selectbox("Account", options, index=index, key=key)
    st.session_state["account"] = choice
    return choice


def accounts_page(accounts, events, decisions, mock) -> None:
    st.header("Accounts")
    summary = data.portfolio_summary(accounts)
    c1, c2, c3 = st.columns(3)
    c1.metric("Accounts", summary["accounts"])
    c2.metric("Annual spend (synthetic)", f"${summary['total_spend']:,.0f}")
    by_segment = summary["by_segment"]
    c3.metric(" / ".join(by_segment), " / ".join(str(v) for v in by_segment.values()))

    f1, f2 = st.columns([2, 1])
    segments = f1.multiselect("Segment", sorted(summary["by_segment"]), default=sorted(summary["by_segment"]))
    search = f2.text_input("Search account id", placeholder="A017")
    rows = data.filter_rows(data.account_rows(accounts, events, decisions), segments, search)
    st.caption(f"{len(rows)} of {len(accounts)} accounts"
               + (". Wave 3 proposals are MOCK placeholders." if mock else "."))
    st.dataframe(rows, hide_index=True)

    if not rows:
        return
    st.subheader("Account detail")
    choice = _pick_account(accounts, "accounts_pick", [r["Account"] for r in rows])
    acc = next(a for a in accounts if a["account_id"] == choice)
    left, right = st.columns([1, 2])
    with left:
        st.json(acc)
    with right:
        st.markdown("**Past events (what memory stores)**")
        history = data.account_history(choice, events)
        if not history:
            st.write("No events in waves 1 and 2.")
        for e in history:
            st.write(f"- {e['retain_text']}")
        st.caption("Open the Memory and Proposals pages to see this account's recall and wave 3 proposal.")


def memory_page(accounts) -> None:
    st.header("Memory")
    status = _memory_ready(config.DEFAULT_SEED)
    st.caption(f"Memory backend: {status.get('backend')}. Holds waves 1 and 2 only; "
               "wave 3 is never retained before its decisions.")
    account_id = _pick_account(accounts, "memory_pick")
    panel = views.memory_panel(account_id)
    if panel["error"]:
        st.error(f"Memory recall failed: {panel['error']}")
        return
    left, right = st.columns(2)
    with left:
        st.subheader("Recalled memories")
        if not panel["memories"]:
            st.write("Nothing recalled for this account.")
        for m in panel["memories"]:
            st.write(f"- {m}")
    with right:
        st.subheader("Account profile")
        st.text(panel["profile"] or "No profile.")


def _ask_for_proposal(accounts, svc) -> None:
    """Pick a wave 3 pushback and run the memory agent on it."""
    asked = st.session_state.setdefault("agent_decisions", {})
    account_id = _pick_account(accounts, "ask_pick", _pushback_ids())
    if account_id in asked:
        return
    if st.button("Ask the agent", key=f"ask_{account_id}", type="primary"):
        try:
            decision = live.ask_agent(account_id)
            svc.propose(decision, wave=3, actor=views.MEMORY_AGENT)
        except Exception as exc:  # show a model or memory problem instead of crashing
            st.error(f"The agent could not make a proposal: {exc}")
            return
        asked[account_id] = decision
        st.rerun()


def proposals_page(accounts, decisions, mock, source) -> None:
    st.header("Proposals")
    if source == live.AGENT:
        _ask_for_proposal(accounts, _service(decisions, mock))
    if mock:
        st.info("These wave 3 proposals are MOCK placeholders, not agent output.")
    if not decisions:
        st.write("No proposals yet.")
        return
    svc = _service(decisions, mock)
    ids = [d["account_id"] for d in decisions]
    if source == live.AGENT:
        account_id = st.session_state.get("account")
        if account_id not in ids:
            return
    else:
        account_id = _pick_account(accounts, "proposal_pick", ids)
    decision = next(d for d in decisions if d["account_id"] == account_id)
    view = views.proposal_view(decision, views.proposal_status(svc, account_id), mock)
    flash = st.session_state.pop("flash", None)
    if flash and flash[0] == account_id:
        getattr(st, flash[1])(flash[2])

    st.subheader(f"{view['account_id']}: {view['summary']}")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Action", view["label"])
    c2.metric("Expires", view["expiry"])
    c3.metric("Needs approval", "Yes" if view["needs_approval"] else "No")
    c4.metric("Status", "pending" if view["status"] == "pending_approval" else view["status"])

    st.markdown("**Rationale**")
    st.write(view["rationale"] or "None given.")
    st.markdown("**Draft message to the customer**")
    st.text(view["draft_message"] or "None given.")
    with st.expander(f"Recalled memories cited ({len(view['recalled_memories'])})"):
        for m in view["recalled_memories"]:
            st.write(f"- {m}")

    if views.pending_approval_id(svc, account_id):
        st.markdown("**Manager approval**")
        approver = st.text_input("Approver name", key=f"approver_{account_id}")
        comment = st.text_input("Comment (optional)", key=f"comment_{account_id}")
        b1, b2 = st.columns(2)
        if b1.button("Approve", key=f"approve_{account_id}", type="primary"):
            try:
                views.approve_proposal(svc, account_id, approver, comment)
                st.session_state["flash"] = (account_id, "success", "Approved and executed. The audit log below has the entries.")
                st.rerun()  # redraw so the status and buttons reflect the decision
            except ApprovalError as exc:
                st.error(str(exc))
        if b2.button("Reject", key=f"reject_{account_id}"):
            try:
                views.reject_proposal(svc, account_id, approver, comment)
                st.session_state["flash"] = (account_id, "warning", "Rejected. Nothing was executed.")
                st.rerun()
            except ApprovalError as exc:
                st.error(str(exc))
    elif view["needs_approval"]:
        st.caption("This exception already has a manager decision.")
    else:
        st.caption("Within the approval limit, so it was executed without a manager.")

    st.markdown("**Audit log for this account**")
    st.dataframe(views.audit_rows(svc, account_id), hide_index=True)


def approvals_page(decisions, mock) -> None:
    st.header("Approvals")
    if mock:
        st.info("Built from the MOCK proposals. Approvals here last for this browser session.")
    svc = _service(decisions, mock)
    st.subheader("Approval queue")
    st.dataframe(views.queue_rows(svc), hide_index=True)
    st.subheader("Audit log")
    st.dataframe(views.audit_rows(svc), hide_index=True)


def wave_chart_page() -> None:
    st.header("Wave chart: realization rate by wave")
    baseline = _baseline(config.DEFAULT_SEED)
    memory, note = views.load_memory_agent_results()
    chart = views.wave_chart_data(baseline, memory)
    series = [k for k in chart if k != "Wave"]
    st.line_chart(chart, x="Wave", y=series, color=[views.SERIES_COLORS[s] for s in series])
    st.caption("Y axis: realization rate in percent (increase collected / increase intended). "
               f"Baseline: simulator output, seed {baseline.seed}, "
               f"{baseline.announced_increase_pct:.1f}% announced increase. Synthetic data.")
    if memory is None:
        st.warning(note)
    else:
        st.caption(note)
    st.subheader("Numbers behind the chart")
    st.dataframe(views.wave_table_rows(baseline, memory), hide_index=True)


def main() -> None:
    st.set_page_config(page_title="Enigroma", layout="wide")
    st.title("Enigroma")
    st.caption("Price-increase agent with memory, by Artemis 1896. All data is synthetic.")
    accounts, events = _load()
    source, decisions = _proposals()
    mock = source == live.MOCK
    page = st.sidebar.radio("Page", PAGES)
    if page == "Accounts":
        accounts_page(accounts, events, decisions, mock)
    elif page == "Memory":
        memory_page(accounts)
    elif page == "Proposals":
        proposals_page(accounts, decisions, mock, source)
    elif page == "Approvals":
        approvals_page(decisions, mock)
    else:
        wave_chart_page()


main()
