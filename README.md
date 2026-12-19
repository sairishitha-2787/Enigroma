# Price Realization Memory

Built by team **Artemis 1896**.

An agent that runs a price-increase wave account by account and remembers how each customer reacted to past
increases and exceptions, so it can decide per account whether to **hold**, offer a **trade**, or grant a
**bounded exception** with an expiry. A manager approves exceptions above a limit, and every price change is logged.

All data is synthetic. The customer behaviors in the simulator are illustrative, not measured.

## Status

| Stage | What | Owner | State |
| --- | --- | --- | --- |
| Day 1 | Contracts (K1), repo starter (K2), mock data (K5) | Samith, Snehitha | Draft ready, confirm on day 1 |
| 1 | Simulator and metrics (S1 to S5) | Rishitha | Check passes |
| 2 | Memory layer, Hindsight (M1 to M5) | Vedha | Stubs in `src/memory/` |
| 3 | Agent (A1 to A5) | Karthik | A1 prompt and schema in review |
| 4 | Approval and audit log (B1 to B5) | Samith | B1 to B3 and B5 in review, check passes |
| 5 | Interface (F1 to F5) | Snehitha | F1 shell in review, reads `data/mock/` |
| 6 | Evaluation (E1, E2) | Rishitha | Not started |

## Setup

Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then fill in your own keys; .env is never committed
```

## Run

```bash
pytest                              # all tests
python scripts/stage1_check.py      # stage 1 check: baseline metrics, same seed gives same numbers
python scripts/stage1_check.py --seed 7 --json
python scripts/stage4_check.py      # stage 4 check: approvals and audit log
streamlit run src/app/streamlit_app.py   # interface
python scripts/make_mock_data.py    # rewrite data/mock/ from the simulator
```

## Layout

```
src/
  contracts.py   # shared data shapes (K1): Account, Event, Decision, metrics, approval, audit log
  simulator/     # accounts, planted behaviors, customer response model, wave runner, baseline policy
  memory/        # Hindsight wrapper: retain_event, recall_account, reflect_wave (stubs until M2)
  agent/         # decision logic, prompts, structured output
  approval/      # approval queue and audit log
  metrics/       # realization rate and the other measures
  app/           # interface
scripts/         # stage1_check.py, make_mock_data.py
tests/
data/            # generated synthetic data only; data/mock/ is for building the UI
docs/            # CONTRACTS.md, DEFAULTS.md, later the demo script and drafts
```

## Read first

- `docs/CONTRACTS.md`: the shapes every module shares. Draft until the team confirms it.
- `docs/DEFAULTS.md`: the simulator choices the brief left open.
- `docs/APPROVAL.md`: the agent prompt, approval workflow and app shell, with open choices.
- `AGENTS.md`: rules for anyone, person or AI assistant, writing code here.

## Rules

- No API keys in the repo. Keys live in `.env`, which is git-ignored. `.env.example` has empty values.
- Synthetic data only. Never claim real customers or real-world results.
- Report only what the evaluation produces. The memory-agent numbers in `data/mock/` are placeholders.
- Every proposed or executed price change is logged; exceptions above the limit wait for manager approval.

## Team

| Role | Member |
| --- | --- |
| Simulator and metrics | Rishitha |
| Memory layer (Hindsight) | Vedha |
| Agent (LLM and prompts) | Karthik |
| Backend: approval and audit | Samith |
| Frontend and demo | Snehitha |

## Push to GitHub

This folder is already a git repo with one commit on `main`. Create an empty repo on GitHub
(no README, no license, no .gitignore, since these are here), then:

```bash
git remote add origin https://github.com/<owner>/<repo-name>.git
git push -u origin main
```

## License

MIT. See `LICENSE`.
