# Memory Layer Notes (M1: Hindsight Client Verification)

Verified against the installed `hindsight-client` package (`1.3.3`).

## Installed Client & Constructor

- **Package**: `hindsight-client==1.3.3`
- **Class**: `from hindsight_client import Hindsight`
- **`Hindsight.__init__`**:
  ```python
  (
      self,
      base_url: str,
      api_key: str | None = None,
      timeout: float = 300.0,
      user_agent: str | None = None,
      max_attempts: int = 3,
      rest_client: typing.Any | None = None,
  )
  ```

## Method Signatures (All Synchronous, `async=False`)

### 1. `Hindsight.retain`
```python
(
    self,
    bank_id: str,
    content: str | list[dict[str, typing.Any]],
    timestamp: datetime.datetime | str | None = None,
    context: str | None = None,
    document_id: str | None = None,
    metadata: dict[str, str] | None = None,
    entities: list[dict[str, str]] | None = None,
    resolve_entities: bool | None = None,
    tags: list[str] | None = None,
    update_mode: str | None = None,
    retain_async: bool = False,
    operation_id: str | None = None,
    observation_scopes: Union[Literal['per_tag', 'combined', 'all_combinations', 'shared'], list[list[str]], NoneType] = None,
    strategy: str | None = None,
) -> hindsight_client_api.models.retain_response.RetainResponse
```
- **Used for**: `retain_event(event, bank)`
- **Why**: Passes `bank_id`, `content=event.to_retain_text()`, `timestamp=event.date`, `context="price increase wave history"`, `document_id=event.event_id` (prevents duplicates on re-ingestion), and `tags=[f"account:{event.account_id}", f"wave:{event.wave}"]`. All of these parameters are confirmed present.

### 2. `Hindsight.recall`
```python
(
    self,
    bank_id: str,
    query: str,
    types: list[str] | None = None,
    max_tokens: int = 4096,
    budget: str = 'mid',
    trace: bool = False,
    query_timestamp: str | None = None,
    include_entities: bool = False,
    max_entity_tokens: int = 500,
    include_chunks: bool = False,
    max_chunk_tokens: int = 8192,
    include_source_facts: bool = False,
    max_source_facts_tokens: int = 4096,
    tags: list[str] | None = None,
    tags_match: Literal['any', 'all', 'any_strict', 'all_strict', 'exact'] = 'any',
    tag_groups: list[dict[str, typing.Any]] | None = None,
    prefer_observations: bool | None = None,
    rerank: dict[str, bool | None] | None = None,
    min_scores: dict[str, float] | None = None,
    temporal_window: dict[str, typing.Any] | None = None,
) -> hindsight_client_api.models.recall_response.RecallResponse
```
- **Return shape**: `RecallResponse` with fields `['results', 'trace', 'entities', 'chunks', 'source_facts', 'source_facts_truncated']`. Each item in `results` is a `RecallResult` with fields `['id', 'text', 'type', 'entities', 'context', 'occurred_start', 'occurred_end', 'mentioned_at', 'document_id', 'metadata', 'chunk_id', 'tags', 'source_fact_ids', 'proof_count', 'scores', 'attachments']`. The memory text lives in `item.text`.
- **Used for**: `recall_account(account_id, query, limit, bank)`
- **Why**: Passes `bank_id`, `query`, `tags=[f"account:{account_id}"]`, and `tags_match="any"`. Results are post-filtered by `account_id` (or its tag) and deduplicated, then sliced to `limit`.

### 3. `Hindsight.reflect`
```python
(
    self,
    bank_id: str,
    query: str,
    budget: str = 'low',
    context: str | None = None,
    max_tokens: int | None = None,
    response_schema: dict[str, typing.Any] | None = None,
    tags: list[str] | None = None,
    tags_match: Literal['any', 'all', 'any_strict', 'all_strict', 'exact'] = 'any',
    include_facts: bool = False,
    include_tool_calls: bool = False,
    include_tool_call_output: bool = True,
    tag_groups: list[dict[str, typing.Any]] | None = None,
    apply_all_directives: bool = False,
    fact_types: list[str] | None = None,
    exclude_mental_models: bool = False,
    exclude_mental_model_ids: list[str] | None = None,
    reflect_search_observations_max_tokens: int | None = None,
    reflect_search_observations_include_entities: bool | None = None,
    abstain: bool = False,
    reflect_search_mental_models_max_tokens: int | None = None,
) -> hindsight_client_api.models.reflect_response.ReflectResponse
```
- **Return shape**: `ReflectResponse` with fields `['text', 'abstained', 'based_on', 'structured_output', 'structured_output_error', 'usage', 'trace']`. The plain text summary lives in `response.text`.
- **Used for**: `reflect_wave(wave, account_ids, bank)`
- **Why**: Passes `bank_id`, `query` (asking what wave N taught about pushback reasons, concessions, and outcomes), and when `account_ids` is provided, `tags=[f"account:{aid}" for aid in account_ids]` with `tags_match="any"`.

## Real Hindsight run

- **Date**: 2026-12-19
- **Bank**: `artemis-demo-1` (`https://api.hindsight.vectorize.io`)
- **Result**: **BLOCKED / FAILED (HTTP 402 Payment Required)**
  - `retain_events` authenticated successfully and reached `artemis-demo-1`, but failed fast on the first event (`W1-A001-01`) with `RuntimeError: Retain failed for event W1-A001-01 with HTTP 402 (non-retryable).` (`Insufficient credits. Please add credits to continue.`, balance `$0.00`).
  - `recall_account`, `account_profile`, and `reflect_wave` were not reached.
  - Differs from `LocalBackend` (`local fallback, not Hindsight`), which runs in-memory without credits or network.

## M4 research

Verified against installed `hindsight-client==1.3.3` (`Hindsight` class). All methods below are **synchronous** (`async=False`), with `a*` async counterparts also available.

### Mental Model Methods in `Hindsight` (`hindsight-client==1.3.3`)

- **Create**: `create_mental_model(self, bank_id: str, name: str, source_query: str, tags: list[str] | None = None, max_tokens: int | None = None, trigger: dict[str, Any] | None = None, id: str | None = None)`
  - Return type annotation: `<class 'inspect._empty'>` (exact response object fields **UNCONFIRMED** without a live call).
- **Refresh**: `refresh_mental_model(self, bank_id: str, mental_model_id: str, mode: Optional[Literal['full']] = None)`
  - Return type annotation: `<class 'inspect._empty'>` (**UNCONFIRMED**).
- **Read**: `get_mental_model(self, bank_id: str, mental_model_id: str, detail: Optional[Literal['basic', 'metadata', 'content', 'full']] = None)`
  - Return type annotation: `<class 'inspect._empty'>` (**UNCONFIRMED**).
- **Other related methods**: `list_mental_models`, `search_mental_models`, `update_mental_model`, `clear_mental_model`, `delete_mental_model`, `dry_run_refresh_mental_model`, `get_mental_model_history`.
- **Credit usage**: **UNCONFIRMED** — `/billing` on Hindsight Cloud lists Retain (`$10.00 / M`), Recall (`$0.75 / M`), and Reflect (`$0.05 / call`), but does not list mental model pricing/credits separately.
- **Alternative if mental models are unavailable or blocked by credits**: Build `account_profile(account_id: str, bank: str | None = None) -> str` from `recall_account(account_id, ...)` + `reflect` (or `LocalBackend` summary labeled `"local fallback, not Hindsight"`), which uses only confirmed calls.

### Local Hindsight Server Run (`http://localhost:8888`, `hindsight-all==1.3.3`)

- **Date**: 2026-12-19
- **Server**: `hindsight-api.exe --host 127.0.0.1 --port 8888` (from `.venv-hindsight`, not in `requirements.txt`), `pg0` embedded PostgreSQL, local embeddings/reranker, `/health` returned `{"status":"healthy","database":"connected"}`.
- **Model 1 (`openai/gpt-oss-120b`)**: Server startup logged `Error code: 400 - service_tier auto is not available for this org`.
- **Model 2 (`qwen/qwen3-32b`)**: `python scripts/stage2_check.py --backend hindsight --accounts A003,A011,A017` failed on `W1-A003-01` with `HTTP 500`: `NotFoundError: Error code: 404 - The model qwen/qwen3-32b does not exist or you do not have access to it.`
- **Token/time cost estimate**: Cannot be measured from this run because `retain_events` failed on the first event before any Groq completion succeeded.
- **Model 1 with `HINDSIGHT_API_LLM_GROQ_SERVICE_TIER=on_demand` (`openai/gpt-oss-120b`)**:
  - `W1-A003-01` and `W1-A003-02` **succeeded**.
  - `W1-A003-03` failed with `HTTP 500` wrapping Groq `429` (`Limit 8000 TPM, Used 7378, Requested 3922. Please try again in 24.75s`).
  - **Cost estimate for 267 events**: ~3,922 tokens/retain × 267 ≈ 1.05M tokens (~5.2× Groq's 200k TPD free daily limit) and ~134 minutes at 2 retains/min (8,000 TPM).
- **Subset run (`python scripts/stage2_check.py --backend hindsight --accounts A003,A011,A017`, elapsed `512.5s`)**:
  - **Retain**: Retained all **15 events** (`A003`, `A011`, `A017`) with 30s pacing and `429` retry/backoff.
  - **Recall**: All 3 accounts returned non-empty, account-isolated results (`A003`: 6, `A011`: 3, `A017`: 6). Unlike `LocalBackend` (which returns exact `Event.to_retain_text()` lines), Hindsight returned **rewritten fact lines** with `| When: ... | Involving: ...` metadata.
  - **`account_profile(A017)`**: `Parsed 0 event line(s); 6 unparsed line(s) listed verbatim.` under `Other recalled memory:`.
  - **`reflect_wave(2, account_ids=['A003', 'A011', 'A017'])`**: Failed with `HTTP 500` wrapping Groq `429` (`Limit 8000 TPM, Used 5545, Requested 5118. Please try again in 19.9725s`).
  - **Known limitation (Groq free tier)**: ~3,900 tokens/retain, 8,000 TPM, ~200,000 TPD (~50 retains/day). The full 267-event retain was **NOT** run.
- **Subset run with `include_chunks=True` and `--skip-retain` (`python scripts/stage2_check.py --backend hindsight --accounts A003,A011,A017 --skip-retain`, elapsed `318.6s`)**:
  - **Parsing path**: `HindsightBackend.recall` passes `include_chunks=True` and reads `chunks[item.chunk_id].text`, returning the exact original `Event.to_retain_text()` lines.
  - **Recall**: `A003` (6/6), `A011` (3/3), `A017` (6/6) all passed `non-empty & isolated`.
  - **`account_profile(A017)`**: `Parsed 6 event line(s); 0 unparsed line(s) listed verbatim.`
  - **`reflect_wave(2, account_ids=['A003', 'A011', 'A017'])`**: Failed after 7 attempts (`HTTP 500` wrapping Groq `429` rate limit).
  - **Not verified**: The full 267-event retain was **NOT** run.
- **Low-cost `reflect_wave(2, account_ids=["A003"])` attempt** (`budget="low"`, `max_tokens=256`, `exclude_mental_models=True`, after 90s wait):
  - Failed after 7 attempts with `HTTP 500` wrapping Groq `429` (`scope=reflect_tool_call`, `Limit 8000 TPM, Used 7281, Requested 4584`).

## Known limitations

- `reflect_wave` works as a function (and is verified on `LocalBackend` and with a fake `Hindsight` client), but could not be verified on the Groq free tier due to the 8,000 tokens-per-minute (TPM) limit (`reflect_tool_call` exceeds 8,000 TPM even for a single account with `budget="low"`).
- The live agent path uses `recall_account` and `account_profile` only.
- **10-account `--demo-set` pre-fill (`A003, A005, A012, A011, A034, A057, A017, A002, A004, A006`)**:
  - `python scripts/retain_waves.py --backend hindsight --demo-set`: retained **54 events** across **10 accounts** in `artemis-demo-1` (`28m16s` with 30s pacing and `429` retry/backoff).
  - `python scripts/stage2_check.py --backend hindsight --demo-set --skip-retain --skip-reflect`: all 10 accounts returned exact event counts (`A003`: 6, `A005`: 6, `A012`: 6, `A011`: 3, `A034`: 3, `A057`: 6, `A017`: 6, `A002`: 6, `A004`: 6, `A006`: 6), and `account_profile` parsed 100% of lines (`0 unparsed`) for all 10 accounts.
  - Remaining 50 accounts (213 events) are not yet retained in `artemis-demo-1`.
