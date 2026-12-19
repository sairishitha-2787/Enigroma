"""A small stand-in for the streamlit module, so the app's pages can be run in tests
without Streamlit installed. It records calls and returns simple widget values."""

from __future__ import annotations

import types
from typing import Any


class Rerun(Exception):
    """What st.rerun() does: stop this pass so the script can be run again."""


class FakeStreamlit(types.ModuleType):
    def __init__(self, page: str = "Accounts", inputs: dict[str, str] | None = None,
                 buttons: set[str] | None = None, session_state: dict[str, Any] | None = None) -> None:
        super().__init__("streamlit")
        self.page = page
        self.inputs = inputs or {}
        self.buttons = buttons or set()
        self.session_state = session_state if session_state is not None else {}
        self.calls: list[tuple[str, tuple, dict]] = []
        self.sidebar = self

    # decorators
    def cache_data(self, fn=None, **_):
        return fn if fn is not None else (lambda f: f)

    cache_resource = cache_data

    def rerun(self):
        raise Rerun

    # layout
    def columns(self, spec, **_):
        n = spec if isinstance(spec, int) else len(spec)
        return [self for _ in range(n)]

    def expander(self, *a, **k):
        self.calls.append(("expander", a, k))
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    # widgets
    def radio(self, label, options, **_):
        return self.page

    def selectbox(self, label, options, index=0, key=None, **_):
        self.calls.append(("selectbox", (label, list(options)), {"key": key}))
        return list(options)[index]

    def multiselect(self, label, options, default=None, **_):
        return list(default or [])

    def text_input(self, label, key=None, **_):
        return self.inputs.get(key or label, "")

    def button(self, label, key=None, **_):
        self.calls.append(("button", (label,), {"key": key}))
        return (key or label) in self.buttons

    # everything else just records the call
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)

        def record(*a, **k):
            self.calls.append((name, a, k))

        return record

    def called(self, name: str) -> list[tuple[tuple, dict]]:
        return [(a, k) for n, a, k in self.calls if n == name]

    def text_of(self, *names: str) -> str:
        return "\n".join(str(a[0]) for n, a, _ in self.calls if n in names and a)
