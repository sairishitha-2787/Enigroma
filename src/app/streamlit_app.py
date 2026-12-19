"""Enigroma interface shell (task F1, owner: Snehitha).

    pip install -r requirements.txt
    streamlit run src/app/streamlit_app.py

Reads data/mock/ through src/app/data.py. The account list is built (F1). The proposal
view, approve button and wave chart are placeholders for F2 to F4.
Synthetic data only.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import streamlit as st  # noqa: E402

from src.app import data  # noqa: E402

PAGES = ["Accounts", "Proposals", "Approvals", "Wave chart"]
NEXT_TASK = {"Proposals": "F2", "Approvals": "F3", "Wave chart": "F4"}


@st.cache_data
def _load():
    accounts = data.load_accounts()
    events = data.load_events()
    decisions, mock = data.load_decisions()
    return accounts, events, decisions, mock


def accounts_page(accounts, events, decisions, mock) -> None:
    st.header("Accounts")
    summary = data.portfolio_summary(accounts)
    c1, c2, c3 = st.columns(3)
    c1.metric("Accounts", summary["accounts"])
    c2.metric("Annual spend (synthetic)", f"${summary['total_spend']:,.0f}")
    c3.metric("Segments", ", ".join(f"{k} {v}" for k, v in summary["by_segment"].items()))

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
    choice = st.selectbox("Account", [r["Account"] for r in rows])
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
        proposal = next((d for d in decisions if d["account_id"] == choice), None)
        if proposal:
            st.markdown("**Wave 3 proposal**" + (" (MOCK)" if mock else ""))
            st.write(f"{proposal['action']}: {proposal['increase_pct_offered']:.1f}% offered, "
                     f"{proposal['exception_pct']:.1f} points off, expires {proposal['expiry_date'] or 'n/a'}")


def placeholder_page(name: str) -> None:
    st.header(name)
    st.info(f"Not built yet: task {NEXT_TASK[name]}. Mock data for it is in data/mock/.")


def main() -> None:
    st.set_page_config(page_title="Enigroma", layout="wide")
    st.title("Enigroma")
    st.caption("Price-increase agent with memory, by Artemis 1896. All data is synthetic.")
    accounts, events, decisions, mock = _load()
    if mock:
        st.warning("Showing MOCK data from data/mock/. Decisions and approvals are placeholders, not agent output.")
    page = st.sidebar.radio("Page", PAGES)
    if page == "Accounts":
        accounts_page(accounts, events, decisions, mock)
    else:
        placeholder_page(page)


main()
