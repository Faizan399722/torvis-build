"""BUILD 48 tests — revert candidate (a) + glow removed +
immediate load.

Faizan tested BUILD 47 on his PC on 2026-12-11 and it FAILED
WORSE: character still not loading properly, hands vanishing,
glowing effect around the character, tail outline trail,
slow loading. BUILD 48: (1) b47 WS_EX_COMPOSITED handler
unregistered + transparent=True restored (exact BUILD 46
window config, b46 TransparencyKey untouched); (2) glow
removed — CSS drop-shadow aura deleted from the cat page,
antialias:false, alphaTest:0.5, NearestFilter; (3) immediate
load — cat window hidden until the page preloads all 7 part
textures, renders one frame and signals readiness, with a
5s fallback so the cat can never stay invisible.

Run:  python3 -m unittest discover -s tests -v
Covers: the b48 ready gate (signal path, fallback path,
exactly-once under races/duplicates, timer failure, show
failure, never raises); jarvis.py wiring (b47 NOT registered,
transparent=True restored, hidden cat window, b46 handlers
still registered, gate armed before webview.start(),
native_cat_ready bridge, BUILD48 log area); the cat page
(src + built html: no drop-shadow glow, antialias off,
alphaTest, NearestFilter, preload gate, ready signal, all 7
part textures inlined); the BUILD 48 marker; the build lists
(quote intact, spike NOT bundled) and README.
No network, no windows, no real Win32/.NET calls.
"""

import sys
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jarvis  # noqa: F401  (importing jarvis must keep working)
import jarvis_build46 as b46
import jarvis_build48 as b48

ROOT = Path(__file__).resolve().parent.parent
JARVIS_SRC = (ROOT / "jarvis.py").read_text(encoding="utf-8")
CAT_SRC = (ROOT / "dextor-cat.src.html").read_text(encoding="utf-8")
CAT_HTML = (ROOT / "dextor-cat.html").read_text(encoding="utf-8")


def _cat_window_call():
    """The cat create_window call in _run_mini, with #-comments
    stripped — so an argument found here is the actual argument,
    not a comment documenting it (comments sit between the
    call's arguments)."""
    mini = JARVIS_SRC[JARVIS_SRC.index("def _run_mini"):]
    start = mini.index('cat = webview.create_window("Dextor"')
    end = mini.index("js_api=api)", start) + len("js_api=api)")
    lines = [line for line in mini[start:end].splitlines()
             if not line.lstrip().startswith("#")]
    return "\n".join(lines)


def _mini():
    mini = JARVIS_SRC[JARVIS_SRC.index("def _run_mini"):]
    return mini[:mini.index("def _run_headless")]


class LogCapture:
    def __init__(self):
        self.lines = []

    def __call__(self, line):
        self.lines.append(line)

    def text(self):
        return "\n".join(self.lines)


class FakeTimer:
    """Fake threading.Timer: records start/cancel; fire()
    runs the callback synchronously when the test chooses."""

    def __init__(self, seconds, fn):
        self.seconds = seconds
        self.fn = fn
        self.started = False
        self.cancelled = False
        self.daemon = False

    def start(self):
        self.started = True

    def cancel(self):
        self.cancelled = True

    def fire(self):
        if not self.cancelled:
            self.fn()


class FakeTimerFactory:
    def __init__(self):
        self.timers = []

    def __call__(self, seconds, fn):
        timer = FakeTimer(seconds, fn)
        self.timers.append(timer)
        return timer


class ShowCounter:
    def __init__(self, fail=False):
        self.calls = 0
        self.fail = fail

    def __call__(self):
        self.calls += 1
        if self.fail:
            raise RuntimeError("show boom")


class TestReadyGateSignalPath(unittest.TestCase):
    """(a) Signal path: page ready -> window shown once."""

    def _gate(self, show=None, log=None):
        show = show if show is not None else ShowCounter()
        log = log if log is not None else LogCapture()
        factory = FakeTimerFactory()
        gate = b48.ReadyGate(show, log=log,
                             timer_factory=factory)
        return gate, show, log, factory

    def test_signal_shows_window_exactly_once(self):
        gate, show, log, factory = self._gate()
        gate.arm()
        self.assertTrue(factory.timers[0].started)
        self.assertEqual(factory.timers[0].seconds,
                         b48.FALLBACK_SECONDS)
        self.assertTrue(gate.signal_ready())
        self.assertEqual(show.calls, 1)
        self.assertTrue(gate.shown)
        # Fallback timer cancelled after the signal won.
        self.assertTrue(factory.timers[0].cancelled)

    def test_signal_log_lines_exact_and_in_order(self):
        gate, show, log, factory = self._gate()
        gate.arm()
        gate.signal_ready()
        lines = [
            "ready-gate: handler registered (cat window hidden "
            "until page ready, fallback 5.0s)",
            "ready-gate: ready signal received",
            "ready-gate: window shown (ready signal)",
        ]
        pos = -1
        for line in lines:
            self.assertIn(line, log.text())
            self.assertGreater(log.text().index(line), pos,
                               "line out of order: %s" % line)
            pos = log.text().index(line)

    def test_double_signal_safe(self):
        gate, show, log, factory = self._gate()
        gate.arm()
        self.assertTrue(gate.signal_ready())
        self.assertFalse(gate.signal_ready())
        self.assertEqual(show.calls, 1)
        self.assertIn("ready-gate: already shown "
                      "(ready signal ignored)", log.text())

    def test_signal_before_arm_still_shows(self):
        # Page faster than wiring: signal first, arm after —
        # window shown once, fallback never re-shows.
        gate, show, log, factory = self._gate()
        self.assertTrue(gate.signal_ready())
        gate.arm()
        factory.timers[0].fire()
        self.assertEqual(show.calls, 1)


class TestReadyGateFallbackPath(unittest.TestCase):
    """(b) Fallback path: no signal -> shown anyway, once."""

    def _gate(self, show=None, log=None):
        show = show if show is not None else ShowCounter()
        log = log if log is not None else LogCapture()
        factory = FakeTimerFactory()
        gate = b48.ReadyGate(show, log=log,
                             timer_factory=factory)
        return gate, show, log, factory

    def test_fallback_shows_window_exactly_once(self):
        gate, show, log, factory = self._gate()
        gate.arm()
        factory.timers[0].fire()
        self.assertEqual(show.calls, 1)
        self.assertTrue(gate.shown)
        self.assertIn("ready-gate: fallback fired (no ready "
                      "signal in 5.0s)", log.text())
        self.assertIn("ready-gate: window shown (fallback)",
                      log.text())

    def test_late_signal_after_fallback_ignored(self):
        gate, show, log, factory = self._gate()
        gate.arm()
        factory.timers[0].fire()
        self.assertFalse(gate.signal_ready())
        self.assertEqual(show.calls, 1)

    def test_real_timer_fallback_fires(self):
        # Integration: a real threading.Timer with a tiny
        # timeout shows the window without any signal.
        show = ShowCounter()
        gate = b48.ReadyGate(show, log=LogCapture(), timeout=0.05)
        gate.arm()
        deadline = time.time() + 2.0
        while not gate.shown and time.time() < deadline:
            time.sleep(0.01)
        self.assertTrue(gate.shown)
        self.assertEqual(show.calls, 1)


class TestReadyGateRobustness(unittest.TestCase):
    """(c) The gate never raises and never leaves the cat
    invisible, whatever breaks."""

    def test_arm_twice_is_noop(self):
        factory = FakeTimerFactory()
        gate = b48.ReadyGate(ShowCounter(), log=LogCapture(),
                             timer_factory=factory)
        self.assertTrue(gate.arm())
        self.assertTrue(gate.arm())
        self.assertEqual(len(factory.timers), 1)

    def test_timer_factory_failure_shows_immediately(self):
        show = ShowCounter()
        log = LogCapture()

        def broken_factory(seconds, fn):
            raise RuntimeError("timer boom")

        gate = b48.ReadyGate(show, log=log,
                             timer_factory=broken_factory)
        gate.arm()  # must not raise
        self.assertEqual(show.calls, 1)
        self.assertIn("fallback timer FAILED", log.text())
        self.assertIn("ready-gate: window shown (timer-failure)",
                      log.text())

    def test_show_failure_logged_never_raises(self):
        show = ShowCounter(fail=True)
        log = LogCapture()
        gate = b48.ReadyGate(show, log=log,
                             timer_factory=FakeTimerFactory())
        gate.arm()
        gate.signal_ready()  # must not raise
        self.assertEqual(show.calls, 1)
        self.assertIn("ready-gate: window show FAILED "
                      "(ready signal)", log.text())

    def test_broken_log_never_raises(self):
        def broken_log(line):
            raise RuntimeError("log boom")

        show = ShowCounter()
        gate = b48.ReadyGate(show, log=broken_log,
                             timer_factory=FakeTimerFactory())
        gate.arm()
        gate.signal_ready()  # must not raise
        self.assertEqual(show.calls, 1)

    def test_concurrent_signals_show_once(self):
        show = ShowCounter()
        gate = b48.ReadyGate(show, log=LogCapture(),
                             timer_factory=FakeTimerFactory())
        gate.arm()
        barrier = threading.Barrier(16)

        def hit():
            barrier.wait()
            gate.signal_ready()

        threads = [threading.Thread(target=hit)
                   for _ in range(16)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(show.calls, 1)

    def test_register_ready_gate_arms_and_returns_gate(self):
        class FakeWindow:
            def __init__(self):
                self.shown = 0

            def show(self):
                self.shown += 1

        window = FakeWindow()
        log = LogCapture()
        factory = FakeTimerFactory()
        gate = b48.register_ready_gate(window, log=log,
                                       timer_factory=factory)
        self.assertIsNotNone(gate)
        self.assertIn("ready-gate: handler registered",
                      log.text())
        gate.signal_ready()
        self.assertEqual(window.shown, 1)

    def test_register_no_show_returns_none(self):
        log = LogCapture()
        self.assertIsNone(b48.register_ready_gate(object(),
                                                  log=log))
        self.assertIn("ready-gate: registration FAILED",
                      log.text())

    def test_fallback_seconds_is_five(self):
        self.assertEqual(b48.FALLBACK_SECONDS, 5.0)


class TestJarvisWiring(unittest.TestCase):
    """(d) jarvis.py: candidate (a) reverted, gate wired,
    b46 key untouched."""

    def test_imports_b48(self):
        self.assertIn("import jarvis_build48 as b48", JARVIS_SRC)

    def test_b47_handler_not_registered(self):
        # BUILD 48 revert: WS_EX_COMPOSITED handler unwired.
        self.assertNotIn("b47.register_before_show", JARVIS_SRC)
        self.assertNotIn("_b47_log", JARVIS_SRC)
        self.assertNotIn('log_error("BUILD47"', JARVIS_SRC)

    def test_transparent_restored_on_cat_window_call(self):
        call = _cat_window_call()
        self.assertIn("transparent=True", call)
        self.assertIn("frameless=True", call)
        self.assertIn("on_top=True", call)
        self.assertIn("shadow=False", call)
        self.assertIn('background_color="#000000"', call)
        self.assertNotIn('background_color="#FFFFFF"', call)

    def test_cat_window_created_hidden_behind_gate(self):
        call = _cat_window_call()
        self.assertIn("hidden=(b48 is not None)", call)

    def test_b46_handlers_still_registered(self):
        mini = _mini()
        self.assertIn("b46.register_before_show(cat, log=_b46_log)",
                      mini)
        self.assertIn("b46.register_loaded(cat, log=_b46_log)",
                      mini)
        self.assertIn("import jarvis_build46 as b46", JARVIS_SRC)
        self.assertEqual(b46.MAGENTA_ARGB, (255, 0, 255))

    def test_gate_armed_before_webview_start(self):
        mini = _mini()
        self.assertIn("b48.register_ready_gate(cat,", mini)
        self.assertIn("api._b48_gate", mini)
        self.assertLess(
            mini.index("b46.register_loaded(cat, log=_b46_log)"),
            mini.index("b48.register_ready_gate(cat,"))
        self.assertLess(
            mini.index("b48.register_ready_gate(cat,"),
            mini.index("\n    webview.start()"))

    def test_gate_failure_shows_window_directly(self):
        # Never invisible: if arming fails, jarvis.py shows
        # the cat window itself.
        mini = _mini()
        self.assertIn("if api._b48_gate is None:", mini)
        self.assertIn("cat.show()", mini)

    def test_native_cat_ready_bridge(self):
        self.assertIn("def native_cat_ready(self):", JARVIS_SRC)
        self.assertIn("gate.signal_ready()", JARVIS_SRC)

    def test_b48_log_area_is_build48(self):
        self.assertIn('log_error("BUILD48", line)', _mini())

    def test_no_dwm_glass_or_env_var_reintroduced(self):
        self.assertNotIn("DwmExtendFrameIntoClientArea",
                         JARVIS_SRC)
        self.assertNotIn("b45.register_before_show", JARVIS_SRC)
        self.assertNotIn("WEBVIEW2_DEFAULT_BACKGROUND_COLOR",
                         JARVIS_SRC)

    def test_no_key_colour_switch(self):
        self.assertNotIn("0x00FF00", JARVIS_SRC)
        self.assertNotIn("#00FF00", JARVIS_SRC)
        self.assertNotIn("lime", JARVIS_SRC.lower())


class TestCatPageGlowAndLoad(unittest.TestCase):
    """(e) Cat page (src + built): glow gone, hard edges,
    preload gate, ready signal."""

    def test_no_drop_shadow_glow(self):
        for name, text in (("src", CAT_SRC), ("built", CAT_HTML)):
            self.assertNotIn("drop-shadow(", text, name)
            self.assertNotIn("filter:", text, name)

    def test_antialias_off(self):
        for name, text in (("src", CAT_SRC), ("built", CAT_HTML)):
            self.assertIn("antialias: false", text, name)
            self.assertNotIn("antialias: true", text, name)

    def test_alpha_test_on_part_and_mouth_materials(self):
        for name, text in (("src", CAT_SRC), ("built", CAT_HTML)):
            self.assertGreaterEqual(text.count("alphaTest: 0.5"),
                                    2, name)

    def test_nearest_filter_no_mipmaps(self):
        for name, text in (("src", CAT_SRC), ("built", CAT_HTML)):
            self.assertIn("t.magFilter = THREE.NearestFilter",
                          text, name)
            self.assertIn("t.minFilter = THREE.NearestFilter",
                          text, name)
            self.assertIn("t.generateMipmaps = false", text, name)

    def test_preload_gate_present(self):
        for name, text in (("src", CAT_SRC), ("built", CAT_HTML)):
            self.assertIn("_partTexTotal", text, name)
            self.assertIn("_partTexSettled", text, name)
            self.assertIn("_armCatGate();", text, name)
            self.assertIn("signalCatReady", text, name)
            self.assertIn("native_cat_ready", text, name)

    def test_animate_not_started_immediately(self):
        # The start section arms the gate instead of calling
        # animate() directly; animate() runs only from
        # _startCat after textures settle + first frame.
        start = CAT_SRC[CAT_SRC.index("resetPose();"):]
        self.assertIn("_armCatGate();", start)
        self.assertNotIn("\n  animate();", start)
        gate = CAT_SRC[CAT_SRC.index("function _startCat()"):]
        gate = gate[:gate.index("function _maybeStartCat()")]
        self.assertIn("renderer.render(scene, camera)", gate)
        self.assertIn("animate();", gate)
        self.assertIn("signalCatReady();", gate)

    def test_all_seven_part_textures_preloaded(self):
        # Every partTexture/makePart call registers with the
        # gate (partTexture increments the total), and all 7
        # part images are still the ones loaded.
        for part in ("tail", "legs", "body", "armL", "armR",
                     "head"):
            self.assertIn('makePart("dextor-part-%s.png"' % part,
                          CAT_SRC)
        self.assertIn('partTexture("dextor-part-head-sleep.png")',
                      CAT_SRC)
        self.assertIn("_partTexTotal++;", CAT_SRC)

    def test_built_html_inlines_all_parts(self):
        self.assertEqual(CAT_HTML.count("data:image/png;base64,"),
                         7)
        self.assertNotIn("dextor-part-", CAT_HTML)
        self.assertNotIn('src="three.min.js"', CAT_HTML)

    def test_ready_signal_guarded_for_standalone(self):
        # Browser/Space preview has no pywebview: the signal
        # must be guarded so the page still runs standalone.
        sig = CAT_SRC[CAT_SRC.index("function signalCatReady()"):]
        sig = sig[:sig.index("window.__dextorCatReady = true;")
                  + 200]
        self.assertIn("window.pywebview && window.pywebview.api",
                      CAT_SRC)
        self.assertIn("__dextorCatReady", sig)


class TestMarker(unittest.TestCase):
    """(f) BUILD 48 marker in the mini title + Settings list."""

    def test_mini_title_build48(self):
        mini = (ROOT / "dextor-mini.html").read_text(
            encoding="utf-8")
        self.assertIn('<span class="build-tag">BUILD 48</span>',
                      mini)
        self.assertNotIn(
            '<span class="build-tag">BUILD 47</span>', mini)

    def test_settings_list_starts_build48(self):
        hud = (ROOT / "jarvis-hud.html").read_text(
            encoding="utf-8")
        for line in (b48.SETTINGS_BUILD48_LINE,
                     b48.SETTINGS_BUILD47_LINE,
                     b48.SETTINGS_BUILD46_LINE,
                     b48.SETTINGS_BUILD45_LINE,
                     b48.SETTINGS_BUILD44_LINE,
                     b48.SETTINGS_BUILD43_LINE,
                     b48.SETTINGS_BUILD42_LINE,
                     b48.SETTINGS_BUILD41_LINE,
                     b48.SETTINGS_BUILD40_LINE,
                     b48.SETTINGS_BUILD39_LINE,
                     b48.SETTINGS_BUILD38_LINE):
            self.assertIn(line, hud)
        self.assertLess(hud.index("BUILD 48"),
                        hud.index("BUILD 47"))
        self.assertLess(hud.index("BUILD 47"),
                        hud.index("BUILD 46"))
        self.assertLess(hud.index("BUILD 46"),
                        hud.index("BUILD 45"))

    def test_marker_text_is_honest(self):
        # The marker must NOT claim the flicker is fixed: it
        # says revert + glow removed + immediate load, and
        # that flicker elimination is NOT claimed.
        self.assertIn("BUILD 48", b48.BUILD48_MARKER)
        self.assertIn("REVERT", b48.BUILD48_MARKER)
        self.assertIn("NOT claimed", b48.BUILD48_MARKER)
        self.assertNotIn("fixed", b48.BUILD48_MARKER.lower())


class TestBuildListsAndReadme(unittest.TestCase):
    """(g) Build lists bundle b48 (quote intact) and keep
    38-47; the spike stays standalone, NOT bundled."""

    def test_build_lists_include_b48(self):
        for fname in ("appveyor.yml", "build.bat",
                      ".github/workflows/build-exe.yml"):
            text = (ROOT / fname).read_text(encoding="utf-8")
            self.assertIn("jarvis_build48.py;.", text, fname)
            self.assertIn("--hidden-import jarvis_build48",
                          text, fname)
            # The BUILD 43 lesson: the closing quote after
            # jarvis_build47.py;. MUST be present.
            self.assertIn(
                '--add-data "jarvis_build47.py;." '
                '--add-data "jarvis_build48.py;."', text, fname)
            self.assertEqual(text.count('"') % 2, 0, fname)
            for b in ("jarvis_build38", "jarvis_build39",
                      "jarvis_build40", "jarvis_build41",
                      "jarvis_build42", "jarvis_build43",
                      "jarvis_build44", "jarvis_build45",
                      "jarvis_build46", "jarvis_build47"):
                self.assertIn(b, text, f"{b} missing from {fname}")

    def test_spike_not_bundled(self):
        for fname in ("appveyor.yml", "build.bat",
                      ".github/workflows/build-exe.yml"):
            text = (ROOT / fname).read_text(encoding="utf-8")
            self.assertNotIn("spike_composition", text, fname)

    def test_readme_mentions_build48_honestly(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("BUILD 48", text)
        self.assertIn("FAILED WORSE", text)
        self.assertIn("does NOT claim the flicker is", text)
        self.assertIn("WS_EX_COMPOSITED", text)


if __name__ == "__main__":
    unittest.main()
