"""BUILD 45 tests — DWM glass + opaque black BackColor.

Run:  python3 -m unittest discover -s tests -v
Covers: the glass call (DwmExtendFrameIntoClientArea with margins
(-1,-1,-1,-1), HRESULT returned/logged, never raised); the
before_show handler (BackColor = opaque Black ARGB=(255,0,0,0),
NOT Transparent; DefaultBackgroundColor stays Transparent; glass
called with the Form's HWND; no Invoke — it runs on the UI thread);
the loaded handler (re-applies glass through the b44 single-Invoke
pattern — proved with a thread-guarded fake form, the BUILD 44
lesson); both handlers defensive (native None / missing webview /
raising setter / failing DWM call / no HWND); registration on
before_show + loaded; the pywebview version log via
importlib.metadata (6.2.1 has no __version__); jarvis.py wiring
(b45 in, b42 register + b41 fallback OUT, b36 DWM thread started
directly, b44 loaded KEPT, shadow=False, WEBVIEW2_DEFAULT_
BACKGROUND_COLOR=0); the BUILD 45 marker; the build lists (with
the closing quote after jarvis_build44 present) and README.
No network, no windows, no real Win32/.NET calls.
"""

import ctypes
import sys
import threading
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
B45_SRC = (ROOT / "jarvis_build45.py").read_text(encoding="utf-8")


class FakeColor:
    """Stand-in for System.Drawing.Color: A/R/G/B attributes."""

    def __init__(self, a, r, g, b):
        self.A = a
        self.R = r
        self.G = g
        self.B = b


BLACK_C = FakeColor(255, 0, 0, 0)
TRANSPARENT_C = FakeColor(0, 255, 255, 255)
WHITE_C = FakeColor(255, 255, 255, 255)


class FakeDwmApi:
    """Fake dwmapi: captures the glass call + composition query."""

    def __init__(self, extend_hr=0, composition=True, composition_hr=0):
        self.extend_hr = extend_hr
        self.composition = composition
        self.composition_hr = composition_hr
        self.extend_calls = []  # (hwnd, (left, right, top, bottom))
        self.composition_calls = 0

    def DwmExtendFrameIntoClientArea(self, hwnd, margins):
        self.extend_calls.append((hwnd, (margins.cxLeftWidth,
                                         margins.cxRightWidth,
                                         margins.cyTopHeight,
                                         margins.cyBottomHeight)))
        return self.extend_hr

    def DwmIsCompositionEnabled(self, pf_enabled):
        self.composition_calls += 1
        ctypes.cast(pf_enabled,
                    ctypes.POINTER(ctypes.c_int)).contents.value = (
                        1 if self.composition else 0)
        return self.composition_hr


class FakeHandle:
    """Stand-in for System.IntPtr: ToInt32() returns the HWND."""

    def __init__(self, value, guard=None):
        self._value = value
        self._guard = guard

    def ToInt32(self):
        if self._guard is not None:
            self._guard()
        return self._value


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
    """Fake BrowserForm: `webview` and `Handle` may only be touched
    on the UI thread; BackColor is a plain attribute. Invoke()
    simulates marshalling to the UI thread: it runs the action
    with the guard lifted, synchronously.
    """

    def __init__(self, invoke_required=True, hwnd=12345):
        self.BackColor = FakeColor(255, 255, 255, 255)
        self.InvokeRequired = invoke_required
        self._on_ui_thread = False
        self.invoke_calls = []
        self._webview = GuardedWebView(self._check_ui_thread)
        self._handle = FakeHandle(hwnd, self._check_ui_thread)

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

    @property
    def Handle(self):
        self._check_ui_thread()
        return self._handle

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


class TestGlassCall(unittest.TestCase):
    """(a) The glass call: margins (-1,-1,-1,-1), HRESULT, ctypes."""

    def test_margins_struct_is_four_c_int(self):
        # The exact ctypes signature (Microsoft docs): MARGINS =
        # cxLeftWidth, cxRightWidth, cyTopHeight, cyBottomHeight,
        # all c_int.
        self.assertEqual(b45.MARGINS._fields_, [
            ("cxLeftWidth", ctypes.c_int),
            ("cxRightWidth", ctypes.c_int),
            ("cyTopHeight", ctypes.c_int),
            ("cyBottomHeight", ctypes.c_int)])
        self.assertEqual(b45.GLASS_MARGINS, (-1, -1, -1, -1))

    def test_extend_frame_passes_margins_minus_one_and_returns_s_ok(self):
        dwm = FakeDwmApi(extend_hr=0)
        hr = b45.extend_frame_glass(12345, dwmapi=dwm)
        self.assertEqual(hr, 0)
        self.assertEqual(len(dwm.extend_calls), 1)
        hwnd, margins = dwm.extend_calls[0]
        self.assertEqual(hwnd, 12345)
        self.assertEqual(margins, (-1, -1, -1, -1))

    def test_extend_frame_failure_hresult_returned_not_raised(self):
        dwm = FakeDwmApi(extend_hr=0x80070057)
        hr = b45.extend_frame_glass(12345, dwmapi=dwm)
        self.assertEqual(hr, 0x80070057)
        self.assertEqual(b45.format_hresult(hr), "0x80070057")
        self.assertEqual(b45.format_hresult(0), "0x00000000 (S_OK)")
        self.assertEqual(b45.format_hresult(None), "unavailable")

    def test_extend_frame_no_dwmapi_returns_none(self):
        # On this Linux VM there is no ctypes.windll — the call
        # is unavailable, not an error. Never raises.
        self.assertIsNone(b45.extend_frame_glass(12345))

    def test_dwm_composition_enabled_values(self):
        dwm = FakeDwmApi(composition=True, composition_hr=0)
        self.assertIs(b45.dwm_composition_enabled(dwm), True)
        self.assertEqual(dwm.composition_calls, 1)
        dwm_off = FakeDwmApi(composition=False, composition_hr=0)
        self.assertIs(b45.dwm_composition_enabled(dwm_off), False)
        # A failing HRESULT means "cannot tell", not False.
        dwm_fail = FakeDwmApi(composition=True, composition_hr=0x80070057)
        self.assertIsNone(b45.dwm_composition_enabled(dwm_fail))
        # No DWM API at all (Linux) -> None, never raises.
        self.assertIsNone(b45.dwm_composition_enabled())


class TestBeforeShowHandler(unittest.TestCase):
    """(b)+(c) The before_show handler: black BackColor, glass,
    everything on the UI thread, no Invoke."""

    def _run_handler(self, form=None, dwm=None):
        form = form if form is not None else GuardedForm()
        form._on_ui_thread = True  # before_show runs on the UI thread
        dwm = dwm if dwm is not None else FakeDwmApi()
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b45.make_before_show_handler(
            window, log=log, dwmapi=dwm, color=BLACK_C,
            transparent=TRANSPARENT_C)
        handler()
        return form, dwm, log

    def test_sets_black_backcolor_not_transparent(self):
        form, dwm, log = self._run_handler()
        # Opaque black, ARGB=(255,0,0,0) — NOT Transparent (A=0).
        self.assertIs(form.BackColor, BLACK_C)
        self.assertEqual((form.BackColor.A, form.BackColor.R,
                          form.BackColor.G, form.BackColor.B),
                         (255, 0, 0, 0))
        self.assertIn("before_show: BackColor set to Black", log.text())
        self.assertIn("before_show: BackColor reads back "
                      "ARGB=(255,0,0,0)", log.text())

    def test_sets_webview_transparent_and_logs_argb(self):
        form, dwm, log = self._run_handler()
        self.assertIs(form._webview._color, TRANSPARENT_C)
        self.assertIn("before_show: DefaultBackgroundColor set to "
                      "Transparent", log.text())
        self.assertIn("before_show: DefaultBackgroundColor reads back "
                      "ARGB=(0,255,255,255)", log.text())

    def test_calls_glass_with_hwnd_and_margins_minus_one(self):
        form, dwm, log = self._run_handler()
        self.assertEqual(len(dwm.extend_calls), 1)
        hwnd, margins = dwm.extend_calls[0]
        self.assertEqual(hwnd, 12345)  # from Handle.ToInt32()
        self.assertEqual(margins, (-1, -1, -1, -1))
        self.assertIn("before_show: ExtendFrameIntoClientArea "
                      "HRESULT=0x00000000 (S_OK)", log.text())

    def test_logs_dwm_composition_enabled(self):
        form, dwm, log = self._run_handler()
        self.assertIn("before_show: DWM composition enabled: True",
                      log.text())
        self.assertEqual(dwm.composition_calls, 1)

    def test_exact_log_lines_in_order(self):
        # The plan §7.3 lines, in the plan's order.
        form, dwm, log = self._run_handler()
        text = log.text()
        lines = [
            "before_show: handler ran",
            "before_show: native found: GuardedForm",
            "before_show: DWM composition enabled: True",
            "before_show: BackColor set to Black",
            "before_show: BackColor reads back ARGB=(255,0,0,0)",
            "before_show: DefaultBackgroundColor set to Transparent",
            "before_show: DefaultBackgroundColor reads back "
            "ARGB=(0,255,255,255)",
            "before_show: ExtendFrameIntoClientArea "
            "HRESULT=0x00000000 (S_OK)",
        ]
        pos = -1
        for line in lines:
            self.assertIn(line, text)
            self.assertGreater(text.index(line), pos,
                               "line out of order: %s" % line)
            pos = text.index(line)

    def test_no_invoke_used(self):
        # before_show runs synchronously on the UI thread — the
        # handler never marshals anything (no Invoke at all).
        form, dwm, log = self._run_handler()
        self.assertEqual(form.invoke_calls, [])

    def test_handler_native_none_logs_and_returns(self):
        window = FakeWindow(native=None)
        log = LogCapture()
        handler = b45.make_before_show_handler(window, log=log,
                                               dwmapi=FakeDwmApi(),
                                               color=BLACK_C,
                                               transparent=TRANSPARENT_C)
        handler()  # must not raise
        self.assertIn("before_show: native is None", log.text())

    def test_handler_without_webview_logs_and_continues(self):
        form = GuardedForm()
        form._webview = None  # no webview at all
        form, dwm, log = self._run_handler(form=form)
        self.assertIs(form.BackColor, BLACK_C)
        self.assertIn("native.webview not reachable", log.text())
        # ...and the glass call still ran afterwards.
        self.assertEqual(len(dwm.extend_calls), 1)

    def test_handler_backcolor_failure_logs_and_continues(self):
        class BrokenForm(GuardedForm):
            # NOTE: does NOT call super().__init__() — that would
            # assign self.BackColor and trip the raising setter.
            def __init__(self):
                self._back = FakeColor(255, 255, 255, 255)
                self.InvokeRequired = False
                self._on_ui_thread = True
                self.invoke_calls = []
                self._webview = GuardedWebView(self._check_ui_thread)
                self._handle = FakeHandle(12345, self._check_ui_thread)

            @property
            def BackColor(self):
                return self._back

            @BackColor.setter
            def BackColor(self, value):
                raise RuntimeError("BackColor boom")

        broken = BrokenForm()
        window = FakeWindow(native=broken)
        log = LogCapture()
        handler = b45.make_before_show_handler(
            window, log=log, dwmapi=FakeDwmApi(), color=BLACK_C,
            transparent=TRANSPARENT_C)
        handler()  # must not raise
        self.assertIn("before_show: BackColor set FAILED", log.text())
        # ...but the webview set and the glass call still ran.
        self.assertIs(broken._webview._color, TRANSPARENT_C)
        self.assertIn("before_show: ExtendFrameIntoClientArea "
                      "HRESULT=0x00000000 (S_OK)", log.text())

    def test_handler_failing_dwm_call_logs_hresult_and_returns(self):
        dwm = FakeDwmApi(extend_hr=0x80070057)
        form, dwm, log = self._run_handler(dwm=dwm)
        self.assertIn("before_show: ExtendFrameIntoClientArea "
                      "HRESULT=0x80070057", log.text())
        self.assertNotIn("S_OK", log.text())

    def test_handler_no_hwnd_logs_and_returns(self):
        form = GuardedForm()
        form._handle = None  # Handle is None -> no HWND
        form, dwm, log = self._run_handler(form=form)
        self.assertIn("before_show: no HWND", log.text())
        self.assertEqual(dwm.extend_calls, [])

    def test_handler_never_raises_on_garbage(self):
        log = LogCapture()

        class BadWindow:
            @property
            def native(self):
                raise RuntimeError("native boom")

        handler = b45.make_before_show_handler(BadWindow(), log=log,
                                               dwmapi=FakeDwmApi(),
                                               color=BLACK_C,
                                               transparent=TRANSPARENT_C)
        handler()  # must not raise
        self.assertIn("before_show: native lookup FAILED", log.text())


class TestRegisterBeforeShow(unittest.TestCase):
    def test_registered_on_before_show_not_shown_or_loaded(self):
        window = FakeWindow(native=GuardedForm())
        log = LogCapture()
        handler = b45.register_before_show(window, log=log,
                                           dwmapi=FakeDwmApi(),
                                           color=BLACK_C,
                                           transparent=TRANSPARENT_C)
        self.assertIsNotNone(handler)
        self.assertIn(handler, window.events.before_show._items)
        self.assertNotIn(handler, window.events.shown._items)
        self.assertNotIn(handler, window.events.loaded._items)
        self.assertIn("before_show: handler registered", log.text())

    def test_register_no_events_returns_none(self):
        log = LogCapture()
        self.assertIsNone(b45.register_before_show(object(), log=log,
                                                   dwmapi=FakeDwmApi()))
        self.assertIn("before_show: registration FAILED", log.text())

    def test_register_no_before_show_returns_none(self):
        class NoBeforeShow:
            def __init__(self):
                self.native = GuardedForm()
                self.events = FakeEvents()
                del self.events.before_show

        log = LogCapture()
        self.assertIsNone(b45.register_before_show(NoBeforeShow(),
                                                   log=log,
                                                   dwmapi=FakeDwmApi()))
        self.assertIn("before_show: registration FAILED", log.text())


class TestLoadedHandler(unittest.TestCase):
    """(d) The loaded handler re-applies the glass call — through
    the b44 single-Invoke pattern (BUILD 44 lesson)."""

    def test_loaded_reapplies_glass_via_invoke_and_logs_argbs(self):
        form = GuardedForm(invoke_required=True)
        # Simulate the before_show handler having already run:
        # BackColor is black, the WebView2 background transparent.
        form.BackColor = BLACK_C
        form._webview._color = TRANSPARENT_C
        window = FakeWindow(native=form)
        log = LogCapture()
        dwm = FakeDwmApi()
        handler = b45.make_loaded_handler(window, log=log, dwmapi=dwm)
        handler()  # runs on the (simulated) background thread
        text = log.text()
        # The work went through Invoke, not a direct call.
        self.assertTrue(form.invoke_calls,
                        "loaded handler did not use Invoke")
        # The glass call was re-applied, with margins -1.
        self.assertEqual(len(dwm.extend_calls), 1)
        hwnd, margins = dwm.extend_calls[0]
        self.assertEqual(hwnd, 12345)
        self.assertEqual(margins, (-1, -1, -1, -1))
        self.assertIn("loaded: handler ran", text)
        self.assertIn("loaded: native found: GuardedForm", text)
        self.assertIn("loaded: ExtendFrameIntoClientArea re-applied "
                      "HRESULT=0x00000000 (S_OK)", text)
        self.assertIn("loaded: BackColor reads back ARGB=(255,0,0,0)",
                      text)
        self.assertIn("loaded: DefaultBackgroundColor reads back "
                      "ARGB=(0,255,255,255)", text)
        # Nothing failed — no off-UI-thread access happened (the
        # guard would have raised and the log would say FAILED).
        self.assertNotIn("FAILED", text)

    def test_loaded_direct_call_off_ui_thread_is_caught_by_guard(self):
        # InvokeRequired=False but the caller is NOT on the UI
        # thread: _work runs directly, the guard raises on the
        # Handle / webview access, and each failure is LOGGED
        # (not a hang). This is the BUILD 43 failure mode, made
        # visible — _hwnd_of returns None instead of raising, so
        # the glass call is skipped and the webview read fails.
        form = GuardedForm(invoke_required=False)
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b45.make_loaded_handler(window, log=log,
                                          dwmapi=FakeDwmApi())
        handler()  # must not raise, must not hang
        self.assertIn("loaded: no HWND", log.text())
        self.assertIn("DefaultBackgroundColor read FAILED", log.text())

    def test_loaded_native_none_logs_and_returns(self):
        window = FakeWindow(native=None)
        log = LogCapture()
        handler = b45.make_loaded_handler(window, log=log,
                                          dwmapi=FakeDwmApi())
        handler()  # must not raise
        self.assertIn("loaded: native is None", log.text())

    def test_loaded_without_webview_logs_and_continues(self):
        form = GuardedForm(invoke_required=True)
        form._webview = None  # no webview at all
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b45.make_loaded_handler(window, log=log,
                                          dwmapi=FakeDwmApi())
        handler()  # must not raise
        self.assertIn("native.webview not reachable", log.text())

    def test_loaded_failing_dwm_call_logs_hresult(self):
        form = GuardedForm(invoke_required=True)
        window = FakeWindow(native=form)
        log = LogCapture()
        dwm = FakeDwmApi(extend_hr=0x80070057)
        handler = b45.make_loaded_handler(window, log=log, dwmapi=dwm)
        handler()  # must not raise
        self.assertIn("loaded: ExtendFrameIntoClientArea re-applied "
                      "HRESULT=0x80070057", log.text())

    def test_loaded_never_raises_on_garbage(self):
        log = LogCapture()

        class BadWindow:
            @property
            def native(self):
                raise RuntimeError("native boom")

        handler = b45.make_loaded_handler(BadWindow(), log=log,
                                          dwmapi=FakeDwmApi())
        handler()  # must not raise
        self.assertIn("loaded: native lookup FAILED", log.text())


class TestRegisterLoaded(unittest.TestCase):
    def test_registered_on_loaded_not_shown(self):
        window = FakeWindow(native=GuardedForm())
        log = LogCapture()
        handler = b45.register_loaded(window, log=log,
                                      dwmapi=FakeDwmApi())
        self.assertIsNotNone(handler)
        self.assertIn(handler, window.events.loaded._items)
        self.assertNotIn(handler, window.events.shown._items)
        self.assertIn("loaded: handler registered", log.text())

    def test_register_no_loaded_returns_none(self):
        class NoLoaded:
            def __init__(self):
                self.native = GuardedForm()
                self.events = FakeEvents()
                del self.events.loaded

        log = LogCapture()
        self.assertIsNone(b45.register_loaded(NoLoaded(), log=log,
                                              dwmapi=FakeDwmApi()))
        self.assertIn("loaded: registration FAILED", log.text())


class TestLogPywebviewVersion(unittest.TestCase):
    """importlib.metadata first (6.2.1 has no __version__)."""

    def test_version_from_importlib_metadata(self):
        seen = {}

        class FakeMetadata:
            def version(self, name):
                seen["name"] = name
                return "6.2.1"

        log = LogCapture()
        self.assertEqual(
            b45.log_pywebview_version(
                log, importlib_metadata=FakeMetadata(),
                webview_module=object()),
            "6.2.1")
        self.assertEqual(seen.get("name"), "pywebview")
        self.assertIn("pywebview version: 6.2.1", log.text())

    def test_version_falls_back_to_webview_version(self):
        class FailingMetadata:
            def version(self, name):
                raise ImportError("no dist-info here")

        class FakeWebview:
            __version__ = "6.2.0"

        log = LogCapture()
        self.assertEqual(
            b45.log_pywebview_version(
                log, importlib_metadata=FailingMetadata(),
                webview_module=FakeWebview()),
            "6.2.0")
        self.assertIn("pywebview version: 6.2.0", log.text())

    def test_version_unknown_when_both_fail(self):
        class FailingMetadata:
            def version(self, name):
                raise ImportError("no dist-info here")

        class FakeWebview:
            pass  # no __version__ at all

        log = LogCapture()
        self.assertEqual(
            b45.log_pywebview_version(
                log, importlib_metadata=FailingMetadata(),
                webview_module=FakeWebview()),
            "unknown")
        self.assertIn("pywebview version: unknown", log.text())


class TestJarvisWiring(unittest.TestCase):
    """(h) jarvis.py wires b46 in; b45 glass OUT, b44 loaded OUT,
    b42 register + b41 fallback OUT, b36 DWM thread OUT, env var OUT."""

    def _mini(self):
        mini = JARVIS_SRC[JARVIS_SRC.index("def _run_mini"):]
        mini = mini[:mini.index("def _run_headless")]
        return mini

    def test_imports_b45_removed(self):
        # BUILD 46 replaces the b45 glass handlers with the
        # magenta-key handler, so jarvis.py no longer imports b45.
        # (The b45 module itself still exists and its own unit
        # tests still run — this file imports it above.)
        self.assertNotIn("import jarvis_build45 as b45", JARVIS_SRC)

    def test_before_show_registered_before_webview_start(self):
        mini = self._mini()
        self.assertNotIn("b45.register_before_show(cat, log=_b45_log)",
                         mini)
        self.assertIn("b46.register_before_show(cat, log=_b46_log)", mini)
        self.assertLess(
            mini.index("b46.register_before_show(cat, log=_b46_log)"),
            mini.index("\n    webview.start()"))

    def test_loaded_registered_before_webview_start(self):
        mini = self._mini()
        # BUILD 46 registers ONLY the b46 loaded handler (it
        # re-applies the magenta key); b44's handler sets
        # BackColor to Transparent (overwrites the key) and b45's
        # re-applies glass (Black conflicts with the key).
        self.assertNotIn("b45.register_loaded(cat, log=_b45_log)", mini)
        self.assertNotIn("b44.register_loaded(cat, log=_b44_log)", mini)
        self.assertIn("b46.register_loaded(cat, log=_b46_log)", mini)
        self.assertLess(
            mini.index("b46.register_loaded(cat, log=_b46_log)"),
            mini.index("\n    webview.start()"))

    def test_b42_register_and_import_removed(self):
        # BUILD 45 replaces the b42 handler (it set BackColor to
        # Transparent — the opposite of what BUILD 45 needs), so
        # neither the import nor the registration may remain.
        self.assertNotIn("import jarvis_build42 as b42", JARVIS_SRC)
        self.assertNotIn("b42.register_before_show(cat, log=_b42_log)",
                         JARVIS_SRC)

    def test_b43_version_log_and_import_removed(self):
        # The pywebview version log moved to b46 (importlib.metadata)
        # — the b43 call and the jarvis.py b43 import are gone.
        # (b43's module stays: b44/b45/b46 import it for the ARGB
        # helpers.)
        self.assertNotIn("b43.log_pywebview_version(_b43_log)", JARVIS_SRC)
        self.assertNotIn("import jarvis_build43 as b43", JARVIS_SRC)
        self.assertNotIn("b43.register_loaded(cat, log=_b43_log)",
                         JARVIS_SRC)
        self.assertIn("b46.log_pywebview_version(_b46_log)", JARVIS_SRC)
        self.assertNotIn("b45.log_pywebview_version(_b45_log)", JARVIS_SRC)

    def test_b44_loaded_not_kept(self):
        # BUILD 46 does NOT keep the b44 loaded handler: it sets
        # BackColor to Transparent, which would overwrite the
        # magenta key.
        mini = self._mini()
        self.assertNotIn("b44.register_loaded(cat, log=_b44_log)", mini)

    def test_b41_fallback_thread_not_started(self):
        # BUILD 46 does NOT start the b41 fallback thread for the
        # cat window: it sets BackColor to Transparent, which
        # would overwrite the magenta key.
        self.assertNotIn("b41.force_cat_window_transparency", JARVIS_SRC)
        self.assertNotIn("_b41_fallback", JARVIS_SRC)
        self.assertNotIn("fallback thread: b41", JARVIS_SRC)

    def test_b36_dwm_thread_not_started(self):
        # BUILD 46 tests TransparencyKey ALONE (one variable at a
        # time) — the b36 empty-region blur-behind thread is NOT
        # started for the cat window.
        mini = self._mini()
        self.assertNotIn("if b36 is not None:", mini)
        self.assertNotIn("elif b36 is not None:", JARVIS_SRC)
        self.assertNotIn("b36.force_cat_window_transparency", JARVIS_SRC)

    def test_cat_window_shadow_false_and_black_background(self):
        # BUILD 48 REVERTS BUILD 47 candidate (a) (Faizan tested
        # it on his PC 2026-12-11: hands vanishing, tail trail):
        # transparent=True is RESTORED on the cat create_window
        # call — shadow=False and the black background stay. The
        # check is scoped to the call with full-line comments
        # stripped (the BUILD 48 comment documenting the revert
        # sits between the arguments and must not count as the
        # argument).
        mini = self._mini()
        start = mini.index('cat = webview.create_window("Dextor"')
        end = mini.index("js_api=api)", start) + len("js_api=api)")
        call = "\n".join(
            line for line in mini[start:end].splitlines()
            if not line.lstrip().startswith("#"))
        self.assertIn("transparent=True", call)
        self.assertIn("shadow=False", mini)
        self.assertIn('background_color="#000000"', mini)
        self.assertNotIn('background_color="#FFFFFF"', mini)

    def test_env_var_removed(self):
        # BUILD 46 REMOVES the env var — it is the prime suspect
        # for the missing text/Settings windows in BUILD 45 (the
        # only BUILD 45 change affecting ALL WebView2 windows).
        # No line setting it may remain anywhere in jarvis.py.
        mini = self._mini()
        self.assertNotIn("WEBVIEW2_DEFAULT_BACKGROUND_COLOR", JARVIS_SRC)
        self.assertNotIn("os.environ.setdefault", mini)

    def test_b45_reuses_b43_helpers(self):
        # No fourth copy of the ARGB / UI-thread logic: b45 imports
        # b43 and reuses its helpers.
        self.assertIn("import jarvis_build43 as b43", B45_SRC)
        self.assertIn("b43.color_argb", B45_SRC)
        self.assertIn("b43.format_argb", B45_SRC)
        self.assertIn("b43._run_on_ui_thread", B45_SRC)
        self.assertIn("b43.log_color_state", B45_SRC)
        self.assertIn("b43._transparent_color", B45_SRC)

    def test_marker(self):
        self.assertIn("BUILD 45", b45.BUILD45_MARKER)


class TestMarker(unittest.TestCase):
    """(f) BUILD 48 marker in the mini title + Settings list."""

    def test_mini_title_build45(self):
        mini = (ROOT / "dextor-mini.html").read_text(encoding="utf-8")
        self.assertIn('<span class="build-tag">BUILD 50</span>', mini)
        self.assertNotIn('<span class="build-tag">BUILD 47</span>', mini)
        self.assertNotIn('<span class="build-tag">BUILD 46</span>', mini)

    def test_settings_list_starts_build45(self):
        hud = (ROOT / "jarvis-hud.html").read_text(encoding="utf-8")
        for line in (b47.SETTINGS_BUILD47_LINE,
                     b46.SETTINGS_BUILD46_LINE,
                     b45.SETTINGS_BUILD45_LINE, b45.SETTINGS_BUILD44_LINE,
                     b45.SETTINGS_BUILD43_LINE, b45.SETTINGS_BUILD42_LINE,
                     b45.SETTINGS_BUILD41_LINE, b45.SETTINGS_BUILD40_LINE,
                     b45.SETTINGS_BUILD39_LINE, b45.SETTINGS_BUILD38_LINE):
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
    """(g) Build lists bundle b45 (quote intact) and keep 38-44."""

    def test_build_lists_include_b45(self):
        for fname in ("appveyor.yml", "build.bat",
                      ".github/workflows/build-exe.yml"):
            text = (ROOT / fname).read_text(encoding="utf-8")
            self.assertIn("jarvis_build45.py;.", text, fname)
            self.assertIn("--hidden-import jarvis_build45", text, fname)
            # The BUILD 43 lesson: the closing quote after
            # jarvis_build44.py;. MUST be present, or the whole
            # PyInstaller command breaks (BUILD 43 build failed).
            self.assertIn(
                '--add-data "jarvis_build44.py;." '
                '--add-data "jarvis_build45.py;."', text, fname)
            # All earlier builds are still bundled too.
            for b in ("jarvis_build38", "jarvis_build39",
                      "jarvis_build40", "jarvis_build41",
                      "jarvis_build42", "jarvis_build43",
                      "jarvis_build44"):
                self.assertIn(b, text, f"{b} missing from {fname}")

    def test_readme_mentions_build45(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("BUILD 45", text)
        self.assertIn("DWM glass", text)
        self.assertIn("TransparencyKey", text)


if __name__ == "__main__":
    unittest.main()
