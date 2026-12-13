"""The Start screen offers no "postpone" control.

LearnLoop has no backing behaviour for postponing a session (no reminder, no
deferred start, no sidecar method), so neither surface may offer the control: a
desktop "postpone" button with no handler, or a TUI "Postpone 1h" that flashes
"Session postponed 1h." while doing nothing, would mislead.
The desktop half is covered by ``apps/learnloop-tauri/src/screens/StartScreen.test.tsx``.
"""

from __future__ import annotations

import asyncio

import pytest

pytest.importorskip("textual")  # the TUI needs the optional `tui` extra

from learnloop.tui.app import LearnLoopApp
from learnloop.tui.screens.start import StartScreen

from tests.helpers import create_basic_vault


def test_tui_start_screen_offers_no_postpone_it_cannot_honour(tmp_path):
    async def scenario() -> None:
        vault_root = tmp_path / "vault"
        create_basic_vault(vault_root)
        app = LearnLoopApp(vault_root)

        async with app.run_test() as pilot:
            await pilot.pause()
            assert isinstance(app.screen, StartScreen)
            assert not app.screen.query("#postpone-button")
            await pilot.press("p")
            await pilot.pause()
            # No "Session postponed" claim for a postponement that never happens.
            assert not any("postponed" in str(note.message).lower() for note in app._notifications)

    asyncio.run(scenario())
    assert all(binding[1] != "postpone" for binding in StartScreen.BINDINGS)
