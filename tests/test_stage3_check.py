"""Tests for scripts/stage3_check.py (task A5)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from scripts.stage3_check import main, run_stage3_check

ROOT = Path(__file__).resolve().parent.parent


def test_stage3_check_passes_all_requirements(capsys):
    passed, checks = run_stage3_check()
    assert passed is True
    assert len(checks) == 11
    assert all(ok for _, ok, _ in checks)

    code = main()
    out = capsys.readouterr().out
    assert code == 0
    assert "Stage 3 check: PASS" in out


def test_stage3_script_exits_zero_and_prints_pass(tmp_path: Path):
    stdout_path = tmp_path / "stdout.txt"
    stderr_path = tmp_path / "stderr.txt"
    with stdout_path.open("w", encoding="utf-8") as out_f, stderr_path.open("w", encoding="utf-8") as err_f:
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "stage3_check.py")],
            stdout=out_f,
            stderr=err_f,
            text=True,
            cwd=ROOT,
        )
    stdout = stdout_path.read_text(encoding="utf-8")
    stderr = stderr_path.read_text(encoding="utf-8")
    assert result.returncode == 0, stderr
    assert "Stage 3 check: PASS" in stdout
