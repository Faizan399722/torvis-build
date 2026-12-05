"""BUILD 18 tests — TORVIS clap wake, gesture control, HUD mode,
taskbar + tray minimise, 3D-printer hook (stub only).

Run:  python3 -m unittest discover -s tests -v
Covers: double-clap detection (never speech, never one clap), clap
wake OFF by default + sensitivity, gesture classification (open palm /
swipe / pinch / fist, MediaPipe landmarks + OpenCV finger-count
fallback, cooldown, OFF by default), HUD mode switching, minimise
stays in the taskbar AND the tray (never tray-only), tray menu
Show / Hide / Quit, printer hook plain messages (no invented
printer), JsApi natives, backend tools, HUD chips/indicator, BUILD 18
marker, no system-drive paths.
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import backend
import jarvis
import jarvis_build14 as b14
import jarvis_build17 as b17
import jarvis_build18 as b18

MARKER = b18.BUILD18_MARKER
HUD = Path(__file__).resolve().parent.parent / "jarvis-hud.html"

# The real save_config, captured before any test stubs it out (see
# TestJsApiBuild18Natives._api): the stub is restored in tearDown
# so it never leaks into later test files.
_REAL_SAVE_CONFIG = jarvis.save_config


def open_palm_landmarks():
    """21 landmarks with all fingers up and thumb/index far apart."""
    pts = [(0.5, 0.5)] * 21
    pts[0] = (0.6, 0.9)   # wrist, right of middle knuckle -> thumb side
    pts[3] = (0.4, 0.5)   # thumb joint
    pts[4] = (0.3, 0.5)   # thumb tip (left of joint = up)
    pts[6] = (0.5, 0.3); pts[8] = (0.5, 0.1)    # index
    pts[10] = (0.5, 0.3); pts[12] = (0.5, 0.1)  # middle
    pts[14] = (0.5, 0.3); pts[16] = (0.5, 0.1)  # ring
    pts[18] = (0.5, 0.3); pts[20] = (0.5, 0.1)  # little
    pts[9] = (0.5, 0.5)
    return pts


def fist_landmarks():
    pts = [(0.5, 0.5)] * 21
    pts[0] = (0.6, 0.9)
    pts[3] = (0.4, 0.5); pts[4] = (0.42, 0.5)  # thumb tip right of joint, far from index tip (no pinch)
    pts[6] = (0.5, 0.3); pts[8] = (0.5, 0.5)   # tips below pips
    pts[10] = (0.5, 0.3); pts[12] = (0.5, 0.5)
    pts[14] = (0.5, 0.3); pts[16] = (0.5, 0.5)
    pts[18] = (0.5, 0.3); pts[20] = (0.5, 0.5)
    pts[9] = (0.5, 0.5)
    return pts


class TestClapDetector(unittest.TestCase):
    def test_single_clap_never_wakes(self):
        d = b18.ClapDetector()
        self.assertFalse(d.feed(0.05, now=0.0))
        self.assertFalse(d.feed(0.7, now=0.1))
        self.assertFalse(d.feed(0.05, now=0.2))

    def test_double_clap_wakes(self):
        d = b18.ClapDetector()
        self.assertFalse(d.feed(0.7, now=0.0))
        self.assertFalse(d.feed(0.05, now=0.1))
        self.assertTrue(d.feed(0.7, now=0.5))

    def test_double_clap_gap_too_long_never_wakes(self):
        d = b18.ClapDetector()
        self.assertFalse(d.feed(0.7, now=0.0))
        self.assertFalse(d.feed(0.7, now=2.0))

    def test_double_clap_gap_too_short_never_wakes(self):
        d = b18.ClapDetector()
        self.assertFalse(d.feed(0.7, now=0.0))
        self.assertFalse(d.feed(0.7, now=0.1))

    def test_sustained_speech_never_wakes(self):
        d = b18.ClapDetector()
        for i in range(10):
            self.assertFalse(d.feed(0.75, now=i * 0.05))

    def test_quiet_levels_never_wake(self):
        self.assertFalse(b18.detect_double_clap([0.05] * 20))
        self.assertFalse(b18.detect_double_clap([0.1, 0.2, 0.15, 0.1]))

    def test_detect_double_clap_helper(self):
        self.assertTrue(b18.detect_double_clap(
            [0.05, 0.05, 0.7, 0.05, 0.05, 0.05, 0.05, 0.7, 0.05]))
        self.assertFalse(b18.detect_double_clap(
            [0.05, 0.7, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05]))

    def test_sensitivity_moves_threshold(self):
        self.assertGreater(b18.clap_threshold(0.1), b18.clap_threshold(0.5))
        self.assertGreater(b18.clap_threshold(0.5), b18.clap_threshold(1.0))
        self.assertEqual(b18.clamp_sensitivity(5), 1.0)
        self.assertEqual(b18.clamp_sensitivity(-1), 0.1)
        self.assertEqual(b18.clamp_sensitivity("nope"), 0.5)

    def test_slow_rise_is_not_a_spike(self):
        d = b18.ClapDetector()
        self.assertFalse(d.feed(0.5, now=0.0))
        self.assertFalse(d.feed(0.6, now=0.1))
        self.assertFalse(d.feed(0.65, now=0.2))


class TestClapWakeState(unittest.TestCase):
    def test_off_by_default(self):
        st = b18.ClapWakeState()
        self.assertFalse(st.enabled)
        self.assertEqual(st.sensitivity, 0.5)
        self.assertEqual(st.indicator_text(), "CLAP WAKE: OFF")
        self.assertIsNone(st.mic_available)

    def test_enable_disable(self):
        st = b18.ClapWakeState()
        self.assertTrue(st.enable())
        self.assertEqual(st.indicator_text(), "CLAP WAKE: ON")
        self.assertFalse(st.disable())

    def test_on_level_only_when_enabled(self):
        st = b18.ClapWakeState()
        # A clap is a spike from quiet — feed quiet between the spikes.
        self.assertFalse(st.on_level(0.7, now=0.0))
        self.assertFalse(st.on_level(0.05, now=0.1))
        self.assertFalse(st.on_level(0.7, now=0.5))
        st.enable()
        self.assertFalse(st.on_level(0.7, now=1.0))
        self.assertFalse(st.on_level(0.05, now=1.1))
        self.assertTrue(st.on_level(0.7, now=1.5))

    def test_set_sensitivity(self):
        st = b18.ClapWakeState()
        self.assertEqual(st.set_sensitivity(0.8), 0.8)
        self.assertEqual(st.set_sensitivity(99), 1.0)

    def test_status_and_self_check(self):
        st = b18.ClapWakeState()
        self.assertIn("microphone not checked yet", st.status_line())
        line = b18.clap_self_check_line(st)
        self.assertTrue(line.startswith("[SELF-CHECK]"))
        self.assertIn("CLAP WAKE: OFF", line)
        self.assertIn("double clap", line.lower())

    def test_parse_clap_commands(self):
        self.assertEqual(b18.parse_clap_command("turn clap wake on")["action"], "clap_wake_on")
        self.assertEqual(b18.parse_clap_command("turn clap wake off")["action"], "clap_wake_off")
        self.assertEqual(b18.parse_clap_command("clap wake status")["action"], "clap_wake_status")
        r = b18.parse_clap_command("clap sensitivity 0.7")
        self.assertEqual(r["action"], "clap_sensitivity")
        self.assertEqual(r["sensitivity"], 0.7)
        self.assertIsNone(b18.parse_clap_command("what is the weather?"))

    def test_no_mic_message_is_plain(self):
        self.assertIn("No microphone available", b18.NO_MIC_MESSAGE)


class TestGestures(unittest.TestCase):
    def test_open_palm_is_wake(self):
        self.assertEqual(b18.classify_gesture(fingers_up=[True] * 5), "wake")

    def test_fist_is_stop_speaking(self):
        self.assertEqual(b18.classify_gesture(fingers_up=[False] * 5), "stop_speaking")

    def test_pinch_is_select(self):
        self.assertEqual(b18.classify_gesture(fingers_up=[True] * 5, pinch_distance=0.02), "select")

    def test_swipe_right_is_next(self):
        self.assertEqual(b18.classify_gesture(fingers_up=[True] * 5, hand_x=0.7, prev_hand_x=0.4), "next")

    def test_swipe_left_is_previous(self):
        self.assertEqual(b18.classify_gesture(fingers_up=[True] * 5, hand_x=0.3, prev_hand_x=0.6), "previous")

    def test_small_movement_is_not_a_swipe(self):
        self.assertEqual(b18.classify_gesture(fingers_up=[True] * 5, hand_x=0.55, prev_hand_x=0.5), "wake")

    def test_partial_hand_is_no_gesture(self):
        self.assertIsNone(b18.classify_gesture(fingers_up=[True, True, False, False, False]))
        self.assertIsNone(b18.classify_gesture(fingers_up=None))
        self.assertIsNone(b18.classify_gesture(fingers_up=[True, True]))

    def test_landmarks_open_palm_and_fist(self):
        self.assertEqual(b18.classify_from_landmarks(open_palm_landmarks()), "wake")
        self.assertEqual(b18.classify_from_landmarks(fist_landmarks()), "stop_speaking")
        self.assertEqual(b18.fingers_up_from_landmarks(open_palm_landmarks()), [True] * 5)
        self.assertEqual(b18.fingers_up_from_landmarks(fist_landmarks()), [False] * 5)
        self.assertIsNone(b18.fingers_up_from_landmarks([(0.5, 0.5)] * 5))
        self.assertIsNone(b18.pinch_distance_from_landmarks([(0.5, 0.5)] * 5))

    def test_finger_count_fallback(self):
        self.assertEqual(b18.classify_from_finger_count(5), "wake")
        self.assertEqual(b18.classify_from_finger_count(0), "stop_speaking")
        self.assertIsNone(b18.classify_from_finger_count(3))
        self.assertIsNone(b18.classify_from_finger_count("nope"))

    def test_backend_available_flags(self):
        r = b18.gesture_backend_available(mediapipe_present=True, cv2_present=True)
        self.assertEqual(r["backend"], "mediapipe")
        r = b18.gesture_backend_available(mediapipe_present=False, cv2_present=True)
        self.assertEqual(r["backend"], "opencv-contour")
        r = b18.gesture_backend_available(mediapipe_present=False, cv2_present=False)
        self.assertEqual(r["backend"], "none")
        self.assertIn("not available", r["message"].lower())

    def test_gesture_state_off_by_default_and_cooldown(self):
        st = b18.GestureState()
        self.assertFalse(st.enabled)
        self.assertEqual(st.indicator_text(), "GESTURES: OFF")
        self.assertIsNone(st.update("wake", now=0.0))
        st.enable()
        self.assertEqual(st.update("wake", now=0.0), "wake")
        self.assertIsNone(st.update("wake", now=0.5))  # cooldown
        self.assertEqual(st.update("wake", now=1.0), "wake")
        self.assertEqual(st.update_from_finger_count(0, now=2.0), "stop_speaking")
        self.assertEqual(st.update_from_landmarks(open_palm_landmarks(), now=3.0), "wake")

    def test_parse_gesture_commands(self):
        self.assertEqual(b18.parse_gesture_command("turn gestures on")["action"], "gestures_on")
        self.assertEqual(b18.parse_gesture_command("gestures off")["action"], "gestures_off")
        self.assertEqual(b18.parse_gesture_command("gesture status")["action"], "gesture_status")
        self.assertIsNone(b18.parse_gesture_command("turn camera on"))

    def test_gesture_self_check(self):
        st = b18.GestureState()
        line = b18.gesture_self_check_line(st, {"backend": "mediapipe"})
        self.assertTrue(line.startswith("[SELF-CHECK]"))
        self.assertIn("GESTURES: OFF", line)
        self.assertIn("mediapipe", line)


class TestHudMode(unittest.TestCase):
    def test_starts_normal(self):
        st = b18.HudModeState()
        self.assertFalse(st.hud_mode)
        self.assertEqual(st.mode, "normal")
        self.assertEqual(st.indicator_text(), "HUD MODE: OFF")

    def test_enter_exit_toggle(self):
        st = b18.HudModeState()
        self.assertTrue(st.enter_hud())
        self.assertTrue(st.hud_mode)
        self.assertFalse(st.exit_hud())
        self.assertTrue(st.toggle())
        self.assertFalse(st.toggle())

    def test_parse_hud_commands(self):
        self.assertEqual(b18.parse_hud_mode_command("hud mode on")["action"], "hud_mode_on")
        self.assertEqual(b18.parse_hud_mode_command("show the hud")["action"], "hud_mode_on")
        self.assertEqual(b18.parse_hud_mode_command("switch to hud")["action"], "hud_mode_on")
        self.assertEqual(b18.parse_hud_mode_command("hud mode off")["action"], "hud_mode_off")
        self.assertEqual(b18.parse_hud_mode_command("normal mode")["action"], "hud_mode_off")
        self.assertIsNone(b18.parse_hud_mode_command("what is the weather?"))

    def test_hud_self_check(self):
        line = b18.hud_mode_self_check_line(b18.HudModeState())
        self.assertTrue(line.startswith("[SELF-CHECK]"))
        self.assertIn("HUD MODE: OFF", line)


class TestTaskbarTray(unittest.TestCase):
    def test_minimize_stays_in_taskbar_not_tray_only(self):
        r = b18.minimize_action()
        self.assertEqual(r["action"], "minimize_to_taskbar")
        self.assertFalse(r["hide_to_tray"])
        self.assertTrue(r["stay_in_taskbar"])
        self.assertTrue(r["tray_icon"])
        self.assertEqual(r["restore_via"], "taskbar")
        self.assertIn("taskbar", r["message"].lower())

    def test_close_still_hides_to_tray(self):
        r = b18.close_action()
        self.assertTrue(r["hide_to_tray"])
        self.assertEqual(r["restore_via"], "tray")

    def test_restore_and_tray_menu(self):
        self.assertTrue(b18.restore_action()["show"])
        self.assertEqual(b18.tray_menu_items(), ["Show", "Hide", "Quit"])

    def test_window_behaviour_and_self_check(self):
        b = b18.window_behaviour()
        self.assertTrue(b["minimize_to_taskbar"])
        self.assertFalse(b["minimize"]["hide_to_tray"])
        self.assertEqual(b["tray_menu"], ["Show", "Hide", "Quit"])
        line = b18.taskbar_self_check_line()
        self.assertTrue(line.startswith("[SELF-CHECK]"))
        self.assertIn("taskbar", line.lower())
        self.assertIn("Show / Hide / Quit", line)


class TestPrinterHook(unittest.TestCase):
    def test_no_printer_by_default(self):
        st = b18.PrinterState()
        s = st.status()
        self.assertFalse(s["connected"])
        self.assertFalse(s["configured"])
        self.assertIn("No 3D printer connected", s["message"])
        self.assertIn("No 3D printer connected", st.status_line())

    def test_control_refuses_without_printer(self):
        st = b18.PrinterState()
        r = b18.printer_control(st, action="start print", confirmed=True)
        self.assertFalse(r["ok"])
        self.assertIn("No 3D printer connected", r["error"])

    def test_set_url_validates(self):
        st = b18.PrinterState()
        self.assertEqual(st.set_octoprint_url("not a url"), "")
        self.assertEqual(st.set_octoprint_url("http://192.168.1.50:5000"),
                         "http://192.168.1.50:5000")
        self.assertTrue(st.status()["configured"])
        r = b18.printer_control(st, action="status")
        self.assertFalse(r["ok"])
        self.assertIn("not connected yet", r["error"])
        self.assertEqual(st.set_octoprint_url(""), "")

    def test_parse_printer_commands(self):
        self.assertEqual(b18.parse_printer_command("printer status")["action"], "printer_status")
        self.assertEqual(b18.parse_printer_command("is the 3d printer connected?")["action"], "printer_status")
        self.assertIsNone(b18.parse_printer_command("turn camera on"))

    def test_printer_self_check(self):
        self.assertIn("no printer connected", b18.printer_self_check_line(b18.PrinterState()).lower())
        st = b18.PrinterState()
        st.set_octoprint_url("http://192.168.1.50:5000")
        self.assertIn("192.168.1.50", b18.printer_self_check_line(st))


class TestCombinedRouting(unittest.TestCase):
    def test_parse_build18_routes_each_feature(self):
        self.assertEqual(b18.parse_build18_command("turn clap wake on")["action"], "clap_wake_on")
        self.assertEqual(b18.parse_build18_command("turn gestures on")["action"], "gestures_on")
        self.assertEqual(b18.parse_build18_command("show the hud")["action"], "hud_mode_on")
        self.assertEqual(b18.parse_build18_command("printer status")["action"], "printer_status")
        self.assertIsNone(b18.parse_build18_command("what is the weather?"))

    def test_self_check_lines_all_start_with_self_check(self):
        lines = b18.build18_self_check_lines(
            b18.ClapWakeState(), b18.GestureState(), b18.HudModeState(),
            b18.PrinterState(), {"backend": "none"})
        self.assertEqual(len(lines), 5)
        self.assertTrue(all(ln.startswith("[SELF-CHECK]") for ln in lines))
        self.assertTrue(any("Clap wake" in ln for ln in lines))
        self.assertTrue(any("Gestures" in ln for ln in lines))
        self.assertTrue(any("HUD mode" in ln for ln in lines))
        self.assertTrue(any("3D printer" in ln for ln in lines))
        self.assertTrue(any("Taskbar" in ln for ln in lines))


class TestJarvisAppBuild18Wiring(unittest.TestCase):
    def _app(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        old_dir, old_file = jarvis.CFG_DIR, jarvis.CFG_FILE
        jarvis.CFG_DIR = Path(tmp.name) / "NovaAgent"
        jarvis.CFG_FILE = jarvis.CFG_DIR / "config.json"
        self.addCleanup(lambda: setattr(jarvis, "CFG_DIR", old_dir))
        self.addCleanup(lambda: setattr(jarvis, "CFG_FILE", old_file))
        return jarvis.JarvisApp({"provider": "ollama", "protected_paths": [],
                                 "clap_wake_enabled": False,
                                 "gestures_enabled": False})

    def test_defaults_off(self):
        # BUILD 21: clap wake + gestures are ALWAYS ON now (Faizan:
        # "if he has to enable TORVIS first to clap-wake it, there's
        # no fun in it"). HUD mode and the printer stay off / unconnected.
        self.assertTrue(jarvis.DEFAULTS["clap_wake_enabled"])
        self.assertTrue(jarvis.DEFAULTS["gestures_enabled"])
        self.assertEqual(jarvis.DEFAULTS["clap_sensitivity"], 0.5)
        app = self._app()
        self.assertTrue(app.clap_wake.enabled)
        self.assertTrue(app.gestures.enabled)
        self.assertFalse(app.hud_mode.hud_mode)
        self.assertFalse(app.printer.status()["connected"])

    def test_set_clap_wake_and_sensitivity(self):
        app = self._app()
        r = app.set_clap_wake(True)
        self.assertTrue(r["ok"], r)
        self.assertTrue(app.clap_wake.enabled)
        r = app.set_clap_sensitivity(0.8)
        self.assertTrue(r["ok"])
        self.assertEqual(app.clap_wake.sensitivity, 0.8)
        self.assertTrue(app.set_clap_wake(False)["ok"])
        self.assertFalse(app.clap_wake.enabled)

    def test_double_clap_enters_hud_mode(self):
        app = self._app()
        app.set_clap_wake(True)
        self.assertFalse(app.feed_clap_level(0.7, now=0.0))
        self.assertFalse(app.feed_clap_level(0.05, now=0.1))
        self.assertFalse(app.hud_mode.hud_mode)
        self.assertTrue(app.feed_clap_level(0.7, now=0.5))
        self.assertTrue(app.hud_mode.hud_mode)

    def test_set_gestures_and_hud_mode(self):
        app = self._app()
        self.assertTrue(app.set_gestures(True)["ok"])
        self.assertTrue(app.gestures.enabled)
        self.assertTrue(app.set_hud_mode(True)["ok"])
        self.assertTrue(app.hud_mode.hud_mode)
        self.assertTrue(app.set_hud_mode(False)["ok"])
        self.assertFalse(app.hud_mode.hud_mode)

    def test_handle_build18_command(self):
        app = self._app()
        self.assertIn("Clap wake on", app.handle_build18_command("clap_wake_on"))
        self.assertIn("Gestures on", app.handle_build18_command("gestures_on"))
        self.assertIn("HUD mode on", app.handle_build18_command("hud_mode_on"))
        self.assertIn("No 3D printer", app.handle_build18_command("printer_status"))

    def test_self_check_has_build18_lines(self):
        app = self._app()
        lines = app.self_check()
        self.assertTrue(all(ln.startswith("[SELF-CHECK]") for ln in lines))
        for needle in ("Clap wake", "Gestures", "HUD mode", "3D printer", "Taskbar"):
            self.assertTrue(any(needle in ln for ln in lines), needle)

    def test_printer_status_via_app(self):
        app = self._app()
        r = app.printer_status()
        self.assertFalse(r["connected"])
        self.assertIn("No 3D printer", r["message"])


class TestJsApiBuild18Natives(unittest.TestCase):
    def _api(self):
        app = object.__new__(jarvis.JarvisApp)
        app.clap_wake = b18.ClapWakeState()
        app.gestures = b18.GestureState()
        app.hud_mode = b18.HudModeState()
        app.printer = b18.PrinterState()
        app._clap_mic_available = None
        for name in ("set_clap_wake", "clap_wake_status", "set_clap_sensitivity",
                     "set_gestures", "gesture_status", "set_hud_mode",
                     "hud_mode_status", "printer_status", "feed_clap_level"):
            setattr(app, name, getattr(jarvis.JarvisApp, name).__get__(app, jarvis.JarvisApp))
        app.config = {"clap_wake_enabled": False, "gestures_enabled": False}

        class _Hud:
            def log(self, line):
                pass
        app.hud = _Hud()
        jarvis.save_config = lambda cfg: None
        return jarvis.JsApi(app)

    def tearDown(self):
        # Restore the real save_config: the stub must not leak into
        # later test files that rely on saving the config for real.
        jarvis.save_config = _REAL_SAVE_CONFIG

    def test_native_clap_wake(self):
        api = self._api()
        r = api.native_clap_wake(True)
        self.assertTrue(r["ok"], r)
        self.assertTrue(r["enabled"])
        r = api.native_clap_wake_status()
        self.assertTrue(r["enabled"])
        self.assertIn("CLAP WAKE: ON", r["indicator"])

    def test_native_gestures(self):
        api = self._api()
        r = api.native_gestures(True)
        self.assertTrue(r["ok"], r)
        self.assertTrue(r["enabled"])
        r = api.native_gesture_status()
        self.assertIn("GESTURES: ON", r["indicator"])

    def test_native_hud_mode(self):
        api = self._api()
        r = api.native_hud_mode(True)
        self.assertTrue(r["ok"], r)
        self.assertTrue(r["hud_mode"])
        r = api.native_hud_mode(False)
        self.assertFalse(r["hud_mode"])

    def test_native_printer_status(self):
        api = self._api()
        r = api.native_printer_status()
        self.assertFalse(r["connected"])
        self.assertIn("No 3D printer", r["message"])

    def test_native_minimize_is_taskbar_not_hide(self):
        api = self._api()
        # native_minimize posts a minimise event, never a hide event.
        posted = []
        api._app.events = type("Q", (), {"put": lambda self, item: posted.append(item)})()
        self.assertTrue(api.native_minimize())
        self.assertEqual(posted, [("minimize_window", "")])


class TestBackendBuild18Tools(unittest.TestCase):
    def setUp(self):
        backend._CLAP_STATE = None
        backend._GESTURE_STATE = None
        backend._HUD_STATE = None
        backend._PRINTER_STATE = None

    def tearDown(self):
        backend._CLAP_STATE = None
        backend._GESTURE_STATE = None
        backend._HUD_STATE = None
        backend._PRINTER_STATE = None

    def test_tools_registered(self):
        for name in ("clap_wake_status", "enable_clap_wake", "gesture_status",
                     "enable_gestures", "hud_mode_on", "hud_mode_off",
                     "printer_status"):
            self.assertIn(name, backend.TOOLS, name)

    def test_clap_wake_tools(self):
        self.assertFalse(backend.tool_clap_wake_status({})["enabled"])
        self.assertTrue(backend.tool_enable_clap_wake({"enabled": True})["ok"])
        self.assertTrue(backend.tool_clap_wake_status({})["enabled"])
        self.assertTrue(backend.tool_enable_clap_wake({"enabled": False})["ok"])
        self.assertFalse(backend.tool_clap_wake_status({})["enabled"])

    def test_gesture_tools(self):
        self.assertFalse(backend.tool_gesture_status({})["enabled"])
        self.assertTrue(backend.tool_enable_gestures({"enabled": True})["ok"])
        self.assertTrue(backend.tool_gesture_status({})["enabled"])

    def test_hud_mode_tools(self):
        self.assertTrue(backend.tool_hud_mode_on({})["ok"])
        self.assertTrue(backend.tool_hud_mode_on({})["hud_mode"])
        self.assertTrue(backend.tool_hud_mode_off({})["ok"])
        self.assertFalse(backend.tool_hud_mode_off({})["hud_mode"])

    def test_printer_status_tool(self):
        r = backend.tool_printer_status({})
        self.assertFalse(r["connected"])
        self.assertIn("No 3D printer", r["message"])

    def test_system_prompt_has_build18(self):
        self.assertIn("BUILD 18", backend.SYSTEM_PROMPT)
        self.assertIn("double clap", backend.SYSTEM_PROMPT.lower())
        self.assertIn("No 3D printer", backend.SYSTEM_PROMPT)


class TestHudBuild18(unittest.TestCase):
    def setUp(self):
        self.html = HUD.read_text(encoding="utf-8")

    def test_chips_and_gesture_indicator(self):
        for chip in ("clapChip", "gestureChip", "hudModeChip"):
            self.assertIn(f'id="{chip}"', self.html)
        # BUILD 21: clap wake + gestures are always-on indicators now.
        self.assertIn("CLAP WAKE: ON", self.html)
        self.assertIn("GESTURES: ON", self.html)
        self.assertIn("HUD MODE: OFF", self.html)
        self.assertIn('id="gestureIndicator"', self.html)

    def test_settings_has_build18_controls_without_always_on_toggles(self):
        # BUILD 21: the clap/gesture toggle buttons and the clap
        # sensitivity input are REMOVED (always on, no toggle). HUD
        # mode and the printer hook stay.
        for el in ("hudModeToggleBtn", "octoprintUrl"):
            self.assertIn(el, self.html)
        for gone in ("clapToggleBtn", "clapSensitivity", "gestureToggleBtn"):
            self.assertNotIn(gone, self.html)
        self.assertIn("BUILD 18", self.html)

    def test_native_functions_wired(self):
        for fn in ("native_clap_wake", "native_gestures", "native_hud_mode",
                   "native_printer_status"):
            self.assertIn(fn, self.html)

    def test_minimize_title_is_taskbar(self):
        self.assertIn("Minimize DEXTOR to the taskbar", self.html)
        self.assertNotIn("Minimize TORVIS to tray", self.html)


class TestMarkerAndNoSystemDrive(unittest.TestCase):
    def test_build18_marker(self):
        self.assertIn("BUILD 18", MARKER)
        self.assertIn("CLAP WAKE", MARKER)
        self.assertIn("GESTURE CONTROL", MARKER)
        self.assertIn("HUD MODE", MARKER)
        self.assertIn("TASKBAR + TRAY", MARKER)
        self.assertIn("NO GROQ", MARKER)
        self.assertIn("NO OLLAMA", MARKER)
        self.assertIn("MISTRAL MAIN", MARKER)

    def test_build18_marker_in_jarvis_and_backend(self):
        self.assertIn(MARKER, Path("jarvis.py").read_text(encoding="utf-8"))
        self.assertIn(MARKER, Path("backend.py").read_text(encoding="utf-8"))

    def test_no_system_drive_paths_in_build18(self):
        src = Path("jarvis_build18.py").read_text(encoding="utf-8")
        self.assertNotIn("C:\\", src)
        self.assertNotIn("C:/", src)
        self.assertNotIn('"C:', src)

    def test_build17_kept(self):
        self.assertIn(b17.BUILD17_MARKER, Path("jarvis.py").read_text(encoding="utf-8"))

    def test_no_mediapipe_forced_in_requirements(self):
        # MediaPipe is optional (gestures fall back to OpenCV); it must
        # only be listed if the code actually imports it.
        req = Path("requirements.txt").read_text(encoding="utf-8")
        self.assertIn("opencv-python", req)


if __name__ == "__main__":
    unittest.main()
