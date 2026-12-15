"""BUILD 44 tests — UI-thread-only WebView2 access in the loaded handler.

Run:  python3 -m unittest discover -s tests -v
Covers: the loaded handler never touches `native.webview` or
`DefaultBackgroundColor` on the background thread (proved with a
thread-guarded fake form whose `webview` property RAISES when
touched off the UI thread — the handler still completes and logs
both ARGB values, i.e. all webview access went through Invoke);
the handler logs ARGB before/after for BOTH BackColor and
DefaultBackgroundColor (Transparent after re-set); the handler is
defensive (native None / missing webview / raising setter);
registration on the loaded event; why b43.register_loaded is NOT
called from _run_mini anymore (pywebview runs loaded handlers
sequentially in ONE background thread, so the hanging BUILD 43
handler would block BUILD 44's handler); the BUILD 44 marker;
the build lists (with the closing quote after jarvis_build43
present) and README. No network, no windows, no real Win32/.NET
calls.
"""

import sys
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jarvis  # noqa: F401  (importing jarvis must keep working)
import jarvis_build43 as b43
import jarvis_build44 as b44
import jarvis_build45 as b45
import jarvis_build46 as b46
import jarvis_build47 as b47

ROOT = Path(__file__).resolve().parent.parent
JARVIS_SRC = (ROOT / "jarvis.py").read_text(encoding="utf-8")
B44_SRC = (ROOT / "jarvis_build44.py").read_text(encoding="utf-8")


class FakeColor:
    """Stand-in for System.Drawing.Color: A/R/G/B attributes."""

    def __init__(self, a, r, g, b):
        self.A = a
        self.R = r
        self.G = g
        self.B = b


TRANSPARENT_C = FakeColor(0, 255, 255, 255)
WHITE_C = FakeColor(255, 255, 255, 255)


class GuardedWebView:
    """Fake WebView2 control: DefaultBackgroundColor may only be
    touched on the UI thread (the guard raises otherwise) — this
    models the real WinForms rule that hung the BUILD 43 handler.
    """

    def __init__(self, guard):
        self._guard = guard
        self._color = FakeColor(255, 255, 255, 255)

    @property
    def DefaultBackgroundColor(self):
        self._guard()
        return self._color

    @DefaultBackgroundColor.setter
    def DefaultBackgroundColor(self, value):
        self._guard()
        self._color = value


class GuardedForm:
    """Fake BrowserForm: `webview` may only be touched on the UI
    thread; BackColor is a plain attribute (reading it off the UI
    thread works in reality — the BUILD 43 log proved it by
    reaching the BackColor read-back). Invoke() simulates
    marshalling to the UI thread: it runs the action with the
    guard lifted, synchronously.
    """

    def __init__(self, invoke_required=True):
        self.BackColor = FakeColor(255, 255, 255, 255)
        self.InvokeRequired = invoke_required
        self._on_ui_thread = False
        self.invoke_calls = []
        self._webview = GuardedWebView(self._check_ui_thread)

    def _check_ui_thread(self):
        if not self._on_ui_thread:
            raise RuntimeError("cross-thread access: not on UI thread")

    @property
    def webview(self):
        self._check_ui_thread()
        return self._webview

    @webview.setter
    def webview(self, value):
        self._webview = value

    def Invoke(self, action):
        # Records the call, then runs it on the (simulated) UI
        # thread, as pythonnet would for a System.Action delegate.
        self.invoke_calls.append(action)
        self._on_ui_thread = True
        try:
            action()
        finally:
            self._on_ui_thread = False


class FakeEvent:
    """Mimics pywebview's Event: += adds a handler; set() runs
    them synchronously when should_lock=True (before_show), on a
    background thread otherwise (loaded, shown).
    """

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


class TestNoBackgroundThreadWebViewAccess(unittest.TestCase):
    """(a) The core BUILD 44 property: NO WinForms property is
    touched from the background thread. The GuardedForm raises if
    `webview` / `DefaultBackgroundColor` is touched off the UI
    thread — the handler still completes and logs both ARGB
    values, which proves every webview access went through Invoke.
    """

    def test_handler_completes_via_invoke_and_logs_both_argbs(self):
        form = GuardedForm(invoke_required=True)
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b44.make_loaded_handler(window, log=log,
                                          color=TRANSPARENT_C)
        handler()  # runs on the (simulated) background thread
        text = log.text()
        # The work went through Invoke, not a direct call.
        self.assertTrue(form.invoke_calls,
                        "loaded handler did not use Invoke")
        # Handler ran, native found.
        self.assertIn("loaded: handler ran", text)
        self.assertIn("loaded: native found: GuardedForm", text)
        # ARGB BEFORE the re-set: White (A=255) — the H1 proof.
        self.assertIn("loaded: before re-set: BackColor reads back "
                      "ARGB=(255,255,255,255)", text)
        self.assertIn("loaded: before re-set: DefaultBackgroundColor "
                      "reads back ARGB=(255,255,255,255)", text)
        # The re-set itself.
        self.assertIn("loaded: BackColor set to Transparent", text)
        self.assertIn("loaded: DefaultBackgroundColor set to "
                      "Transparent", text)
        # ARGB AFTER the re-set: Transparent (A=0).
        self.assertIn("loaded: after re-set: BackColor reads back "
                      "ARGB=(0,255,255,255)", text)
        self.assertIn("loaded: after re-set: DefaultBackgroundColor "
                      "reads back ARGB=(0,255,255,255)", text)
        # Nothing failed — no off-UI-thread access happened (the
        # guard would have raised and the log would say FAILED).
        self.assertNotIn("FAILED", text)
        self.assertIs(form.BackColor, TRANSPARENT_C)
        self.assertIs(form._webview._color, TRANSPARENT_C)

    def test_direct_call_off_ui_thread_is_caught_by_guard(self):
        # InvokeRequired=False but the caller is NOT on the UI
        # thread: _work runs directly, the guard raises on the
        # webview access, and the failure is LOGGED (not a hang).
        # This is the BUILD 43 failure mode, made visible.
        form = GuardedForm(invoke_required=False)
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b44.make_loaded_handler(window, log=log,
                                          color=TRANSPARENT_C)
        handler()  # must not raise, must not hang
        text = log.text()
        self.assertIn("DefaultBackgroundColor read FAILED", text)
        self.assertIn("DefaultBackgroundColor set FAILED", text)
        # BackColor (a plain attribute) still worked.
        self.assertIs(form.BackColor, TRANSPARENT_C)

    def test_already_on_ui_thread_direct_call_works(self):
        # InvokeRequired=False AND the caller IS the UI thread:
        # the direct call is correct and everything completes.
        form = GuardedForm(invoke_required=False)
        form._on_ui_thread = True  # simulate: we are the UI thread
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b44.make_loaded_handler(window, log=log,
                                          color=TRANSPARENT_C)
        handler()
        text = log.text()
        self.assertFalse(form.invoke_calls,
                         "direct call expected, Invoke used")
        self.assertIn("loaded: after re-set: DefaultBackgroundColor "
                      "reads back ARGB=(0,255,255,255)", text)
        self.assertNotIn("FAILED", text)


class TestLoadedHandlerDefensive(unittest.TestCase):
    """(c) The handler is defensive: never raises, never blocks."""

    def test_handler_native_none_logs_and_returns(self):
        window = FakeWindow(native=None)
        log = LogCapture()
        handler = b44.make_loaded_handler(window, log=log,
                                          color=TRANSPARENT_C)
        handler()  # must not raise
        self.assertIn("loaded: native is None", log.text())

    def test_handler_without_webview_logs_and_continues(self):
        form = GuardedForm(invoke_required=True)
        form._webview = None  # no webview at all
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b44.make_loaded_handler(window, log=log,
                                          color=TRANSPARENT_C)
        handler()  # must not raise
        self.assertIs(form.BackColor, TRANSPARENT_C)
        self.assertIn("native.webview not reachable", log.text())

    def test_handler_backcolor_failure_logs_and_continues(self):
        class BrokenForm(GuardedForm):
            # NOTE: does NOT call super().__init__() — that would
            # assign self.BackColor and trip the raising setter.
            def __init__(self):
                self._back = FakeColor(255, 255, 255, 255)
                self.InvokeRequired = True
                self._on_ui_thread = False
                self.invoke_calls = []
                self._webview = GuardedWebView(self._check_ui_thread)

            @property
            def BackColor(self):
                return self._back

            @BackColor.setter
            def BackColor(self, value):
                raise RuntimeError("BackColor boom")

        broken = BrokenForm()
        window = FakeWindow(native=broken)
        log = LogCapture()
        handler = b44.make_loaded_handler(window, log=log,
                                          color=TRANSPARENT_C)
        handler()  # must not raise
        self.assertIn("loaded: BackColor set FAILED", log.text())
        # ...but the webview set still ran afterwards.
        self.assertIs(broken._webview._color, TRANSPARENT_C)

    def test_handler_never_raises_on_garbage(self):
        log = LogCapture()

        class BadWindow:
            @property
            def native(self):
                raise RuntimeError("native boom")

        handler = b44.make_loaded_handler(BadWindow(), log=log,
                                          color=TRANSPARENT_C)
        handler()  # must not raise
        self.assertIn("loaded: native lookup FAILED", log.text())


class TestRegisterLoaded(unittest.TestCase):
    """(d) Registration on the loaded event (not shown/before_show)."""

    def test_registered_on_loaded_not_shown(self):
        window = FakeWindow(native=GuardedForm())
        log = LogCapture()
        handler = b44.register_loaded(window, log=log,
                                      color=TRANSPARENT_C)
        self.assertIsNotNone(handler)
        self.assertIn(handler, window.events.loaded._items)
        self.assertNotIn(handler, window.events.shown._items)
        self.assertNotIn(handler, window.events.before_show._items)
        self.assertIn("loaded: handler registered", log.text())

    def test_register_no_events_returns_none(self):
        log = LogCapture()
        self.assertIsNone(b44.register_loaded(object(), log=log,
                                              color=TRANSPARENT_C))
        self.assertIn("registration FAILED", log.text())

    def test_register_no_loaded_returns_none(self):
        class NoLoaded:
            def __init__(self):
                self.native = GuardedForm()
                self.events = FakeEvents()
                del self.events.loaded

        log = LogCapture()
        self.assertIsNone(b44.register_loaded(NoLoaded(), log=log,
                                              color=TRANSPARENT_C))
        self.assertIn("registration FAILED", log.text())


class TestHandlerOrdering(unittest.TestCase):
    """Why b43.register_loaded is NOT called from _run_mini anymore.

    pywebview 6.2.1 webview/event.py: Event.set() with
    should_lock=False starts ONE background thread running
    execute(), which calls the handlers SEQUENTIALLY in that
    single thread. If handler 1 hangs (never returns, never
    raises), handler 2 NEVER runs. The BUILD 43 handler hangs on
    native.webview, so keeping its registration would silently
    block this module's handler. This test demonstrates the
    dispatch mechanism itself (a daemon thread, so it cannot
    block the suite).
    """

    def test_sequential_dispatch_blocked_by_hanging_handler(self):
        started = threading.Event()
        second_ran = []

        def hanging():
            started.set()
            threading.Event().wait(5)  # blocks (daemon thread)

        def second():
            second_ran.append(True)

        t = threading.Thread(target=lambda: [hanging(), second()])
        t.daemon = True
        t.start()
        self.assertTrue(started.wait(2), "hanging handler never started")
        time.sleep(0.3)
        self.assertEqual(second_ran, [],
                         "second handler ran despite the hang")

    def test_jarvis_does_not_register_b43_loaded(self):
        # The _run_mini section must NOT call b43.register_loaded
        # (it would hang and block b46), but MUST call
        # b46.register_loaded before webview.start(). (BUILD 46:
        # the b44 loaded handler is NOT registered either — it
        # sets BackColor to Transparent, which would overwrite
        # the magenta key.)
        mini = JARVIS_SRC[JARVIS_SRC.index("def _run_mini"):]
        mini = mini[:mini.index("def _run_headless")]
        self.assertNotIn("b43.register_loaded(cat, log=_b43_log)", mini)
        self.assertNotIn("b44.register_loaded(cat, log=_b44_log)", mini)
        self.assertIn("b46.register_loaded(cat, log=_b46_log)", mini)
        self.assertLess(
            mini.index("b46.register_loaded(cat, log=_b46_log)"),
            mini.index("\n    webview.start()"))


class TestJarvisWiring(unittest.TestCase):
    """jarvis.py wires b46 in; b44 loaded + b45 glass are OUT, b42
    before_show and the b41 fallback thread are OUT (BUILD 46)."""

    def test_imports_b44_removed(self):
        # BUILD 46: the b44 loaded handler is NOT registered (it
        # sets BackColor to Transparent, which would overwrite the
        # magenta key), so jarvis.py no longer imports b44. (The
        # b44 module itself still exists and its own unit tests
        # still run — this file imports it above.)
        self.assertNotIn("import jarvis_build44 as b44", JARVIS_SRC)

    def test_loaded_registered_before_webview_start(self):
        mini = JARVIS_SRC[JARVIS_SRC.index("def _run_mini"):]
        mini = mini[:mini.index("def _run_headless")]
        self.assertNotIn("b44.register_loaded(cat, log=_b44_log)", mini)
        self.assertIn("b46.register_loaded(cat, log=_b46_log)", mini)
        self.assertLess(
            mini.index("b46.register_loaded(cat, log=_b46_log)"),
            mini.index("\n    webview.start()"))

    def test_pywebview_version_logged_via_b46(self):
        # BUILD 46: the version log moved to b46
        # (importlib.metadata — 6.2.1 has no __version__).
        self.assertIn("b46.log_pywebview_version(_b46_log)", JARVIS_SRC)
        self.assertNotIn("b45.log_pywebview_version(_b45_log)", JARVIS_SRC)
        self.assertNotIn("b43.log_pywebview_version(_b43_log)", JARVIS_SRC)

    def test_before_show_replaced_by_b46(self):
        # BUILD 46 replaces the b42 before_show handler (it set
        # BackColor to Transparent — the opposite of the magenta
        # key) and the b45 glass handler (it set BackColor to
        # Black — also the opposite of the key) with the b46
        # handler.
        self.assertNotIn("b42.register_before_show(cat, log=_b42_log)",
                         JARVIS_SRC)
        self.assertNotIn("b45.register_before_show(cat, log=_b45_log)",
                         JARVIS_SRC)
        self.assertIn("b46.register_before_show(cat, log=_b46_log)",
                      JARVIS_SRC)

    def test_b41_fallback_thread_removed(self):
        # BUILD 46 does NOT start the b41 fallback thread for the
        # cat window: it sets BackColor to Transparent, which
        # would overwrite the magenta key.
        self.assertNotIn("b41.force_cat_window_transparency", JARVIS_SRC)
        self.assertNotIn("_b41_fallback", JARVIS_SRC)

    def test_b44_reuses_b43_helpers(self):
        # No third copy of the ARGB logic: b44 imports b43.
        self.assertIn("import jarvis_build43 as b43", B44_SRC)
        self.assertIn("b43.log_color_state", B44_SRC)
        self.assertIn("b43._run_on_ui_thread", B44_SRC)

    def test_marker(self):
        self.assertIn("BUILD 44", b44.BUILD44_MARKER)


class TestMarker(unittest.TestCase):
    """(e) BUILD 48 marker in the mini title + Settings list."""

    def test_mini_title_build44(self):
        mini = (ROOT / "dextor-mini.html").read_text(encoding="utf-8")
        self.assertIn('<span class="build-tag">BUILD 50</span>', mini)
        self.assertNotIn('<span class="build-tag">BUILD 47</span>', mini)
        self.assertNotIn('<span class="build-tag">BUILD 46</span>', mini)

    def test_settings_list_starts_build44(self):
        hud = (ROOT / "jarvis-hud.html").read_text(encoding="utf-8")
        for line in (b47.SETTINGS_BUILD47_LINE,
                     b46.SETTINGS_BUILD46_LINE,
                     b45.SETTINGS_BUILD45_LINE, b44.SETTINGS_BUILD44_LINE,
                     b44.SETTINGS_BUILD43_LINE,
                     b44.SETTINGS_BUILD42_LINE, b44.SETTINGS_BUILD41_LINE,
                     b44.SETTINGS_BUILD40_LINE, b44.SETTINGS_BUILD39_LINE,
                     b44.SETTINGS_BUILD38_LINE):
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


class TestBuildListsAndReadme(unittest.TestCase):
    """(f) Build lists bundle b44 (quote intact) and keep 38-43."""

    def test_build_lists_include_b44(self):
        for fname in ("appveyor.yml", "build.bat",
                      ".github/workflows/build-exe.yml"):
            text = (ROOT / fname).read_text(encoding="utf-8")
            self.assertIn("jarvis_build44.py;.", text, fname)
            self.assertIn("--hidden-import jarvis_build44", text, fname)
            # The BUILD 43 lesson: the closing quote after
            # jarvis_build43.py;. MUST be present, or the whole
            # PyInstaller command breaks (BUILD 43 build failed).
            self.assertIn(
                '--add-data "jarvis_build43.py;." '
                '--add-data "jarvis_build44.py;."', text, fname)
            # All earlier builds are still bundled too.
            for b in ("jarvis_build38", "jarvis_build39",
                      "jarvis_build40", "jarvis_build41",
                      "jarvis_build42", "jarvis_build43"):
                self.assertIn(b, text, f"{b} missing from {fname}")

    def test_readme_mentions_build44(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("BUILD 44", text)
        self.assertIn("UI-thread", text)


if __name__ == "__main__":
    unittest.main()
