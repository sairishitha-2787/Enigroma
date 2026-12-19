"""Stage 2 check: retain waves 1 and 2, verify recall isolation and reflect (Vedha)."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.memory.hindsight_memory import (
    account_profile,
    memory_status,
    recall_account,
    reflect_wave,
    retain_events,
)
from src.simulator import config
from src.simulator.waves import run_simulation

DEMO_SET_ACCOUNTS: tuple[str, ...] = (
    "A003", "A005", "A012",  # refused-and-stayed
    "A011", "A034", "A057",  # refused-and-left
    "A017", "A002", "A004", "A006",  # conceded
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Stage 2 memory check.")
    parser.add_argument("--seed", type=int, default=config.DEFAULT_SEED, help="Simulator seed")
    parser.add_argument("--bank", type=str, default=None, help="Override HINDSIGHT_BANK_ID")
    parser.add_argument(
        "--backend",
        choices=["local", "hindsight"],
        default=None,
        help="Override MEMORY_BACKEND env var",
    )
    parser.add_argument(
        "--accounts",
        type=str,
        default=None,
        help="Comma-separated account IDs to check (default: all 60)",
    )
    parser.add_argument(
        "--skip-retain",
        action="store_true",
        help="Skip retain_events and reuse events already in the Hindsight bank",
    )
    parser.add_argument(
        "--demo-set",
        action="store_true",
        help="Use the fixed 10-account demo set",
    )
    parser.add_argument(
        "--skip-reflect",
        action="store_true",
        help="Skip reflect_wave check",
    )
    args = parser.parse_args(argv)

    if args.backend is not None:
        os.environ["MEMORY_BACKEND"] = args.backend

    status = memory_status()
    print(f"Memory backend: {status['backend']} (bank_id={status['bank_id'] or '(unset)'})")

    run = run_simulation(seed=args.seed)
    events = run.memory_events()
    wanted_accounts: list[str] | None = None
    if args.demo_set:
        wanted_accounts = list(DEMO_SET_ACCOUNTS)
        events = [ev for ev in events if ev.account_id in set(wanted_accounts)]
        print(f"Demo set ({len(DEMO_SET_ACCOUNTS)}): {', '.join(DEMO_SET_ACCOUNTS)}")
    elif args.accounts:
        wanted_accounts = [a.strip() for a in args.accounts.split(",") if a.strip()]
        events = [ev for ev in events if ev.account_id in set(wanted_accounts)]
    if args.skip_retain and status["backend"] == "hindsight":
        print(f"Skipping retain (--skip-retain); reusing {len(events)} expected events in bank.")
    else:
        retained = retain_events(events, bank=args.bank)
        print(f"Retained {retained} events from waves 1 and 2.")

    all_passed = True

    def check(name: str, ok: bool, detail: str = "") -> None:
        nonlocal all_passed
        if not ok:
            all_passed = False
        label = "PASS" if ok else "FAIL"
        suffix = f" ({detail})" if detail else ""
        print(f"  [{label}] {name}{suffix}")

    # Pick A017 plus two other accounts (at least one that pushed back)
    if wanted_accounts is not None:
        sample_accounts = list(dict.fromkeys(wanted_accounts))
        all_target_accounts = sample_accounts
    else:
        pushback_accounts = [
            ev.account_id for ev in events if ev.event_type == "pushback" and ev.account_id != "A017"
        ]
        sample_accounts = ["A017", pushback_accounts[0], "A001"]
        sample_accounts = list(dict.fromkeys(sample_accounts))
        all_target_accounts = [f"A{i:03d}" for i in range(1, 61)]

    for aid in sample_accounts:
        expected_texts = [ev.to_retain_text() for ev in events if ev.account_id == aid]
        recalled = recall_account(aid, limit=20, bank=args.bank)
        belongs = all(aid in txt for txt in recalled)
        has_w1 = any("Wave 1" in txt for txt in recalled)
        has_w2 = any("Wave 2" in txt for txt in recalled)
        subset_ok = set(recalled).issubset(set(expected_texts)) and len(recalled) == len(
            set(expected_texts)
        )
        check(
            f"recall({aid}) non-empty & isolated",
            bool(recalled) and belongs and subset_ok,
            f"recalled={len(recalled)}, expected={len(expected_texts)}",
        )
        check(f"recall({aid}) mentions both waves", has_w1 and has_w2)

        pushed = any(ev.account_id == aid and ev.event_type == "pushback" for ev in events)
        if pushed:
            has_pushback = any("pushed back" in txt for txt in recalled)
            has_concession = any("exception" in txt or "trade" in txt for txt in recalled)
            check(
                f"recall({aid}) includes pushback & concession",
                has_pushback and has_concession,
            )

    # All target accounts return non-empty recall
    empty_accounts = [
        aid for aid in all_target_accounts if not recall_account(aid, limit=5, bank=args.bank)
    ]
    check(f"all {len(all_target_accounts)} accounts return non-empty recall", len(empty_accounts) == 0, f"empty={empty_accounts}")

    # Account profile for A017 and all target accounts
    prof_a017 = account_profile("A017", bank=args.bank)
    print("account_profile(A017):")
    print(prof_a017)
    check("account_profile(A017) non-empty", "Account A017 profile" in prof_a017)
    bad_profiles = [
        aid
        for aid in all_target_accounts
        if f"Account {aid} profile" not in account_profile(aid, bank=args.bank)
    ]
    check(f"account_profile works for all {len(all_target_accounts)} accounts", len(bad_profiles) == 0, f"bad={bad_profiles}")

    # Reflect on wave 2 (restricted to wanted_accounts if --accounts is set)
    if args.skip_reflect:
        print("Skipping reflect_wave (--skip-reflect).")
    else:
        if status["backend"] == "hindsight":
            import time
            print("Waiting 65s before reflect_wave so Groq 8,000 TPM window resets...")
            time.sleep(65)
        try:
            try:
                reflection = reflect_wave(2, account_ids=wanted_accounts, bank=args.bank)
            except Exception as exc:
                if "429" in str(exc) or "rate limit" in str(exc).lower():
                    import time
                    time.sleep(25)
                    reflection = reflect_wave(2, account_ids=wanted_accounts, bank=args.bank)
                else:
                    raise
            if "local" in status["backend"].lower():
                print("reflect from local fallback, not Hindsight:")
            else:
                print(f"reflect from {status['backend']}:")
            print(f"  {reflection}")
            check("reflect_wave(2) returned non-empty text", bool(reflection.strip()))
            check("reflect_wave(2) mentions refused accounts", "refused" in reflection.lower())
        except Exception as exc:
            check("reflect_wave(2) returned non-empty text", False, str(exc))

    print(f"Stage 2 check: {'PASS' if all_passed else 'FAIL'}")
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
