"""BUILD 47 tests — candidate (a): transparent=True removed for
the cat window + WS_EX_COMPOSITED in the before_show handler,
b46 TransparencyKey kept.

BUILD 48 UPDATE: Faizan tested BUILD 47 on his PC on
2026-12-11 and it FAILED WORSE (hands vanishing, tail outline
trail, glow, slow loading), so BUILD 48 REVERTS candidate
(a): the b47 handler is no longer registered and
transparent=True is restored. The b47 MODULE unit tests below
(flag, handler, registration mechanics) are unchanged — the
module stays in the repo and stays bundled — but the
jarvis.py wiring assertions now assert the BUILD 48 revert.

Run:  python3 -m unittest discover -s tests -v
Covers: the WS_EX_COMPOSITED flag (GetWindowLongW / SetWindowLongW,
GWL_EXSTYLE=-20, WS_EX_COMPOSITED=0x02000000); the before_show
handler (HWND from native.Handle, flag OR'd in, exstyle before/after
logged, no colour property touched, no Invoke — it runs on the UI
thread); registration on before_show; jarvis.py wiring (BUILD 48
revert: b47 imported but NOT registered, transparent=True
RESTORED on the cat create_window call — the comments
documenting the revert do not count; b46 before_show + loaded
registrations still present; the b46 key logic untouched; the
text window and Settings window creation untouched); the
BUILD 48 marker; the build lists (with the closing quote after
jarvis_build46 present, spike NOT bundled) and README.
No network, no windows, no real Win32/.NET calls.
"""

import sys
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jarvis  # noqa: F401  (importing jarvis must keep working)
import jarvis_build46 as b46
import jarvis_build47 as b47

ROOT = Path(__file__).resolve().parent.parent
JARVIS_SRC = (ROOT / "jarvis.py").read_text(encoding="utf-8")
B47_SRC = (ROOT / "jarvis_build47.py").read_text(encoding="utf-8")


def _cat_window_call():
    """The cat create_window call in _run_mini, with #-comments
    stripped — so a 'transparent=True' found here is the actual
    argument, not the BUILD 48 comment documenting its restore
    (that comment sits between the call's arguments)."""
    mini = JARVIS_SRC[JARVIS_SRC.index("def _run_mini"):]
    start = mini.index('cat = webview.create_window("Dextor"')
    end = mini.index("js_api=api)", start) + len("js_api=api)")
    # Drop full-line comments only (a naive '#' cut would also
    # cut the '#' inside background_color="#000000"). The call
    # has no inline code comments, so this is exact.
    lines = [line for line in mini[start:end].splitlines()
             if not line.lstrip().startswith("#")]
    return "\n".join(lines)


class FakeUser32:
    """Fake user32: models a real window's extended style — a
    per-HWND dict; GetWindowLongW reads it, SetWindowLongW writes
    it. Captures every call."""

    def __init__(self, exstyle=0x00080000):
        # Default: WS_EX_LAYERED set (the b46 key applied) —
        # the flag must be OR'd in WITHOUT clearing other bits.
        self._styles = {}
        self._default = exstyle
        self.calls = []  # ("get"/"set", hwnd, index, [value])

    def GetWindowLongW(self, hwnd, index):
        self.calls.append(("get", hwnd, index))
        return self._styles.get(hwnd, self._default)

    def SetWindowLongW(self, hwnd, index, value):
        self.calls.append(("set", hwnd, index, value))
        self._styles[hwnd] = value
        return value


class FakeHandle:
    """Stand-in for System.IntPtr: ToInt32() returns the HWND."""

    def __init__(self, value, guard=None):
        self._value = value
        self._guard = guard

    def ToInt32(self):
        if self._guard is not None:
            self._guard()
        return self._value


class FakeForm:
    """Minimal fake BrowserForm: only Handle (b47's handler reads
    nothing else — no BackColor, no webview, no Invoke)."""

    def __init__(self, hwnd=12345):
        self.Handle = FakeHandle(hwnd)


class FakeEvent:
    """Mimics pywebview's Event: += adds a handler; set() runs
    them synchronously when should_lock=True (before_show)."""

    def __init__(self, should_lock=False):
        self._items = []
        self._should_lock = should_lock
        self.set_calls = 0

    def __iadd__(self, item):
        self._items.append(item)
        return self

    def set(self, *args, **kwargs):
        self.set_calls += 1
        if self._should_lock:
            for f in self._items:
                f()
        else:
            threading.Thread(
                target=lambda: [f() for f in self._items]).start()


class FakeEvents:
    def __init__(self):
        self.before_show = FakeEvent(should_lock=True)
        self.loaded = FakeEvent(should_lock=False)
        self.shown = FakeEvent(should_lock=False)


class FakeWindow:
    def __init__(self, native=None):
        self.native = native
        self.events = FakeEvents()


class LogCapture:
    """A fake log callable that records every line."""

    def __init__(self):
        self.lines = []

    def __call__(self, line):
        self.lines.append(line)

    def text(self):
        return "\n".join(self.lines)


class TestSetWindowComposited(unittest.TestCase):
    """(a) The flag set: constants + OR-in + read-back."""

    def test_constants(self):
        self.assertEqual(b47.GWL_EXSTYLE, -20)
        self.assertEqual(b47.WS_EX_COMPOSITED, 0x02000000)

    def test_flag_ored_in_and_read_back(self):
        user32 = FakeUser32(exstyle=0x00080000)  # layered, from b46
        log = LogCapture()
        ok, before, after = b47.set_window_composited(
            12345, user32=user32, log=log)
        self.assertTrue(ok)
        self.assertEqual(before, 0x00080000)
        self.assertEqual(after, 0x00080000 | 0x02000000)
        self.assertEqual(user32.calls, [("get", 12345, -20),
                                        ("set", 12345, -20,
                                         0x00080000 | 0x02000000),
                                        ("get", 12345, -20)])
        self.assertIn("before_show: exstyle before=0x00080000 "
                      "after=0x02080000 WS_EX_COMPOSITED set: True",
                      log.text())

    def test_preserves_other_bits(self):
        # The layered bit (b46 key) and every other bit survive.
        user32 = FakeUser32(exstyle=0x00080000 | 0x00040000 | 0x00000008)
        ok, before, after = b47.set_window_composited(12345,
                                                      user32=user32)
        self.assertTrue(ok)
        self.assertEqual(after, 0x02080000 | 0x00080000 | 0x00040000
                         | 0x00000008)

    def test_already_set_is_idempotent(self):
        user32 = FakeUser32(exstyle=0x02080000)
        ok, before, after = b47.set_window_composited(12345,
                                                      user32=user32)
        self.assertTrue(ok)
        self.assertEqual(before, 0x02080000)
        self.assertEqual(after, 0x02080000)

    def test_no_hwnd_returns_false(self):
        log = LogCapture()
        ok, before, after = b47.set_window_composited(
            None, user32=FakeUser32(), log=log)
        self.assertFalse(ok)
        self.assertIsNone(before)
        self.assertIsNone(after)
        self.assertIn("no HWND", log.text())

    def test_no_user32_returns_false(self):
        # On this Linux VM there is no ctypes.windll — the call
        # is unavailable, not an error. Never raises.
        log = LogCapture()
        ok, before, after = b47.set_window_composited(12345, log=log)
        self.assertFalse(ok)
        self.assertIsNone(before)
        self.assertIsNone(after)
        self.assertIn("user32 unavailable", log.text())

    def test_failing_get_returns_false(self):
        class BrokenGet:
            def GetWindowLongW(self, hwnd, index):
                raise RuntimeError("boom")

            def SetWindowLongW(self, hwnd, index, value):
                return value

        log = LogCapture()
        ok, before, after = b47.set_window_composited(
            12345, user32=BrokenGet(), log=log)
        self.assertFalse(ok)
        self.assertIn("set FAILED", log.text())

    def test_failing_set_returns_false(self):
        class BrokenSet:
            def GetWindowLongW(self, hwnd, index):
                return 0x00080000

            def SetWindowLongW(self, hwnd, index, value):
                raise RuntimeError("boom")

        log = LogCapture()
        ok, before, after = b47.set_window_composited(
            12345, user32=BrokenSet(), log=log)
        self.assertFalse(ok)
        self.assertIn("set FAILED", log.text())

    def test_set_not_taking_logs_false(self):
        # SetWindowLongW "succeeds" but the read-back has no flag
        # (e.g. the OS refused it) — ok is False, logged honestly.
        class StubbornUser32:
            def GetWindowLongW(self, hwnd, index):
                return 0x00080000

            def SetWindowLongW(self, hwnd, index, value):
                return value  # pretends to set, changes nothing

        log = LogCapture()
        ok, before, after = b47.set_window_composited(
            12345, user32=StubbornUser32(), log=log)
        self.assertFalse(ok)
        self.assertEqual(before, 0x00080000)
        self.assertEqual(after, 0x00080000)
        self.assertIn("WS_EX_COMPOSITED set: False", log.text())


class TestBeforeShowHandler(unittest.TestCase):
    """(b) The before_show handler: HWND + flag + exact log lines,
    no colour property touched, no Invoke."""

    def _run_handler(self, form=None, user32=None):
        form = form if form is not None else FakeForm()
        user32 = user32 if user32 is not None else FakeUser32()
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b47.make_before_show_handler(window, log=log,
                                               user32=user32)
        handler()
        return form, user32, log

    def test_sets_flag_and_logs_exact_lines_in_order(self):
        form, user32, log = self._run_handler()
        text = log.text()
        lines = [
            "before_show: handler ran",
            "before_show: native found: FakeForm",
            "before_show: HWND=0x3039",
            "before_show: exstyle before=0x00080000 after=0x02080000 "
            "WS_EX_COMPOSITED set: True",
        ]
        pos = -1
        for line in lines:
            self.assertIn(line, text)
            self.assertGreater(text.index(line), pos,
                               "line out of order: %s" % line)
            pos = text.index(line)

    def test_touches_no_colour_property(self):
        # The handler must not disturb the b46 key: it reads
        # Handle only. Assert the handler BODY (past its
        # docstring, which names the properties in prose) never
        # mentions a colour property.
        src = B47_SRC[B47_SRC.index("def make_before_show_handler"):]
        src = src[src.index("def handler():"):]
        src = src[:src.index("def register_before_show")]
        self.assertNotIn("BackColor", src)
        self.assertNotIn("TransparencyKey", src)
        self.assertNotIn("DefaultBackgroundColor", src)
        self.assertNotIn("_run_on_ui_thread", src)
        self.assertNotIn("Invoke(", src)

    def test_handler_native_none_logs_and_returns(self):
        window = FakeWindow(native=None)
        log = LogCapture()
        handler = b47.make_before_show_handler(window, log=log,
                                               user32=FakeUser32())
        handler()  # must not raise
        self.assertIn("before_show: native is None", log.text())

    def test_handler_no_hwnd_logs_and_returns(self):
        form = FakeForm()
        form.Handle = None  # Handle is None -> no HWND
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b47.make_before_show_handler(window, log=log,
                                               user32=FakeUser32())
        handler()  # must not raise
        self.assertIn("before_show: HWND unavailable", log.text())

    def test_handler_no_user32_logs_and_continues(self):
        # Not Windows: the flag cannot be set, but the handler
        # logs it and returns (never raises, never blocks).
        window = FakeWindow(native=FakeForm())
        log = LogCapture()
        handler = b47.make_before_show_handler(window, log=log,
                                               user32=None)
        handler()  # must not raise
        self.assertIn("user32 unavailable", log.text())

    def test_handler_never_raises_on_garbage(self):
        log = LogCapture()

        class BadWindow:
            @property
            def native(self):
                raise RuntimeError("native boom")

        handler = b47.make_before_show_handler(BadWindow(), log=log,
                                               user32=FakeUser32())
        handler()  # must not raise
        self.assertIn("before_show: native lookup FAILED", log.text())

    def test_handler_runs_on_before_show_event(self):
        # Firing the fake before_show event (should_lock=True, so
        # synchronously, like the real UI thread) runs the
        # handler and sets the flag.
        user32 = FakeUser32()
        window = FakeWindow(native=FakeForm())
        log = LogCapture()
        b47.register_before_show(window, log=log, user32=user32)
        window.events.before_show.set()
        self.assertIn("before_show: exstyle before=0x00080000 "
                      "after=0x02080000 WS_EX_COMPOSITED set: True",
                      log.text())


class TestRegisterBeforeShow(unittest.TestCase):
    def test_registered_on_before_show_not_shown_or_loaded(self):
        window = FakeWindow(native=FakeForm())
        log = LogCapture()
        handler = b47.register_before_show(window, log=log,
                                           user32=FakeUser32())
        self.assertIsNotNone(handler)
        self.assertIn(handler, window.events.before_show._items)
        self.assertNotIn(handler, window.events.shown._items)
        self.assertNotIn(handler, window.events.loaded._items)
        self.assertIn("before_show: handler registered", log.text())

    def test_register_no_events_returns_none(self):
        log = LogCapture()
        self.assertIsNone(b47.register_before_show(object(), log=log,
                                                   user32=FakeUser32()))
        self.assertIn("before_show: registration FAILED", log.text())

    def test_register_no_before_show_returns_none(self):
        class NoBeforeShow:
            def __init__(self):
                self.native = FakeForm()
                self.events = FakeEvents()
                del self.events.before_show

        log = LogCapture()
        self.assertIsNone(b47.register_before_show(NoBeforeShow(),
                                                   log=log,
                                                   user32=FakeUser32()))
        self.assertIn("before_show: registration FAILED", log.text())


class TestJarvisWiring(unittest.TestCase):
    """(c) BUILD 48 revert wiring: jarvis.py imports b47 but
    does NOT register its handler; transparent=True is RESTORED
    on the cat create_window call (exact BUILD 46 config); the
    b46 key logic is untouched."""

    def _mini(self):
        mini = JARVIS_SRC[JARVIS_SRC.index("def _run_mini"):]
        mini = mini[:mini.index("def _run_headless")]
        return mini

    def test_imports_b47(self):
        self.assertIn("import jarvis_build47 as b47", JARVIS_SRC)

    def test_b47_not_registered_build48_revert(self):
        # BUILD 48: candidate (a) failed on Faizan's PC
        # (2026-12-11: hands vanishing, tail trail) — the b47
        # WS_EX_COMPOSITED handler must NOT be registered. The
        # b46 handlers stay, before webview.start().
        mini = self._mini()
        self.assertNotIn("b47.register_before_show", JARVIS_SRC)
        self.assertNotIn("_b47_log", JARVIS_SRC)
        self.assertIn("b46.register_before_show(cat, log=_b46_log)",
                      mini)
        self.assertLess(
            mini.index("b46.register_before_show(cat, log=_b46_log)"),
            mini.index("\n    webview.start()"))
        self.assertLess(
            mini.index("b46.register_loaded(cat, log=_b46_log)"),
            mini.index("\n    webview.start()"))

    def test_b47_log_area_removed_build48(self):
        # BUILD 48: no BUILD47 log area remains (handler
        # unregistered); the BUILD48 ready-gate area replaces it.
        mini = self._mini()
        self.assertNotIn('log_error("BUILD47", line)', mini)
        self.assertIn('log_error("BUILD48", line)', mini)

    def test_transparent_restored_on_cat_window_call(self):
        # BUILD 48 revert: transparent=True is BACK on the cat
        # create_window call (exact BUILD 46 config). The
        # BUILD 48 comments documenting the revert do not
        # count (the helper strips them).
        call = _cat_window_call()
        self.assertIn("transparent=True", call)
        # ...while the rest of the call is unchanged.
        self.assertIn("frameless=True", call)
        self.assertIn("on_top=True", call)
        self.assertIn("shadow=False", call)
        self.assertIn('background_color="#000000"', call)
        self.assertNotIn('background_color="#FFFFFF"', call)

    def test_b46_handlers_still_registered(self):
        # The b46 TransparencyKey handlers are UNCHANGED — the
        # key stays exactly as BUILD 46 set it.
        mini = self._mini()
        self.assertIn("b46.register_before_show(cat, log=_b46_log)", mini)
        self.assertIn("b46.register_loaded(cat, log=_b46_log)", mini)
        self.assertIn("import jarvis_build46 as b46", JARVIS_SRC)
        self.assertIn("b46.log_pywebview_version(_b46_log)", JARVIS_SRC)

    def test_b46_key_logic_untouched(self):
        # No b47 edit to the key: jarvis.py still sets the key
        # only through b46 — there is no direct native assignment
        # anywhere in jarvis.py (the key lives in jarvis_build46).
        self.assertEqual(b46.MAGENTA_ARGB, (255, 0, 255))
        self.assertIn("import jarvis_build46 as b46", JARVIS_SRC)
        self.assertNotIn("native.TransparencyKey", JARVIS_SRC)
        self.assertNotIn("native.BackColor", JARVIS_SRC)

    def test_text_window_creation_untouched(self):
        mini = self._mini()
        self.assertIn('webview.create_window("Dextor — text", '
                      'url=text_url, width=340,', mini)
        self.assertIn("height=150, frameless=True, on_top=True,", mini)

    def test_no_dwm_glass_reintroduced(self):
        # BUILD 45 glass is exhausted — no glass call may return.
        self.assertNotIn("DwmExtendFrameIntoClientArea", JARVIS_SRC)
        self.assertNotIn("b45.register_before_show", JARVIS_SRC)
        self.assertNotIn("b45.register_loaded", JARVIS_SRC)

    def test_no_key_colour_switch(self):
        # Magenta stays — the flicker is not caused by the colour
        # value, and no other key colour may appear in jarvis.py.
        self.assertNotIn("0x00FF00", JARVIS_SRC)
        self.assertNotIn("#00FF00", JARVIS_SRC)
        self.assertNotIn("lime", JARVIS_SRC.lower())


class TestMarker(unittest.TestCase):
    """(d) BUILD 48 marker in the mini title + Settings list."""

    def test_mini_title_build48(self):
        mini = (ROOT / "dextor-mini.html").read_text(encoding="utf-8")
        self.assertIn('<span class="build-tag">BUILD 50</span>', mini)
        self.assertNotIn('<span class="build-tag">BUILD 47</span>', mini)
        self.assertNotIn('<span class="build-tag">BUILD 46</span>', mini)

    def test_settings_list_starts_build48(self):
        hud = (ROOT / "jarvis-hud.html").read_text(encoding="utf-8")
        for line in (b47.SETTINGS_BUILD47_LINE, b47.SETTINGS_BUILD46_LINE,
                     b47.SETTINGS_BUILD45_LINE, b47.SETTINGS_BUILD44_LINE,
                     b47.SETTINGS_BUILD43_LINE, b47.SETTINGS_BUILD42_LINE,
                     b47.SETTINGS_BUILD41_LINE, b47.SETTINGS_BUILD40_LINE,
                     b47.SETTINGS_BUILD39_LINE, b47.SETTINGS_BUILD38_LINE):
            self.assertIn(line, hud)
        self.assertLess(hud.index("BUILD 50"), hud.index("BUILD 49"))
        self.assertLess(hud.index("BUILD 49"), hud.index("BUILD 48"))
        self.assertLess(hud.index("BUILD 48"), hud.index("BUILD 47"))
        self.assertLess(hud.index("BUILD 47"), hud.index("BUILD 46"))
        self.assertLess(hud.index("BUILD 46"), hud.index("BUILD 45"))
        self.assertLess(hud.index("BUILD 45"), hud.index("BUILD 44"))
        self.assertLess(hud.index("BUILD 44"), hud.index("BUILD 43"))
        self.assertLess(hud.index("BUILD 43"), hud.index("BUILD 42"))
        self.assertLess(hud.index("BUILD 42"), hud.index("BUILD 41"))

    def test_marker_text_is_honest(self):
        # The marker must NOT claim the flicker is fixed: it says
        # candidate (a) + hypothesis test + the NO-GO that led here.
        self.assertIn("BUILD 47", b47.BUILD47_MARKER)
        self.assertIn("WS_EX_COMPOSITED", b47.BUILD47_MARKER)
        self.assertIn("10-15%", b47.BUILD47_MARKER)
        self.assertIn("NO-GO", b47.BUILD47_MARKER)
        self.assertNotIn("fixed", b47.BUILD47_MARKER.lower())


class TestBuildListsAndReadme(unittest.TestCase):
    """(e) Build lists bundle b47 (quote intact) and keep 38-46;
    the spike stays standalone, NOT bundled."""

    def test_build_lists_include_b47(self):
        for fname in ("appveyor.yml", "build.bat",
                      ".github/workflows/build-exe.yml"):
            text = (ROOT / fname).read_text(encoding="utf-8")
            self.assertIn("jarvis_build47.py;.", text, fname)
            self.assertIn("--hidden-import jarvis_build47", text, fname)
            # The BUILD 43 lesson: the closing quote after
            # jarvis_build46.py;. MUST be present, or the whole
            # PyInstaller command breaks (BUILD 43 build failed).
            self.assertIn(
                '--add-data "jarvis_build46.py;." '
                '--add-data "jarvis_build47.py;."', text, fname)
            # All earlier builds are still bundled too.
            for b in ("jarvis_build38", "jarvis_build39",
                      "jarvis_build40", "jarvis_build41",
                      "jarvis_build42", "jarvis_build43",
                      "jarvis_build44", "jarvis_build45",
                      "jarvis_build46"):
                self.assertIn(b, text, f"{b} missing from {fname}")

    def test_spike_not_bundled(self):
        # spike_composition.py is a standalone Windows test script,
        # NOT part of the exe — it must appear in NO build list.
        for fname in ("appveyor.yml", "build.bat",
                      ".github/workflows/build-exe.yml"):
            text = (ROOT / fname).read_text(encoding="utf-8")
            self.assertNotIn("spike_composition", text, fname)

    def test_readme_mentions_build47_honestly(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("BUILD 47", text)
        self.assertIn("candidate (a)", text)
        self.assertIn("NO-GO", text)
        self.assertIn("10-15%", text)
        self.assertIn("WS_EX_COMPOSITED", text)


if __name__ == "__main__":
    unittest.main()
