"""BUILD 43 tests — ARGB read-back logging + loaded-event re-set.

Run:  python3 -m unittest discover -s tests -v
Covers: the ARGB helper (Transparent (0,255,255,255) vs White
(255,255,255,255), unreadable values); the before_show handler
(now also logs ARGB read-backs for BackColor and
DefaultBackgroundColor, old log lines kept); the `loaded`-event
handler (registered on loaded, re-sets both values after the page
loads, logs ARGB before/after, defensive, uses Invoke when
InvokeRequired); the pywebview version log; jarvis.py wiring
(BUILD 45: b43 is no longer imported in jarvis.py — the version
log moved to b45, the b42 before_show handler is replaced by
b45, b43.register_loaded is still NOT called, the b41 fallback
thread is NOT started, the b44 + b45 loaded handlers are
registered before webview.start()); the BUILD 45 marker; the
build lists and README. No network, no windows, no real
Win32/.NET calls.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jarvis  # noqa: F401  (importing jarvis must keep working)
import jarvis_build42 as b42
import jarvis_build43 as b43
import jarvis_build44 as b44
import jarvis_build45 as b45
import jarvis_build46 as b46
import jarvis_build47 as b47

ROOT = Path(__file__).resolve().parent.parent
JARVIS_SRC = (ROOT / "jarvis.py").read_text(encoding="utf-8")
B42_SRC = (ROOT / "jarvis_build42.py").read_text(encoding="utf-8")
B43_SRC = (ROOT / "jarvis_build43.py").read_text(encoding="utf-8")


class FakeColor:
    """Stand-in for System.Drawing.Color: A/R/G/B attributes."""
    def __init__(self, a, r, g, b):
        self.A = a
        self.R = r
        self.G = g
        self.B = b


TRANSPARENT_C = FakeColor(0, 255, 255, 255)
WHITE_C = FakeColor(255, 255, 255, 255)


class FakeWebView:
    """Stand-in for the real WebView2 control (native.webview)."""
    def __init__(self, color=None):
        self.DefaultBackgroundColor = color if color is not None \
            else FakeColor(255, 255, 255, 255)


class FakeForm:
    """Stand-in for the WinForms BrowserForm (window.native)."""
    def __init__(self, with_webview=True, invoke_required=False):
        self.BackColor = FakeColor(255, 255, 255, 255)
        self.InvokeRequired = invoke_required
        self.invoke_calls = []
        self.webview = FakeWebView() if with_webview else None

    def Invoke(self, action):
        # Records the call, then runs it (as pythonnet would for
        # a System.Action delegate).
        self.invoke_calls.append(action)
        action()


class FakeEvent:
    """Mimics pywebview's Event: += adds a handler; set() runs
    them synchronously when should_lock=True (before_show), on a
    background thread otherwise (loaded, shown)."""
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
            import threading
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


class TestColorArgb(unittest.TestCase):
    """(a) The ARGB helper: Transparent vs White, unreadable."""

    def test_transparent_argb(self):
        self.assertEqual(b43.color_argb(FakeColor(0, 255, 255, 255)),
                         (0, 255, 255, 255))
        self.assertTrue(b43.is_transparent((0, 255, 255, 255)))

    def test_white_argb(self):
        self.assertEqual(b43.color_argb(FakeColor(255, 255, 255, 255)),
                         (255, 255, 255, 255))
        self.assertFalse(b43.is_transparent((255, 255, 255, 255)))

    def test_unreadable_values(self):
        self.assertIsNone(b43.color_argb(None))
        self.assertIsNone(b43.color_argb("ORIGINAL"))
        self.assertIsNone(b43.color_argb(object()))

        class Partial:
            A = 0
            R = 255
            G = 255
            # no B attribute
        self.assertIsNone(b43.color_argb(Partial()))
        self.assertEqual(b43.format_argb(None), "ARGB=unreadable")

    def test_format_argb(self):
        self.assertEqual(b43.format_argb((0, 255, 255, 255)),
                         "ARGB=(0,255,255,255)")
        self.assertEqual(b43.format_argb((255, 255, 255, 255)),
                         "ARGB=(255,255,255,255)")


class TestBeforeShowArgb(unittest.TestCase):
    """(b) The before_show handler now logs ARGB read-backs."""

    def test_handler_logs_argb_readbacks(self):
        form = FakeForm()
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b42.make_before_show_handler(window, log=log,
                                               color=TRANSPARENT_C)
        handler()
        self.assertIs(form.BackColor, TRANSPARENT_C)
        self.assertIs(form.webview.DefaultBackgroundColor, TRANSPARENT_C)
        text = log.text()
        # The old lines are kept (BUILD 42 tests rely on them).
        self.assertIn("before_show: BackColor set to Transparent", text)
        self.assertIn("before_show: DefaultBackgroundColor reads back",
                      text)
        # The new ARGB lines make Transparent unambiguous.
        self.assertIn("before_show: BackColor reads back "
                      "ARGB=(0,255,255,255)", text)
        self.assertIn("before_show: DefaultBackgroundColor reads back "
                      "ARGB=(0,255,255,255)", text)

    def test_handler_logs_argb_unreadable_for_plain_values(self):
        # The injected colour is a plain object (no A/R/G/B):
        # the set still works, the read-back logs as unreadable
        # instead of crashing.
        form = FakeForm()
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b42.make_before_show_handler(window, log=log,
                                               color=object())
        handler()  # must not raise
        self.assertIn("before_show: BackColor reads back "
                      "ARGB=unreadable", log.text())
        self.assertIn("before_show: DefaultBackgroundColor reads back "
                      "ARGB=unreadable", log.text())

    def test_before_show_path_still_has_no_invoke(self):
        # The before_show path must stay Invoke-free (BUILD 42
        # rule); Invoke lives only in b43's loaded handler, which
        # runs on a background thread.
        self.assertNotIn("Invoke(", B42_SRC)


class TestLoadedHandler(unittest.TestCase):
    """(c) The loaded handler re-sets both values after page load
    and logs ARGB before/after."""

    def test_registered_on_loaded_not_shown(self):
        window = FakeWindow(native=FakeForm())
        log = LogCapture()
        handler = b43.register_loaded(window, log=log,
                                      color=TRANSPARENT_C)
        self.assertIsNotNone(handler)
        self.assertIn(handler, window.events.loaded._items)
        self.assertNotIn(handler, window.events.shown._items)
        self.assertNotIn(handler, window.events.before_show._items)
        self.assertIn("loaded: handler registered", log.text())

    def test_handler_resets_both_values_and_logs_argb(self):
        # Starts White (what before_show may have left behind);
        # after the loaded handler runs, both are Transparent.
        form = FakeForm()
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b43.make_loaded_handler(window, log=log,
                                          color=TRANSPARENT_C)
        handler()
        self.assertIs(form.BackColor, TRANSPARENT_C)
        self.assertIs(form.webview.DefaultBackgroundColor, TRANSPARENT_C)
        text = log.text()
        self.assertIn("loaded: handler ran", text)
        self.assertIn("loaded: native found", text)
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

    def test_handler_uses_invoke_when_required(self):
        # The loaded event runs on a background thread, so when
        # InvokeRequired is true the re-set goes through Invoke.
        form = FakeForm(invoke_required=True)
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b43.make_loaded_handler(window, log=log,
                                          color=TRANSPARENT_C)
        handler()
        self.assertTrue(form.invoke_calls,
                        "loaded handler did not use Invoke")
        self.assertIs(form.BackColor, TRANSPARENT_C)
        self.assertIs(form.webview.DefaultBackgroundColor, TRANSPARENT_C)

    def test_register_no_events_returns_none(self):
        log = LogCapture()
        self.assertIsNone(b43.register_loaded(object(), log=log,
                                              color=TRANSPARENT_C))
        self.assertIn("registration FAILED", log.text())

    def test_register_no_loaded_returns_none(self):
        class NoLoaded:
            def __init__(self):
                self.native = FakeForm()
                self.events = FakeEvents()
                del self.events.loaded
        log = LogCapture()
        self.assertIsNone(b43.register_loaded(NoLoaded(), log=log,
                                              color=TRANSPARENT_C))
        self.assertIn("registration FAILED", log.text())


class TestLoadedHandlerDefensive(unittest.TestCase):
    """(d) The loaded handler is defensive: never raises."""

    def test_handler_native_none_logs_and_returns(self):
        window = FakeWindow(native=None)
        log = LogCapture()
        handler = b43.make_loaded_handler(window, log=log,
                                          color=TRANSPARENT_C)
        handler()  # must not raise
        self.assertIn("loaded: native is None", log.text())

    def test_handler_without_webview_logs_and_continues(self):
        form = FakeForm(with_webview=False)
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b43.make_loaded_handler(window, log=log,
                                          color=TRANSPARENT_C)
        handler()  # must not raise
        self.assertIs(form.BackColor, TRANSPARENT_C)
        self.assertIn("native.webview not reachable", log.text())

    def test_handler_backcolor_failure_logs_and_continues(self):
        form = FakeForm()

        class BrokenForm(FakeForm):
            def __init__(self):
                self.InvokeRequired = False
                self.invoke_calls = []
                self.webview = FakeWebView()

            @property
            def BackColor(self):
                return FakeColor(255, 255, 255, 255)

            @BackColor.setter
            def BackColor(self, value):
                raise RuntimeError("BackColor boom")
        broken = BrokenForm()
        window = FakeWindow(native=broken)
        log = LogCapture()
        handler = b43.make_loaded_handler(window, log=log,
                                          color=TRANSPARENT_C)
        handler()  # must not raise
        self.assertIn("loaded: BackColor set FAILED", log.text())
        # ...but the webview set still ran afterwards.
        self.assertIs(broken.webview.DefaultBackgroundColor,
                      TRANSPARENT_C)

    def test_handler_never_raises_on_garbage(self):
        log = LogCapture()

        class BadWindow:
            @property
            def native(self):
                raise RuntimeError("native boom")
        handler = b43.make_loaded_handler(BadWindow(), log=log,
                                          color=TRANSPARENT_C)
        handler()  # must not raise
        self.assertIn("loaded: native lookup FAILED", log.text())

    def test_log_color_state_never_raises(self):
        log = LogCapture()
        out = b43.log_color_state(log, "test", object())
        self.assertEqual(out, {"BackColor": None,
                               "DefaultBackgroundColor": None})
        self.assertIn("BackColor reads back ARGB=unreadable", log.text())


class TestLogPywebviewVersion(unittest.TestCase):
    """(e) The pywebview version is logged (or 'unknown')."""

    def test_version_logged_when_available(self):
        class FakeWebview:
            __version__ = "6.2.1"
        log = LogCapture()
        self.assertEqual(b43.log_pywebview_version(
            log, webview_module=FakeWebview()), "6.2.1")
        self.assertIn("pywebview version: 6.2.1", log.text())

    def test_unknown_when_version_missing(self):
        log = LogCapture()
        self.assertEqual(b43.log_pywebview_version(
            log, webview_module=object()), "unknown")
        self.assertIn("pywebview version: unknown", log.text())


class TestJarvisWiring(unittest.TestCase):
    """jarvis.py no longer imports b43 (BUILD 45); b43.register_loaded
    stays uncalled, b42 before_show is replaced by b46, the b41
    fallback thread is NOT started, b44 + b45 loaded are NOT
    registered, b46 loaded is registered."""

    def test_b43_not_imported_in_jarvis(self):
        # BUILD 45: the pywebview version log moved to b45
        # (importlib.metadata), so jarvis.py no longer imports
        # b43. (The b43 module itself still exists — b44, b45 and
        # b46 import it for the ARGB helpers — and its own unit
        # tests still run; this file imports it above.)
        self.assertNotIn("import jarvis_build43 as b43", JARVIS_SRC)

    def test_loaded_registered_before_webview_start(self):
        # BUILD 46 supersedes this: b43.register_loaded is NO
        # LONGER called from _run_mini. The BUILD 43 handler hangs
        # on native.webview from the background thread, and
        # pywebview runs loaded handlers sequentially in ONE
        # background thread — so a hanging b43 handler would block
        # b46's handler from ever running. BUILD 46 registers
        # ONLY the b46 loaded handler (before webview.start());
        # b44 and b45 register none.
        mini = JARVIS_SRC[JARVIS_SRC.index("def _run_mini"):]
        mini = mini[:mini.index("def _run_headless")]
        self.assertNotIn("b43.register_loaded(cat, log=_b43_log)", mini)
        self.assertNotIn("b44.register_loaded(cat, log=_b44_log)", mini)
        self.assertNotIn("b45.register_loaded(cat, log=_b45_log)", mini)
        self.assertIn("b46.register_loaded(cat, log=_b46_log)", mini)
        self.assertLess(
            mini.index("b46.register_loaded(cat, log=_b46_log)"),
            mini.index("\n    webview.start()"))

    def test_pywebview_version_logged_in_mini(self):
        # BUILD 46: the version log moved to b46 (importlib.metadata
        # — 6.2.1 has no __version__), so the b43 and b45 calls
        # are gone.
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

    def test_marker(self):
        self.assertIn("BUILD 43", b43.BUILD43_MARKER)


class TestMarker(unittest.TestCase):
    """(f) BUILD 48 marker in the mini title + Settings list.

    BUILD 48 supersedes the marker: the mini title now reads
    BUILD 48 and the Settings list tops at BUILD 48 (the BUILD 47
    line lives on in the list). The b43 module constants are
    unchanged — only the live UI marker moved to 48.
    """

    def test_mini_title_build43(self):
        mini = (ROOT / "dextor-mini.html").read_text(encoding="utf-8")
        self.assertIn('<span class="build-tag">BUILD 50</span>', mini)
        self.assertNotIn('<span class="build-tag">BUILD 47</span>', mini)
        self.assertNotIn('<span class="build-tag">BUILD 46</span>', mini)

    def test_settings_list_starts_build43(self):
        hud = (ROOT / "jarvis-hud.html").read_text(encoding="utf-8")
        for line in (b47.SETTINGS_BUILD47_LINE,
                     b46.SETTINGS_BUILD46_LINE,
                     b45.SETTINGS_BUILD45_LINE,
                     b44.SETTINGS_BUILD44_LINE,
                     b43.SETTINGS_BUILD43_LINE,
                     b43.SETTINGS_BUILD42_LINE,
                     b43.SETTINGS_BUILD41_LINE, b43.SETTINGS_BUILD40_LINE,
                     b43.SETTINGS_BUILD39_LINE, b43.SETTINGS_BUILD38_LINE):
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
    """(g) Build lists bundle b43 and keep 38/39/40/41/42."""

    def test_build_lists_include_b43(self):
        for fname in ("appveyor.yml", "build.bat",
                      ".github/workflows/build-exe.yml"):
            text = (ROOT / fname).read_text(encoding="utf-8")
            self.assertIn("jarvis_build43.py;.", text, fname)
            self.assertIn("--hidden-import jarvis_build43", text, fname)
            # All earlier builds are still bundled too.
            for b in ("jarvis_build38", "jarvis_build39",
                      "jarvis_build40", "jarvis_build41",
                      "jarvis_build42"):
                self.assertIn(b, text, f"{b} missing from {fname}")

    def test_readme_mentions_build43(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("BUILD 43", text)
        self.assertIn("ARGB", text)
        self.assertIn("loaded", text)


if __name__ == "__main__":
    unittest.main()
