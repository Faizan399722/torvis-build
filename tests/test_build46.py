"""BUILD 46 tests — TransparencyKey (magenta #FF00FF) + env var removed.

Run:  python3 -m unittest discover -s tests -v
Covers: the magenta key colour (Color.FromArgb(255, 0, 255)); the
layered-window check (GetWindowLong(hwnd, GWL_EXSTYLE=-20) &
WS_EX_LAYERED=0x00080000); the before_show handler (BackColor AND
TransparencyKey set to the SAME magenta, DefaultBackgroundColor
stays Transparent, all three ARGB read-backs + the layered check
logged, no Invoke — it runs on the UI thread); the loaded handler
(re-applies the key through the b44 single-Invoke pattern — proved
with a thread-guarded fake form, the BUILD 44 lesson); both
handlers defensive (native None / missing webview / raising setter
/ failing Win32 call / no HWND); registration on before_show +
loaded; the pywebview version log via importlib.metadata (6.2.1 has
no __version__); jarvis.py wiring (b46 in; b45 glass handlers +
b44 loaded + b42 register + b41 fallback + b36 DWM thread OUT;
the env var REMOVED); the magenta safety scan (0 magenta-ish
pixels in all 6 part PNGs, no #FF00FF in the page source); the
BUILD 46 marker; the build lists (with the closing quote after
jarvis_build45 present) and README.
No network, no windows, no real Win32/.NET calls.
"""

import sys
import threading
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jarvis  # noqa: F401  (importing jarvis must keep working)
import jarvis_build43 as b43
import jarvis_build44 as b44
import jarvis_build45 as b45
import jarvis_build46 as b46
import jarvis_build47 as b47

ROOT = Path(__file__).resolve().parent.parent
JARVIS_SRC = (ROOT / "jarvis.py").read_text(encoding="utf-8")
B46_SRC = (ROOT / "jarvis_build46.py").read_text(encoding="utf-8")


class FakeColor:
    """Stand-in for System.Drawing.Color: A/R/G/B attributes."""

    def __init__(self, a, r, g, b):
        self.A = a
        self.R = r
        self.G = g
        self.B = b


MAGENTA_C = FakeColor(255, 255, 0, 255)
TRANSPARENT_C = FakeColor(0, 255, 255, 255)
WHITE_C = FakeColor(255, 255, 255, 255)


class FakeUser32:
    """Fake user32: captures GetWindowLongW calls, returns a
    configured extended style."""

    def __init__(self, exstyle=0x00080000):
        self.exstyle = exstyle
        self.calls = []  # (hwnd, index)

    def GetWindowLongW(self, hwnd, index):
        self.calls.append((hwnd, index))
        return self.exstyle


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
    on the UI thread; BackColor and TransparencyKey are plain
    attributes. Invoke() simulates marshalling to the UI thread:
    it runs the action with the guard lifted, synchronously.
    """

    def __init__(self, invoke_required=True, hwnd=12345):
        self.BackColor = FakeColor(255, 255, 255, 255)
        self.TransparencyKey = FakeColor(255, 255, 255, 255)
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


class TestMagentaKey(unittest.TestCase):
    """(a) The key colour + the layered-window check."""

    def test_constants(self):
        self.assertEqual(b46.MAGENTA_ARGB, (255, 0, 255))
        self.assertEqual(b46.GWL_EXSTYLE, -20)
        self.assertEqual(b46.WS_EX_LAYERED, 0x00080000)

    def test_magenta_color_injected(self):
        self.assertIs(b46._magenta_color(MAGENTA_C), MAGENTA_C)

    def test_magenta_color_without_clr_returns_none(self):
        # On this Linux VM there is no pythonnet/CLR — the colour
        # is unavailable, not an error. Never raises.
        self.assertIsNone(b46._magenta_color())

    def test_is_layered_window_true(self):
        user32 = FakeUser32(exstyle=0x00080000)
        self.assertIs(b46.is_layered_window(12345, user32=user32), True)
        self.assertEqual(user32.calls, [(12345, -20)])

    def test_is_layered_window_false(self):
        # No WS_EX_LAYERED bit — the key did not take.
        user32 = FakeUser32(exstyle=0x00000000)
        self.assertIs(b46.is_layered_window(12345, user32=user32), False)

    def test_is_layered_window_ignores_other_bits(self):
        user32 = FakeUser32(exstyle=0x00080000 | 0x00040000)
        self.assertIs(b46.is_layered_window(12345, user32=user32), True)

    def test_is_layered_window_no_user32_returns_none(self):
        # On this Linux VM there is no ctypes.windll — the check
        # is unavailable, not an error. Never raises.
        self.assertIsNone(b46.is_layered_window(12345))

    def test_is_layered_window_failing_call_returns_none(self):
        class BrokenUser32:
            def GetWindowLongW(self, hwnd, index):
                raise RuntimeError("boom")

        self.assertIsNone(b46.is_layered_window(
            12345, user32=BrokenUser32()))


class TestBeforeShowHandler(unittest.TestCase):
    """(b)+(c) The before_show handler: magenta BackColor AND
    TransparencyKey, transparent WebView2, layered check, no Invoke."""

    def _run_handler(self, form=None, user32=None):
        form = form if form is not None else GuardedForm()
        form._on_ui_thread = True  # before_show runs on the UI thread
        user32 = user32 if user32 is not None else FakeUser32()
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b46.make_before_show_handler(
            window, log=log, user32=user32, color=MAGENTA_C,
            transparent=TRANSPARENT_C)
        handler()
        return form, user32, log

    def test_sets_backcolor_and_key_to_same_magenta(self):
        form, user32, log = self._run_handler()
        # Opaque magenta, ARGB=(255,255,0,255) — the SAME object on
        # both properties (the key MUST equal BackColor).
        self.assertIs(form.BackColor, MAGENTA_C)
        self.assertIs(form.TransparencyKey, MAGENTA_C)
        self.assertEqual((form.BackColor.A, form.BackColor.R,
                          form.BackColor.G, form.BackColor.B),
                         (255, 255, 0, 255))
        self.assertIn("before_show: BackColor set to Magenta", log.text())
        self.assertIn("before_show: TransparencyKey set to Magenta",
                      log.text())
        self.assertIn("before_show: BackColor reads back "
                      "ARGB=(255,255,0,255)", log.text())
        self.assertIn("before_show: TransparencyKey reads back "
                      "ARGB=(255,255,0,255)", log.text())

    def test_sets_webview_transparent_and_logs_argb(self):
        form, user32, log = self._run_handler()
        self.assertIs(form._webview._color, TRANSPARENT_C)
        self.assertIn("before_show: DefaultBackgroundColor set to "
                      "Transparent", log.text())
        self.assertIn("before_show: DefaultBackgroundColor reads back "
                      "ARGB=(0,255,255,255)", log.text())

    def test_logs_layered_window_true(self):
        form, user32, log = self._run_handler()
        self.assertIn("before_show: layered window (WS_EX_LAYERED): "
                      "True", log.text())
        self.assertEqual(user32.calls, [(12345, -20)])

    def test_logs_layered_window_false_when_key_did_not_take(self):
        user32 = FakeUser32(exstyle=0x00000000)
        form, user32, log = self._run_handler(user32=user32)
        self.assertIn("before_show: layered window (WS_EX_LAYERED): "
                      "False", log.text())

    def test_exact_log_lines_in_order(self):
        form, user32, log = self._run_handler()
        text = log.text()
        lines = [
            "before_show: handler ran",
            "before_show: native found: GuardedForm",
            "before_show: BackColor set to Magenta",
            "before_show: TransparencyKey set to Magenta",
            "before_show: DefaultBackgroundColor set to Transparent",
            "before_show: BackColor reads back ARGB=(255,255,0,255)",
            "before_show: TransparencyKey reads back ARGB=(255,255,0,255)",
            "before_show: DefaultBackgroundColor reads back "
            "ARGB=(0,255,255,255)",
            "before_show: layered window (WS_EX_LAYERED): True",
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
        form, user32, log = self._run_handler()
        self.assertEqual(form.invoke_calls, [])

    def test_handler_native_none_logs_and_returns(self):
        window = FakeWindow(native=None)
        log = LogCapture()
        handler = b46.make_before_show_handler(window, log=log,
                                               user32=FakeUser32(),
                                               color=MAGENTA_C,
                                               transparent=TRANSPARENT_C)
        handler()  # must not raise
        self.assertIn("before_show: native is None", log.text())

    def test_handler_without_webview_logs_and_continues(self):
        form = GuardedForm()
        form._webview = None  # no webview at all
        form, user32, log = self._run_handler(form=form)
        self.assertIs(form.BackColor, MAGENTA_C)
        self.assertIs(form.TransparencyKey, MAGENTA_C)
        self.assertIn("native.webview not reachable", log.text())
        # ...and the layered check still ran afterwards.
        self.assertIn("before_show: layered window (WS_EX_LAYERED): "
                      "True", log.text())

    def test_handler_backcolor_failure_logs_and_continues(self):
        class BrokenForm(GuardedForm):
            # NOTE: does NOT call super().__init__() — that would
            # assign self.BackColor and trip the raising setter.
            def __init__(self):
                self._back = FakeColor(255, 255, 255, 255)
                self._key = FakeColor(255, 255, 255, 255)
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

            @property
            def TransparencyKey(self):
                return self._key

            @TransparencyKey.setter
            def TransparencyKey(self, value):
                self._key = value

        broken = BrokenForm()
        window = FakeWindow(native=broken)
        log = LogCapture()
        handler = b46.make_before_show_handler(
            window, log=log, user32=FakeUser32(), color=MAGENTA_C,
            transparent=TRANSPARENT_C)
        handler()  # must not raise
        self.assertIn("before_show: BackColor set FAILED", log.text())
        # ...but the key set and the webview set still ran.
        self.assertIs(broken.TransparencyKey, MAGENTA_C)
        self.assertIs(broken._webview._color, TRANSPARENT_C)
        self.assertIn("before_show: TransparencyKey reads back "
                      "ARGB=(255,255,0,255)", log.text())

    def test_handler_key_failure_logs_and_continues(self):
        class BrokenKeyForm(GuardedForm):
            # NOTE: does NOT call super().__init__() — that would
            # assign self.TransparencyKey and trip the raising
            # setter (same trap as BrokenForm above).
            def __init__(self):
                self.BackColor = FakeColor(255, 255, 255, 255)
                self._key = FakeColor(255, 255, 255, 255)
                self.InvokeRequired = False
                self._on_ui_thread = True
                self.invoke_calls = []
                self._webview = GuardedWebView(self._check_ui_thread)
                self._handle = FakeHandle(12345, self._check_ui_thread)

            @property
            def TransparencyKey(self):
                return self._key

            @TransparencyKey.setter
            def TransparencyKey(self, value):
                raise RuntimeError("TransparencyKey boom")

        broken = BrokenKeyForm()
        window = FakeWindow(native=broken)
        log = LogCapture()
        handler = b46.make_before_show_handler(
            window, log=log, user32=FakeUser32(), color=MAGENTA_C,
            transparent=TRANSPARENT_C)
        handler()  # must not raise
        self.assertIn("before_show: TransparencyKey set FAILED", log.text())
        self.assertIs(broken.BackColor, MAGENTA_C)
        self.assertIn("before_show: DefaultBackgroundColor reads back "
                      "ARGB=(0,255,255,255)", log.text())

    def test_handler_no_hwnd_logs_layered_unavailable(self):
        form = GuardedForm()
        form._handle = None  # Handle is None -> no HWND
        form, user32, log = self._run_handler(form=form)
        self.assertIn("before_show: layered window check unavailable "
                      "(no HWND)", log.text())
        self.assertEqual(user32.calls, [])

    def test_handler_never_raises_on_garbage(self):
        log = LogCapture()

        class BadWindow:
            @property
            def native(self):
                raise RuntimeError("native boom")

        handler = b46.make_before_show_handler(BadWindow(), log=log,
                                               user32=FakeUser32(),
                                               color=MAGENTA_C,
                                               transparent=TRANSPARENT_C)
        handler()  # must not raise
        self.assertIn("before_show: native lookup FAILED", log.text())


class TestRegisterBeforeShow(unittest.TestCase):
    def test_registered_on_before_show_not_shown_or_loaded(self):
        window = FakeWindow(native=GuardedForm())
        log = LogCapture()
        handler = b46.register_before_show(window, log=log,
                                           user32=FakeUser32(),
                                           color=MAGENTA_C,
                                           transparent=TRANSPARENT_C)
        self.assertIsNotNone(handler)
        self.assertIn(handler, window.events.before_show._items)
        self.assertNotIn(handler, window.events.shown._items)
        self.assertNotIn(handler, window.events.loaded._items)
        self.assertIn("before_show: handler registered", log.text())

    def test_register_no_events_returns_none(self):
        log = LogCapture()
        self.assertIsNone(b46.register_before_show(object(), log=log,
                                                   user32=FakeUser32()))
        self.assertIn("before_show: registration FAILED", log.text())

    def test_register_no_before_show_returns_none(self):
        class NoBeforeShow:
            def __init__(self):
                self.native = GuardedForm()
                self.events = FakeEvents()
                del self.events.before_show

        log = LogCapture()
        self.assertIsNone(b46.register_before_show(NoBeforeShow(),
                                                   log=log,
                                                   user32=FakeUser32()))
        self.assertIn("before_show: registration FAILED", log.text())


class TestLoadedHandler(unittest.TestCase):
    """(d) The loaded handler re-applies the key — through the b44
    single-Invoke pattern (BUILD 44 lesson)."""

    def test_loaded_reapplies_key_via_invoke_and_logs_argbs(self):
        form = GuardedForm(invoke_required=True)
        # Simulate the before_show handler having already run:
        # BackColor + key are magenta, the WebView2 background
        # transparent, the window layered.
        form.BackColor = MAGENTA_C
        form.TransparencyKey = MAGENTA_C
        form._webview._color = TRANSPARENT_C
        window = FakeWindow(native=form)
        log = LogCapture()
        user32 = FakeUser32()
        handler = b46.make_loaded_handler(window, log=log, user32=user32,
                                          color=MAGENTA_C,
                                          transparent=TRANSPARENT_C)
        handler()  # runs on the (simulated) background thread
        text = log.text()
        # The work went through Invoke, not a direct call.
        self.assertTrue(form.invoke_calls,
                        "loaded handler did not use Invoke")
        # The key was re-applied on the UI thread.
        self.assertIs(form.BackColor, MAGENTA_C)
        self.assertIs(form.TransparencyKey, MAGENTA_C)
        self.assertIs(form._webview._color, TRANSPARENT_C)
        self.assertIn("loaded: handler ran", text)
        self.assertIn("loaded: native found: GuardedForm", text)
        self.assertIn("loaded: BackColor set to Magenta", text)
        self.assertIn("loaded: TransparencyKey set to Magenta", text)
        self.assertIn("loaded: DefaultBackgroundColor set to "
                      "Transparent", text)
        self.assertIn("loaded: BackColor reads back ARGB=(255,255,0,255)",
                      text)
        self.assertIn("loaded: TransparencyKey reads back "
                      "ARGB=(255,255,0,255)", text)
        self.assertIn("loaded: DefaultBackgroundColor reads back "
                      "ARGB=(0,255,255,255)", text)
        self.assertIn("loaded: layered window (WS_EX_LAYERED): True",
                      text)
        # Nothing failed — no off-UI-thread access happened (the
        # guard would have raised and the log would say FAILED).
        self.assertNotIn("FAILED", text)

    def test_loaded_direct_call_off_ui_thread_is_caught_by_guard(self):
        # InvokeRequired=False but the caller is NOT on the UI
        # thread: _work runs directly, the guard raises on the
        # Handle / webview access, and each failure is LOGGED
        # (not a hang). This is the BUILD 43 failure mode, made
        # visible — _hwnd_of returns None instead of raising, so
        # the layered check is skipped and the webview read fails.
        form = GuardedForm(invoke_required=False)
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b46.make_loaded_handler(window, log=log,
                                          user32=FakeUser32(),
                                          color=MAGENTA_C,
                                          transparent=TRANSPARENT_C)
        handler()  # must not raise, must not hang
        # The plain-attribute sets still ran (BackColor + key).
        self.assertIs(form.BackColor, MAGENTA_C)
        self.assertIs(form.TransparencyKey, MAGENTA_C)
        self.assertIn("loaded: layered window check unavailable "
                      "(no HWND)", log.text())
        self.assertIn("DefaultBackgroundColor read FAILED", log.text())

    def test_loaded_native_none_logs_and_returns(self):
        window = FakeWindow(native=None)
        log = LogCapture()
        handler = b46.make_loaded_handler(window, log=log,
                                          user32=FakeUser32())
        handler()  # must not raise
        self.assertIn("loaded: native is None", log.text())

    def test_loaded_without_webview_logs_and_continues(self):
        form = GuardedForm(invoke_required=True)
        form._webview = None  # no webview at all
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b46.make_loaded_handler(window, log=log,
                                          user32=FakeUser32(),
                                          color=MAGENTA_C,
                                          transparent=TRANSPARENT_C)
        handler()  # must not raise
        self.assertIn("native.webview not reachable", log.text())
        self.assertIn("loaded: TransparencyKey reads back "
                      "ARGB=(255,255,0,255)", log.text())

    def test_loaded_layered_false_logged(self):
        form = GuardedForm(invoke_required=True)
        window = FakeWindow(native=form)
        log = LogCapture()
        user32 = FakeUser32(exstyle=0x00000000)
        handler = b46.make_loaded_handler(window, log=log, user32=user32,
                                          color=MAGENTA_C,
                                          transparent=TRANSPARENT_C)
        handler()  # must not raise
        self.assertIn("loaded: layered window (WS_EX_LAYERED): False",
                      log.text())

    def test_loaded_never_raises_on_garbage(self):
        log = LogCapture()

        class BadWindow:
            @property
            def native(self):
                raise RuntimeError("native boom")

        handler = b46.make_loaded_handler(BadWindow(), log=log,
                                          user32=FakeUser32())
        handler()  # must not raise
        self.assertIn("loaded: native lookup FAILED", log.text())


class TestRegisterLoaded(unittest.TestCase):
    def test_registered_on_loaded_not_shown(self):
        window = FakeWindow(native=GuardedForm())
        log = LogCapture()
        handler = b46.register_loaded(window, log=log,
                                      user32=FakeUser32())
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
        self.assertIsNone(b46.register_loaded(NoLoaded(), log=log,
                                              user32=FakeUser32()))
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
            b46.log_pywebview_version(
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
            b46.log_pywebview_version(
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
            b46.log_pywebview_version(
                log, importlib_metadata=FailingMetadata(),
                webview_module=FakeWebview()),
            "unknown")
        self.assertIn("pywebview version: unknown", log.text())


class TestMagentaSafety(unittest.TestCase):
    """(e) The magenta key cannot eat the character: 0 magenta-ish
    pixels in all 6 part PNGs, no #FF00FF in the page source
    (plan §3, re-run here so a future part re-cut that adds
    magenta fails the suite loudly)."""

    def _load(self, name):
        return np.array(Image.open(ROOT / name).convert("RGBA")).astype(int)

    def test_no_magenta_pixels_in_part_pngs(self):
        # Magenta-ish = R>200, G<100, B>200, on visible pixels
        # (alpha > 10). Expected counts (2026-12-07): head
        # 125,880 visible, body 68,066, armL 5,111, armR 4,691,
        # legs 20,416, tail 7,680 — 0 magenta in any of them.
        for name in ("dextor-part-head.png", "dextor-part-body.png",
                     "dextor-part-armL.png", "dextor-part-armR.png",
                     "dextor-part-legs.png", "dextor-part-tail.png"):
            im = self._load(name)
            vis = im[:, :, 3] > 10
            magenta = (vis & (im[:, :, 0] > 200)
                       & (im[:, :, 1] < 100) & (im[:, :, 2] > 200))
            self.assertEqual(magenta.sum(), 0,
                             f"{name} has magenta pixels "
                             f"({magenta.sum()}) — the key would eat them")
            self.assertGreater(vis.sum(), 0, f"{name} has no pixels")

    def test_no_magenta_in_page_source(self):
        # BUILD 50 regression guard: NO magenta in the page at
        # all. BUILD 49's opaque magenta clear (0xff00ff) showed
        # a solid magenta box on Faizan's PC (2026-12-15) —
        # canvas pixels are not TransparencyKey-keyed.
        src = (ROOT / "dextor-cat.src.html").read_text(encoding="utf-8")
        self.assertNotIn("#FF00FF", src)
        self.assertNotIn("#ff00ff", src)
        self.assertEqual(src.count("0xff00ff"), 0)
        self.assertNotIn("KEY_MODE", src)
        self.assertIn("renderer.setClearColor(0x000000, 0);", src)
        built = (ROOT / "dextor-cat.html").read_text(encoding="utf-8")
        self.assertNotIn("#FF00FF", built)
        self.assertEqual(built.count("0xff00ff"), 0)
        self.assertNotIn("KEY_MODE", built)

    def test_black_is_not_the_key(self):
        # The character IS black in places (sunglasses, shirt,
        # 'dox') — black as the key would punch holes through it.
        # Assert the key is magenta, not black, and that black
        # pixels really exist in the parts.
        self.assertEqual(b46.MAGENTA_ARGB, (255, 0, 255))
        head = self._load("dextor-part-head.png")
        vis = head[:, :, 3] > 10
        black = (vis & (head[:, :, 0] < 30) & (head[:, :, 1] < 30)
                 & (head[:, :, 2] < 30))
        self.assertGreater(black.sum(), 0,
                           "no black pixels in head — key check moot")


class TestJarvisWiring(unittest.TestCase):
    """(f) jarvis.py wires b46 in; b45 glass + b44 loaded + b42
    register + b41 fallback + b36 DWM thread OUT; env var OUT."""

    def _mini(self):
        mini = JARVIS_SRC[JARVIS_SRC.index("def _run_mini"):]
        mini = mini[:mini.index("def _run_headless")]
        return mini

    def test_imports_b46(self):
        self.assertIn("import jarvis_build46 as b46", JARVIS_SRC)

    def test_before_show_registered_before_webview_start(self):
        mini = self._mini()
        self.assertIn("b46.register_before_show(cat, log=_b46_log)", mini)
        self.assertLess(
            mini.index("b46.register_before_show(cat, log=_b46_log)"),
            mini.index("\n    webview.start()"))

    def test_loaded_registered_before_webview_start(self):
        mini = self._mini()
        self.assertIn("b46.register_loaded(cat, log=_b46_log)", mini)
        self.assertLess(
            mini.index("b46.register_loaded(cat, log=_b46_log)"),
            mini.index("\n    webview.start()"))

    def test_b45_glass_handlers_not_registered(self):
        # BUILD 46 replaces glass with the magenta key: glass sets
        # BackColor to Black — the opposite of the key — so neither
        # glass handler may be registered, and the b45 import is
        # gone too (its only uses were the glass wiring).
        self.assertNotIn("import jarvis_build45 as b45", JARVIS_SRC)
        self.assertNotIn("b45.register_before_show(cat, log=_b45_log)",
                         JARVIS_SRC)
        self.assertNotIn("b45.register_loaded(cat, log=_b45_log)", JARVIS_SRC)
        self.assertNotIn("b45.log_pywebview_version(_b45_log)", JARVIS_SRC)

    def test_b44_loaded_not_registered(self):
        # The BUILD 44 loaded handler sets BackColor to
        # Transparent — that would overwrite the magenta key — so
        # it is NOT registered, and the b44 import is gone too
        # (its only use was that registration).
        self.assertNotIn("import jarvis_build44 as b44", JARVIS_SRC)
        self.assertNotIn("b44.register_loaded(cat, log=_b44_log)", JARVIS_SRC)

    def test_b42_register_not_called(self):
        self.assertNotIn("import jarvis_build42 as b42", JARVIS_SRC)
        self.assertNotIn("b42.register_before_show(cat, log=_b42_log)",
                         JARVIS_SRC)

    def test_b41_fallback_thread_not_started(self):
        # The b41 fallback thread sets BackColor to Transparent,
        # which would overwrite the magenta key.
        self.assertNotIn("b41.force_cat_window_transparency", JARVIS_SRC)
        self.assertNotIn("_b41_fallback", JARVIS_SRC)
        self.assertNotIn("fallback thread: b41", JARVIS_SRC)

    def test_b36_dwm_thread_not_started(self):
        # BUILD 46 tests TransparencyKey ALONE (one variable at a
        # time) — the b36 empty-region blur-behind thread is NOT
        # started for the cat window. (The b36 module stays in the
        # repo and its import stays — only the thread is skipped.)
        self.assertIn("import jarvis_build36 as b36", JARVIS_SRC)
        self.assertNotIn("if b36 is not None:", JARVIS_SRC)
        self.assertNotIn("elif b36 is not None:", JARVIS_SRC)
        self.assertNotIn("b36.force_cat_window_transparency", JARVIS_SRC)
        self.assertNotIn('kwargs={"title": "Dextor"}', JARVIS_SRC)

    def test_env_var_not_set(self):
        # BUILD 45's env var is REMOVED — it is the prime suspect
        # for the missing text/Settings windows (the only BUILD 45
        # change affecting ALL WebView2 windows). No line setting
        # it may remain anywhere in jarvis.py.
        self.assertNotIn("WEBVIEW2_DEFAULT_BACKGROUND_COLOR", JARVIS_SRC)
        self.assertNotIn("os.environ.setdefault", self._mini())

    def test_b43_not_registered(self):
        # The hanging BUILD 43 loaded handler stays uncalled.
        self.assertNotIn("b43.register_loaded(cat, log=_b43_log)", JARVIS_SRC)
        self.assertNotIn("b43.log_pywebview_version(_b43_log)", JARVIS_SRC)

    def test_pywebview_version_logged_via_b46(self):
        self.assertIn("b46.log_pywebview_version(_b46_log)", JARVIS_SRC)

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

    def test_b46_reuses_b43_helpers(self):
        # No fifth copy of the ARGB / UI-thread logic: b46 imports
        # b43 and reuses its helpers.
        self.assertIn("import jarvis_build43 as b43", B46_SRC)
        self.assertIn("b43.color_argb", B46_SRC)
        self.assertIn("b43.format_argb", B46_SRC)
        self.assertIn("b43._run_on_ui_thread", B46_SRC)
        self.assertIn("b43._transparent_color", B46_SRC)

    def test_no_invoke_in_b46_before_show_handler(self):
        # The b46 before_show handler runs on the UI thread, so
        # it must not marshal anything (no Invoke — the single-
        # Invoke pattern is for the loaded handler only).
        src = B46_SRC[B46_SRC.index("def make_before_show_handler"):]
        src = src[:src.index("def register_before_show")]
        self.assertNotIn("_run_on_ui_thread", src)
        self.assertNotIn("Invoke(", src)
        # ...while the b46 loaded handler DOES marshal (the
        # BUILD 44 lesson: never touch native.webview off the UI
        # thread).
        loaded = B46_SRC[B46_SRC.index("def make_loaded_handler"):]
        loaded = loaded[:loaded.index("def register_loaded")]
        self.assertIn("_run_on_ui_thread", loaded)

    def test_marker(self):
        self.assertIn("BUILD 46", b46.BUILD46_MARKER)
        self.assertIn("TransparencyKey", b46.BUILD46_MARKER)


class TestMarker(unittest.TestCase):
    """(g) BUILD 48 marker in the mini title + Settings list."""

    def test_mini_title_build46(self):
        mini = (ROOT / "dextor-mini.html").read_text(encoding="utf-8")
        self.assertIn('<span class="build-tag">BUILD 50</span>', mini)
        self.assertNotIn('<span class="build-tag">BUILD 47</span>', mini)
        self.assertNotIn('<span class="build-tag">BUILD 46</span>', mini)

    def test_settings_list_starts_build46(self):
        hud = (ROOT / "jarvis-hud.html").read_text(encoding="utf-8")
        for line in (b47.SETTINGS_BUILD47_LINE, b46.SETTINGS_BUILD46_LINE,
                     b46.SETTINGS_BUILD45_LINE, b46.SETTINGS_BUILD44_LINE,
                     b46.SETTINGS_BUILD43_LINE, b46.SETTINGS_BUILD42_LINE,
                     b46.SETTINGS_BUILD41_LINE, b46.SETTINGS_BUILD40_LINE,
                     b46.SETTINGS_BUILD39_LINE, b46.SETTINGS_BUILD38_LINE):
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
    """(h) Build lists bundle b46 (quote intact) and keep 38-45 —
    and BUILD 47 adds b47 with the closing quote after b46."""

    def test_build_lists_include_b46(self):
        for fname in ("appveyor.yml", "build.bat",
                      ".github/workflows/build-exe.yml"):
            text = (ROOT / fname).read_text(encoding="utf-8")
            self.assertIn("jarvis_build46.py;.", text, fname)
            self.assertIn("--hidden-import jarvis_build46", text, fname)
            # The BUILD 43 lesson: the closing quote after
            # jarvis_build45.py;. MUST be present, or the whole
            # PyInstaller command breaks (BUILD 43 build failed).
            self.assertIn(
                '--add-data "jarvis_build45.py;." '
                '--add-data "jarvis_build46.py;."', text, fname)
            # BUILD 47: b47 is bundled too, with the closing
            # quote after jarvis_build46.py;. present.
            self.assertIn("jarvis_build47.py;.", text, fname)
            self.assertIn("--hidden-import jarvis_build47", text, fname)
            self.assertIn(
                '--add-data "jarvis_build46.py;." '
                '--add-data "jarvis_build47.py;."', text, fname)
            # All earlier builds are still bundled too.
            for b in ("jarvis_build38", "jarvis_build39",
                      "jarvis_build40", "jarvis_build41",
                      "jarvis_build42", "jarvis_build43",
                      "jarvis_build44", "jarvis_build45"):
                self.assertIn(b, text, f"{b} missing from {fname}")

    def test_readme_mentions_build46(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("BUILD 46", text)
        self.assertIn("TransparencyKey", text)
        self.assertIn("magenta", text.lower())
        self.assertIn("glass is EXHAUSTED", text)


if __name__ == "__main__":
    unittest.main()
