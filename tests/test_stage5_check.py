"""The stage 5 check (F5) runs every screen. Skipped when Streamlit is not installed."""

import pytest

pytest.importorskip("streamlit")

from scripts import stage5_check  # noqa: E402


@pytest.mark.parametrize("check", stage5_check.CHECKS, ids=lambda c: c.__name__)
def test_screen_works(check, monkeypatch):
    for name in stage5_check.MODEL_SETTINGS:
        monkeypatch.setenv(name, "")
    assert check()
