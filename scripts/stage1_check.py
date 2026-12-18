"""Stage 1 check (task S5): print the metrics for a baseline run, and show that the
same seed gives the same numbers.

    python scripts/stage1_check.py            # default seed
    python scripts/stage1_check.py --seed 7   # any seed
    python scripts/stage1_check.py --json     # also print the metrics JSON

Exit code 0 means the check passed.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.metrics import format_metrics, run_metrics  # noqa: E402
from src.simulator import config, run_simulation  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=config.DEFAULT_SEED)
    parser.add_argument("--json", action="store_true", help="also print the metrics as JSON")
    args = parser.parse_args()

    first = run_metrics(run_simulation(seed=args.seed))
    second = run_metrics(run_simulation(seed=args.seed))
    other = run_metrics(run_simulation(seed=args.seed + 1))

    print("Synthetic data only. Planted behaviors are illustrative.\n")
    print(format_metrics(first))
    if args.json:
        print(json.dumps(first.to_dict(), indent=2))

    same = first.to_dict() == second.to_dict()
    differs = first.to_dict() != other.to_dict()
    print(f"\nSame seed ({args.seed}) twice gives the same numbers: {'PASS' if same else 'FAIL'}")
    print(f"A different seed ({args.seed + 1}) gives different numbers: {'yes' if differs else 'no'}")
    return 0 if same else 1


if __name__ == "__main__":
    raise SystemExit(main())
