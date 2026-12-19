# Agent prompt, approval and app shell (A1, B1 to B3, B5, F1)

**Status: in review.** Built on a branch for the owners to check: Karthik (A1), Samith (B1 to B3, B5),
Snehitha (F1). All data is synthetic. Nothing here calls a model or needs a key.

## A1: decision prompt and JSON schema (`src/agent/`)

- `build_decision_prompt(account_public, pushback, recalled_memories, wave)` returns system and user text
  (and `.messages()`). It refuses an account dict that still has `planted_behavior`.
- `DECISION_JSON_SCHEMA` is the fixed Decision shape as JSON Schema, for structured output.
- `parse_decision(reply)` strips a code fence, parses the JSON and lists every problem
  (`validate_decision()`, which also checks that `needs_approval` matches the 2.0-point limit, plus: `account_id` must match).
- `build_retry_prompt(reply, problems)` is the follow-up message for the A3 retry loop.

Open for Karthik: default expiry 6 months after the wave and at most 12 (`DEFAULT_EXPIRY_MONTHS`,
`MAX_EXPIRY_MONTHS` in `prompts.py`), and the wording of rule 5 ("prefer the smallest concession").

## B1 to B3: approval queue, audit log, concession ledger (`src/approval/`)

`ApprovalService` runs the workflow and stores everything in one JSON file (pass `path=None` to keep it in memory).
Suggested path: `data/runs/approval_store.json` (git-ignored).

| Proposal | What happens | Audit entries |
| --- | --- | --- |
| hold, or a trade with no exception | executed at once | proposed, executed |
| exception at or under 2.0 points | approval record approved by `system`, then executed | proposed, approval_requested, approved, executed |
| exception above 2.0 points | waits in the queue | proposed, approval_requested |
| manager approves | executed, concession added to the ledger | approved, executed |
| manager rejects | not executed; the agent can propose again (for example a hold) | rejected |

A decision whose `needs_approval` does not match the limit is refused by `propose()`.
`execute()` raises `ApprovalRequired` for any exception without an approved record. Every executed exception
or trade gets a ledger entry (`CON-W3-A017`): size in points, trade offer, reason, expiry date, approval id,
and an outcome (`open`, `accepted`, `account_lost`, `expired`, `renewed`, `withdrawn`) set with `record_outcome()`.
`ledger.expiring_between(start, end)` gives the re-pricing notice list.

Open for Samith:
1. Exceptions at or under the limit get a record approved by `system`, so the rule "no exception executes without
   an approval record" holds for every exception. The other reading is that small exceptions need no record at all.
2. `ConcessionEntry` lives in `src/approval/ledger.py`, not in `src/contracts.py`. Move it there if the UI needs it.
3. B4 (approval events into memory) is not built.

## B5: stage 4 check

```bash
python scripts/stage4_check.py
```

It checks the mock files in `data/mock/`, runs the wave 3 baseline decisions and the mock decisions through
`ApprovalService` with a scripted manager, saves and reloads the store, and confirms that executing a pending
exception is refused. The rules themselves are `check_stage4()` in `src/approval/checks.py`.

## F1: Streamlit shell (`src/app/`)

```bash
pip install -r requirements.txt
streamlit run src/app/streamlit_app.py
```

The Accounts page lists the 60 synthetic accounts from `data/mock/` with segment and search filters, and shows
one account's past events and its mock wave 3 proposal. Proposals, Approvals and Wave chart are placeholders
for F2 to F4. `src/app/data.py` holds the loaders and has its own tests, which do not need Streamlit.
