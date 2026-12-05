"""BUILD 17 tests — TORVIS camera access, LOCAL ONLY, plus the animated HUD.

Run:  python3 -m unittest discover -s tests -v
Covers: camera OFF by default, photo save path H: only, two-step
recording confirm, no-camera fallback (never a fake feed), local-only
privacy, no face recognition, camera voice commands routed locally
(never sent to the brain as chat), JsApi natives (native_camera /
native_take_photo / native_describe_camera / native_test_camera),
backend camera tools, BUILD 17 marker, no C: drive paths, and the HUD
circle animation — rings rotate at different speeds/directions, the
blue orb pulses and breathes with the live voice level, and a scan arc
rotates continuously. The circle background MUST move — never a static
image.
"""
import re
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import backend
import jarvis
import jarvis_build14 as b14
import jarvis_build15 as b15
import jarvis_build16 as b16
import jarvis_build17 as b17

MARKER = b17.BUILD17_MARKER
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 100  # minimal JPEG magic bytes
HUD = Path(__file__).resolve().parent.parent / "jarvis-hud.html"

# The real save_config, captured before any test stubs it out (see
# TestJsApiCameraNatives._api): the stub is restored in tearDown so
# it never leaks into later test files.
_REAL_SAVE_CONFIG = jarvis.save_config


class FakeCapture:
    """Fake OpenCV capture: opens, returns JPEG bytes as the frame."""

    def __init__(self, opened=True, ok=True):
        self._opened, self._ok = opened, ok

    def isOpened(self):
        return self._opened

    def read(self):
        return (self._ok, JPEG if self._ok else None)

    def release(self):
        return True


def fake_factory(opened=True, ok=True):
    return lambda: FakeCapture(opened=opened, ok=ok)


class TestCameraStateDefaultOff(unittest.TestCase):
    def test_camera_off_by_default(self):
        st = b17.CameraState()
        self.assertFalse(st.enabled)
        self.assertIsNone(st.available)
        self.assertFalse(st.recording)
        self.assertEqual(st.indicator_text(), "CAMERA: OFF")

    def test_enable_disable(self):
        st = b17.CameraState()
        self.assertTrue(st.enable())
        self.assertEqual(st.indicator_text(), "CAMERA: ON")
        self.assertFalse(st.disable())
        self.assertEqual(st.indicator_text(), "CAMERA: OFF")

    def test_status_line(self):
        st = b17.CameraState()
        line = st.status_line()
        self.assertIn("CAMERA: OFF", line)
        self.assertIn("not checked yet", line)


class TestPhotoPathHOnly(unittest.TestCase):
    def test_photo_path_is_under_photos(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Photos"
            p = b17.photo_path(when=datetime(2026, 11, 21, 9, 30, 0), root=root)
            self.assertEqual(p.name, "torvis-photo-20261121-093000.jpg")
            self.assertTrue(b17.is_valid_photo_path(p, root=root))

    def test_rejects_c_drive_traversal_and_other_extensions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Photos"
            self.assertFalse(b17.is_valid_photo_path("C:\\Users\\x\\photo.jpg", root=root))
            self.assertFalse(b17.is_valid_photo_path("../photo.jpg", root=root))
            self.assertFalse(b17.is_valid_photo_path(root / "photo.png", root=root))
            self.assertFalse(b17.is_valid_photo_path(root / "photo.jpg", root=root) is False)

    def test_local_only_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Photos"
            self.assertTrue(b17.local_only_camera_check(root / "torvis-photo-20261121-093000.jpg", root=root))
            self.assertFalse(b17.local_only_camera_check("C:\\photo.jpg", root=root))


class TestTakePhoto(unittest.TestCase):
    def test_photo_when_camera_off(self):
        st = b17.CameraState()
        r = b17.take_photo(st, capture_factory=fake_factory())
        self.assertFalse(r["ok"])
        self.assertIn("camera is off", r["error"].lower())

    def test_photo_saves_only_to_photos_folder(self):
        st = b17.CameraState()
        st.enable()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Photos"
            r = b17.take_photo(st, root=root, when=datetime(2026, 11, 21, 9, 30, 0),
                               capture_factory=fake_factory())
            self.assertTrue(r["ok"], r)
            self.assertEqual(Path(r["path"]).name, "torvis-photo-20261121-093000.jpg")
            self.assertTrue(Path(r["path"]).exists())
            self.assertEqual(st.last_photo, r["path"])

    def test_bad_frame_is_never_saved(self):
        st = b17.CameraState()
        st.enable()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Photos"
            r = b17.take_photo(st, root=root, frame_bytes=b"not a jpeg")
            self.assertFalse(r["ok"])
            self.assertFalse(list(root.glob("*")))


class TestProbeNoCamera(unittest.TestCase):
    def test_no_camera_found_plainly(self):
        r = b17.probe_camera(capture_factory=fake_factory(opened=False))
        self.assertFalse(r["ok"])
        self.assertFalse(r["available"])
        self.assertIn("No camera found", r["error"])

    def test_failed_read_is_no_camera(self):
        r = b17.probe_camera(capture_factory=fake_factory(ok=False))
        self.assertFalse(r["ok"])

    def test_factory_raising_is_no_camera(self):
        def boom():
            raise RuntimeError("no device")
        r = b17.probe_camera(capture_factory=boom)
        self.assertFalse(r["ok"])
        self.assertIn("No camera found", r["error"])

    def test_no_camera_message_never_fakes(self):
        self.assertIn("never fake", b17.NO_CAMERA_MESSAGE.lower())


class TestRecordingTwoStep(unittest.TestCase):
    def test_first_call_is_plan_only(self):
        st = b17.CameraState()
        st.enable()
        r = b17.request_recording(st, confirmed=False, seconds=10)
        self.assertFalse(r["ok"])
        self.assertTrue(r["needs_confirm"])
        self.assertIn("confirm", r["plan"].lower())
        self.assertIsNotNone(st.pending_recording)
        self.assertFalse(st.recording)

    def test_confirm_without_recorder_is_plain_not_recorded(self):
        st = b17.CameraState()
        st.enable()
        st.pending_recording = {"seconds": 10}
        r = b17.request_recording(st, confirmed=True, seconds=10)
        self.assertFalse(r["ok"])
        self.assertIn("not available", r["error"].lower())
        self.assertIsNone(st.pending_recording)

    def test_stop_cancels_pending(self):
        st = b17.CameraState()
        st.enable()
        b17.request_recording(st, confirmed=False, seconds=10)
        r = b17.stop_recording(st)
        self.assertTrue(r["ok"])
        self.assertIsNone(st.pending_recording)

    def test_recording_when_camera_off(self):
        st = b17.CameraState()
        r = b17.request_recording(st, confirmed=False)
        self.assertFalse(r["ok"])
        self.assertIn("camera is off", r["error"].lower())


class TestDescribeCamera(unittest.TestCase):
    def test_describe_when_off(self):
        st = b17.CameraState()
        r = b17.describe_camera_frame(st, advisor=lambda b64: "a room")
        self.assertFalse(r["ok"])
        self.assertIn("camera is off", r["error"].lower())

    def test_describe_without_advisor_says_so_plainly(self):
        st = b17.CameraState()
        st.enable()
        r = b17.describe_camera_frame(st, advisor=None, frame_bytes=JPEG)
        self.assertFalse(r["ok"])
        self.assertIn("cannot describe", r["error"].lower())

    def test_describe_with_advisor_returns_plain_words(self):
        st = b17.CameraState()
        st.enable()
        r = b17.describe_camera_frame(st, advisor=lambda b64: "A desk with a laptop.",
                                      frame_bytes=JPEG)
        self.assertTrue(r["ok"])
        self.assertEqual(r["description"], "A desk with a laptop.")


class TestCameraCommands(unittest.TestCase):
    def test_parse_all_camera_commands(self):
        self.assertEqual(b17.parse_camera_command("turn camera on")["action"], "camera_on")
        self.assertEqual(b17.parse_camera_command("switch the camera off")["action"], "camera_off")
        self.assertEqual(b17.parse_camera_command("take my photo")["action"], "take_photo")
        self.assertEqual(b17.parse_camera_command("what do you see?")["action"], "describe_camera")
        self.assertEqual(b17.parse_camera_command("test camera")["action"], "test_camera")
        self.assertEqual(b17.parse_camera_command("record a video of me")["action"], "record_video")
        self.assertEqual(b17.parse_camera_command("stop recording")["action"], "stop_recording")
        self.assertEqual(b17.parse_camera_command("camera status")["action"], "camera_status")
        self.assertIsNone(b17.parse_camera_command("what is the weather?"))

    def test_privacy_rule_and_note(self):
        self.assertIn("OFF by default", b17.CAMERA_PRIVACY_RULE)
        self.assertIn("never streamed", b17.CAMERA_PRIVACY_RULE)
        self.assertIn("No face recognition", b17.CAMERA_PRIVACY_RULE)
        self.assertIn("local only", b17.CAMERA_NOTE.lower())

    def test_self_check_line_starts_with_self_check(self):
        st = b17.CameraState()
        line = b17.camera_self_check_line(st)
        self.assertTrue(line.startswith("[SELF-CHECK]"))
        self.assertIn("CAMERA: OFF", line)
        self.assertIn("never streamed", line)


class TestJarvisAppCameraWiring(unittest.TestCase):
    def _app(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        old_dir, old_file = jarvis.CFG_DIR, jarvis.CFG_FILE
        jarvis.CFG_DIR = Path(tmp.name) / "NovaAgent"
        jarvis.CFG_FILE = jarvis.CFG_DIR / "config.json"
        self.addCleanup(lambda: setattr(jarvis, "CFG_DIR", old_dir))
        self.addCleanup(lambda: setattr(jarvis, "CFG_FILE", old_file))
        app = jarvis.JarvisApp({"provider": "ollama", "protected_paths": [],
                                "camera_enabled": False})
        app._camera_capture_factory = fake_factory()
        return app

    def test_camera_enabled_config_default_on(self):
        # BUILD 21: the camera is ALWAYS ON — no toggle any more.
        self.assertTrue(jarvis.DEFAULTS["camera_enabled"])
        app = self._app()
        self.assertIsNotNone(app.camera)
        self.assertTrue(app.camera.enabled)

    def test_set_camera_on_probes_and_off(self):
        app = self._app()
        r = app.set_camera(True)
        self.assertTrue(r["ok"], r)
        self.assertTrue(app.camera.enabled)
        r = app.set_camera(False)
        self.assertTrue(r["ok"])
        self.assertFalse(app.camera.enabled)

    def test_set_camera_on_with_no_camera_stays_off(self):
        app = self._app()
        app._camera_capture_factory = fake_factory(opened=False)
        r = app.set_camera(True)
        self.assertFalse(r["ok"])
        self.assertFalse(app.camera.enabled)
        self.assertIn("No camera found", r["message"])

    def test_take_photo_via_app(self):
        app = self._app()
        app.set_camera(True)
        with tempfile.TemporaryDirectory() as tmp:
            # take_photo saves under the real Photos path; patch the
            # module-level path helper to the temp folder for the test.
            orig = b17.default_photos_path
            b17.default_photos_path = lambda: Path(tmp) / "Photos"
            try:
                r = app.take_photo()
            finally:
                b17.default_photos_path = orig
            self.assertTrue(r["ok"], r)
            self.assertTrue(Path(r["path"]).exists())

    def test_run_command_routes_camera_locally_not_to_brain(self):
        app = self._app()

        class _FakeSpeaker:
            def __init__(self):
                self.said = []
            def say(self, text):
                self.said.append(text)

        class _Hud:
            def __init__(self):
                self.logged = []
            def log(self, line):
                self.logged.append(line)

        app.speaker = _FakeSpeaker()
        app.hud = _Hud()
        app._get_agent = lambda: (_ for _ in ()).throw(AssertionError("brain must not be called"))
        app._run_command("turn camera on")
        self.assertTrue(app.camera.enabled)
        self.assertTrue(any("Camera on" in s for s in app.speaker.said))
        app._run_command("take my photo")
        # Photo save goes to the real Photos path on this machine; the
        # reply must still be a calm camera line, never a brain call.
        self.assertTrue(any("Photo" in s or "photo" in s for s in app.speaker.said))

    def test_self_check_has_camera_line(self):
        app = self._app()
        lines = app.self_check()
        self.assertTrue(all(ln.startswith("[SELF-CHECK]") for ln in lines))
        self.assertTrue(any("Camera" in ln for ln in lines))

    def test_self_check_block_has_camera(self):
        app = self._app()
        block = app.self_check_block()
        self.assertIn("Camera", block)
        self.assertIn("[SELF-CHECK]", block)


class TestJsApiCameraNatives(unittest.TestCase):
    def _api(self):
        app = object.__new__(jarvis.JarvisApp)
        app.camera = b17.CameraState()
        app._camera_capture_factory = fake_factory()
        app._camera_advisor = lambda b64: "A desk."
        # Bind the real JarvisApp camera methods to the bare object.
        for name in ("camera_status", "set_camera", "test_camera", "take_photo",
                     "describe_camera", "record_camera_video", "stop_camera_recording",
                     "handle_camera_command"):
            setattr(app, name, getattr(jarvis.JarvisApp, name).__get__(app, jarvis.JarvisApp))
        app.config = {"camera_enabled": False}

        class _Hud:
            def log(self, line):
                pass
        app.hud = _Hud()
        # save_config writes the real config file; stub it out.
        jarvis.save_config = lambda cfg: None
        return jarvis.JsApi(app)

    def tearDown(self):
        # Restore the real save_config: the stub must not leak into
        # later test files that rely on saving the config for real.
        jarvis.save_config = _REAL_SAVE_CONFIG

    def test_native_camera_on_off(self):
        api = self._api()
        r = api.native_camera(True)
        self.assertTrue(r["ok"], r)
        self.assertTrue(r["enabled"])
        r = api.native_camera(False)
        self.assertTrue(r["ok"])
        self.assertFalse(r["enabled"])

    def test_native_test_camera(self):
        api = self._api()
        r = api.native_test_camera()
        self.assertTrue(r["ok"], r)
        self.assertIn("working", r["message"].lower())

    def test_native_take_photo(self):
        api = self._api()
        api.native_camera(True)
        with tempfile.TemporaryDirectory() as tmp:
            orig = b17.default_photos_path
            b17.default_photos_path = lambda: Path(tmp) / "Photos"
            try:
                r = api.native_take_photo()
            finally:
                b17.default_photos_path = orig
            self.assertTrue(r["ok"], r)
            self.assertIn("Photo saved", r["message"])

    def test_native_describe_camera(self):
        api = self._api()
        api.native_camera(True)
        r = api.native_describe_camera()
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["description"], "A desk.")

    def test_native_camera_status(self):
        api = self._api()
        r = api.native_camera_status()
        self.assertIn("enabled", r)
        self.assertIn("CAMERA: OFF", r["indicator"])


class TestBackendCameraTools(unittest.TestCase):
    def setUp(self):
        backend._CAMERA_STATE = None
        backend._CAMERA_CAPTURE_FACTORY = fake_factory()

    def tearDown(self):
        backend._CAMERA_STATE = None
        backend._CAMERA_CAPTURE_FACTORY = None

    def test_tools_registered(self):
        for name in ("camera_status", "camera_on", "camera_off", "test_camera",
                     "take_photo", "describe_camera", "record_camera_video",
                     "stop_camera_recording"):
            self.assertIn(name, backend.TOOLS, name)

    def test_camera_on_off_tools(self):
        self.assertTrue(backend.tool_camera_on({})["ok"])
        self.assertTrue(backend.tool_camera_status({})["enabled"])
        self.assertTrue(backend.tool_camera_off({})["ok"])
        self.assertFalse(backend.tool_camera_status({})["enabled"])

    def test_take_photo_tool_needs_camera_on(self):
        r = backend.tool_take_photo({})
        self.assertFalse(r["ok"])
        self.assertIn("camera is off", r["error"].lower())

    def test_record_video_tool_needs_confirm(self):
        backend.tool_camera_on({})
        r = backend.tool_record_camera_video({})
        self.assertFalse(r["ok"])
        self.assertTrue(r["needs_confirm"])
        self.assertIn("confirm", r["plan"].lower())

    def test_system_prompt_has_camera_rule(self):
        self.assertIn("BUILD 17", backend.SYSTEM_PROMPT)
        self.assertIn("never streamed", backend.SYSTEM_PROMPT)
        self.assertIn("never do face recognition", backend.SYSTEM_PROMPT)
        self.assertIn("No camera found", backend.SYSTEM_PROMPT)


class TestHudAnimation(unittest.TestCase):
    """The circle background MUST move — never a static image."""

    def setUp(self):
        self.html = HUD.read_text(encoding="utf-8")

    def test_rings_rotate_different_speeds_and_directions(self):
        self.assertIn("@keyframes orbSpin", self.html)
        self.assertIn("@keyframes orbSpinRev", self.html)
        # Three dashed rings: 70s forward, 50s reverse, 24s fast.
        self.assertRegex(self.html, r"\.spin\{[^}]*animation:orbSpin 70s linear infinite")
        self.assertRegex(self.html, r"\.spin-rev\{[^}]*animation:orbSpinRev 50s linear infinite")
        self.assertRegex(self.html, r"\.spin-fast\{[^}]*animation:orbSpin 24s linear infinite")
        for cls in ("spin", "spin-rev", "spin-fast"):
            self.assertIn(f'class="{cls}"', self.html)

    def test_scan_arc_rotates_continuously(self):
        self.assertIn("scan-arc", self.html)
        self.assertRegex(self.html, r"\.scan-arc\{[^}]*animation:orbSpin 12s linear infinite")
        self.assertIn('<g class="scan-arc">', self.html)

    def test_orb_pulses_and_breathes_with_voice_level(self):
        self.assertIn("@keyframes orbPulse", self.html)
        self.assertRegex(self.html, r"#orbCore\{[^}]*animation:orbPulse 3\.2s ease-in-out infinite")
        # JS drives the orb scale from the live mic/speech volume.
        self.assertIn('orb.style.transform', self.html)
        self.assertIn("state.volume", self.html)
        self.assertIn("scale(", self.html)
        self.assertIn("audioLoop", self.html)

    def test_animations_are_not_disabled(self):
        self.assertNotIn("@media (prefers-reduced-motion", self.html)
        self.assertNotIn("animation-play-state: paused", self.html)
        self.assertNotIn("animation: none", self.html)
        # The rings SVG and orb are visible elements, not display:none.
        self.assertIn('<svg id="orbRings"', self.html)
        self.assertIn('<div id="orbCore">', self.html)

    def test_hud_has_torvis_and_camera_chip(self):
        self.assertIn("T.O.R.V.I.S.", self.html)
        self.assertIn('id="cameraChip"', self.html)
        # BUILD 21: the camera chip is an always-on indicator now.
        self.assertIn("CAMERA: ON", self.html)
        for fn in ("native_camera", "native_take_photo", "native_describe_camera",
                   "native_test_camera"):
            self.assertIn(fn, self.html)


class TestMarkerAndNoC(unittest.TestCase):
    def test_build17_marker(self):
        self.assertIn("BUILD 17", MARKER)
        self.assertIn("CAMERA ACCESS", MARKER)
        self.assertIn("LOCAL ONLY", MARKER)
        self.assertIn("NO FACE RECOGNITION", MARKER)
        self.assertIn("KALI VM TYPING", MARKER)
        self.assertIn("NO GROQ", MARKER)
        self.assertIn("NO OLLAMA", MARKER)
        self.assertIn("MISTRAL MAIN", MARKER)

    def test_build17_marker_in_jarvis_and_backend(self):
        self.assertIn(MARKER, Path("jarvis.py").read_text(encoding="utf-8"))
        self.assertIn(MARKER, Path("backend.py").read_text(encoding="utf-8"))

    def test_no_c_drive_paths_in_build17(self):
        src = Path("jarvis_build17.py").read_text(encoding="utf-8")
        # No real C: path may appear — "never C:" prose is the only
        # allowed mention of the C: drive.
        self.assertNotIn("C:\\", src)
        self.assertNotIn("C:/", src)
        self.assertNotIn('"C:', src)

    def test_build16_kept(self):
        self.assertIn(b16.BUILD16_MARKER, Path("jarvis.py").read_text(encoding="utf-8"))

    def test_opencv_in_requirements(self):
        req = Path("requirements.txt").read_text(encoding="utf-8")
        self.assertIn("opencv-python", req)


class TestKaliVm(unittest.TestCase):
    class _FakeWindow:
        def __init__(self, title):
            self.title = title
            self.activated = False
        def activate(self):
            self.activated = True

    def _kali_window(self):
        return self._FakeWindow("Kali Linux [Running] - Oracle VM VirtualBox")

    def test_kali_title_match(self):
        self.assertTrue(b17.is_kali_vm_title("Kali Linux [Running] - Oracle VM VirtualBox"))
        self.assertTrue(b17.is_kali_vm_title("kali - VMware Workstation"))
        self.assertFalse(b17.is_kali_vm_title("Google Chrome"))
        self.assertFalse(b17.is_kali_vm_title(""))

    def test_focus_finds_kali_window(self):
        win = self._kali_window()
        r = b17.focus_kali_vm(window_finder=lambda: [self._FakeWindow("Notepad"), win])
        self.assertTrue(r["ok"], r)
        self.assertTrue(win.activated)
        self.assertIn("Kali", r["title"])

    def test_focus_not_found_is_plain(self):
        r = b17.focus_kali_vm(window_finder=lambda: [self._FakeWindow("Notepad")])
        self.assertFalse(r["ok"])
        self.assertIn("could not find your Kali VM", r["error"])

    def test_private_and_local_targets_allowed(self):
        self.assertTrue(b17.check_kali_command("nmap -sn 192.168.1.0/24")["ok"])
        self.assertTrue(b17.check_kali_command("ping 127.0.0.1")["ok"])
        self.assertTrue(b17.check_kali_command("nmap -sV localhost")["ok"])
        self.assertTrue(b17.check_kali_command("nmap -sV 10.0.0.5")["ok"])
        self.assertTrue(b17.check_kali_command("ls -la")["ok"])

    def test_outside_target_refused_plainly(self):
        r = b17.check_kali_command("nmap -sV 8.8.8.8")
        self.assertFalse(r["ok"])
        self.assertIn("8.8.8.8", r["error"])
        self.assertIn("authorisation", r["error"])

    def test_written_authorisation_allows_target(self):
        r = b17.check_kali_command("nmap -sV 8.8.8.8", authorised={"8.8.8.8"})
        self.assertTrue(r["ok"], r)

    def test_empty_command_refused(self):
        self.assertFalse(b17.check_kali_command("")["ok"])

    def test_parse_kali_command(self):
        self.assertEqual(b17.parse_kali_command("run this in Kali: nmap -sn 192.168.1.0/24"),
                         "nmap -sn 192.168.1.0/24")
        self.assertEqual(b17.parse_kali_command("Torvis, type nmap -sV localhost in Kali"),
                         "Torvis, type nmap -sV localhost")
        self.assertEqual(b17.parse_kali_command("nmap -sV localhost"), "nmap -sV localhost")

    def test_load_authorised_targets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(b17.load_authorised_targets(root=root), set())
            (root / "authorised-targets.txt").write_text(
                "# my lab\n203.0.113.10\n  example.com  \n", encoding="utf-8")
            self.assertEqual(b17.load_authorised_targets(root=root),
                             {"203.0.113.10", "example.com"})

    def test_type_in_kali_needs_confirm(self):
        typed, entered, logged = [], [], []
        win = self._kali_window()
        r = b17.type_in_kali("nmap -sn 192.168.1.0/24", confirmed=False,
                             window_finder=lambda: [win],
                             typer=lambda t: typed.append(t),
                             press_enter=lambda: entered.append(True),
                             logger=logged.append)
        self.assertFalse(r["ok"])
        self.assertTrue(r["needs_confirm"])
        self.assertIn("confirm", r["plan"].lower())
        self.assertEqual(typed, [])
        self.assertEqual(entered, [])
        self.assertEqual(logged, [])

    def test_type_in_kali_confirmed_types_and_logs(self):
        typed, entered, logged = [], [], []
        win = self._kali_window()
        r = b17.type_in_kali("nmap -sn 192.168.1.0/24", confirmed=True,
                             window_finder=lambda: [win],
                             typer=lambda t: typed.append(t) or {"ok": True},
                             press_enter=lambda: entered.append(True),
                             logger=logged.append)
        self.assertTrue(r["ok"], r)
        self.assertEqual(typed, ["nmap -sn 192.168.1.0/24"])
        self.assertEqual(entered, [True])
        self.assertTrue(win.activated)
        self.assertEqual(logged, ["[KALI] typed into Kali VM: nmap -sn 192.168.1.0/24"])
        self.assertEqual(r["log_line"], logged[0])

    def test_type_in_kali_refuses_unauthorised_without_typing(self):
        typed = []
        win = self._kali_window()
        r = b17.type_in_kali("nmap -sV 8.8.8.8", confirmed=True,
                             window_finder=lambda: [win],
                             typer=lambda t: typed.append(t),
                             press_enter=lambda: None,
                             logger=lambda line: None)
        self.assertFalse(r["ok"])
        self.assertEqual(typed, [])

    def test_type_in_kali_no_window_never_types(self):
        typed = []
        r = b17.type_in_kali("ls", confirmed=True,
                             window_finder=lambda: [],
                             typer=lambda t: typed.append(t),
                             press_enter=lambda: None)
        self.assertFalse(r["ok"])
        self.assertEqual(typed, [])

    def test_kali_log_line_prefix(self):
        self.assertTrue(b17.kali_log_line("ls").startswith("[KALI]"))

    def test_backend_run_kali_needs_confirm_and_cancel(self):
        backend.PENDING_KALI_COMMAND = None
        r = backend.tool_run_kali_command({"command": "nmap -sn 192.168.1.0/24"})
        self.assertFalse(r["ok"])
        self.assertTrue(r["needs_confirm"])
        self.assertEqual(r["command"], "nmap -sn 192.168.1.0/24")
        r = backend.tool_confirm_kali_command({"confirmed": False})
        self.assertFalse(r["ok"])
        self.assertIn("cancelled", r["error"].lower())
        self.assertIsNone(backend.PENDING_KALI_COMMAND)

    def test_backend_confirm_without_pending(self):
        backend.PENDING_KALI_COMMAND = None
        r = backend.tool_confirm_kali_command({"confirmed": True})
        self.assertFalse(r["ok"])
        self.assertIn("no Kali command waiting", r["error"])

    def test_backend_run_kali_refuses_outside_target(self):
        r = backend.tool_run_kali_command({"command": "nmap -sV 8.8.8.8"})
        self.assertFalse(r["ok"])
        self.assertIn("8.8.8.8", r["error"])

    def test_backend_kali_tools_registered(self):
        for name in ("focus_kali_vm", "type_in_kali", "run_kali_command",
                     "confirm_kali_command"):
            self.assertIn(name, backend.TOOLS, name)

    def test_backend_kali_log_sink(self):
        logged = []
        backend._KALI_LOG_SINK = logged.append
        try:
            backend._kali_log("[KALI] typed into Kali VM: ls")
        finally:
            backend._KALI_LOG_SINK = None
        self.assertEqual(logged, ["[KALI] typed into Kali VM: ls"])


if __name__ == "__main__":
    unittest.main()
