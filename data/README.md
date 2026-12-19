# data/

Generated synthetic data only. No real customers or users.

- `mock/`: files for building the interface before the live pieces exist. Regenerate with
  `python scripts/make_mock_data.py`. Files marked `"mock": true` are placeholders, not agent output and not results.
- Evaluation output (E2) goes here too, in `data/eval_wave3.json`. The wave chart (F4) reads that file
  (`RESULTS_FILE` in `src/app/views.py`): `{"memory_agent": RunMetrics.to_dict(), "baseline": ...}`.
  Until it exists the chart shows the baseline only, and a file marked `"mock": true` is never plotted.
  `scripts/run_eval.py` writes it, with wave 3 detail by planted behavior and the memory backend used.
