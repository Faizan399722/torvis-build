"""BUILD 49 tests — Dextor does it + hands blend + tail border
trail root cause + black silhouette outline, size unchanged.

Faizan's BUILD 48 PC test (2026-12-15): settings/corner
commands refused ("stuck in this chat box"), hands broken/
detached, tail border line stays behind, black outline around
the body (not a box), size must not change.
"""
import sys
import unittest
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jarvis  # noqa: F401
import jarvis_build49 as b49
import backend

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures"
JARVIS_SRC = (ROOT / "jarvis.py").read_text(encoding="utf-8")
BACKEND_SRC = (ROOT / "backend.py").read_text(encoding="utf-8")
CAT_SRC = (ROOT / "dextor-cat.src.html").read_text(encoding="utf-8")
CAT_HTML = (ROOT / "dextor-cat.html").read_text(encoding="utf-8")


def _load(name):
    return np.array(Image.open(ROOT / name).convert("RGBA")).astype(int)


class TestCommandParsing(unittest.TestCase):
    def test_settings_english_and_roman_urdu(self):
        for t in ("open settings", "settings kholo",
                  "apni settings kholo", "open your settings page",
                  "settings", "dextor settings kholo",
                  "show settings", "settings open karo"):
            self.assertEqual(b49.parse_command(t),
                             {"action": "open_settings"}, t)

    def test_settings_not_hijacked(self):
        for t in ("windows settings kholo",
                  "settings mein api key kahan hai",
                  "what is in settings", "hello dextor",
                  "open downloads", ""):
            self.assertIsNone(b49.parse_command(t), t)

    def test_move_all_spots(self):
        cases = {
            "go to the top right corner": "top_right",
            "top right corner mein jao": "top_right",
            "upar right corner mein jao": "top_right",
            "go to top left": "top_left",
            "upar left mein jao": "top_left",
            "bottom left": "bottom_left",
            "neeche left mein betho": "bottom_left",
            "go to the bottom right corner": "bottom_right",
            "neeche right mein jao": "bottom_right",
            "center mein ao": "center",
            "go to center": "center",
            "beech mein ao": "center",
            "move to the bottom center": "bottom_center",
            "upar beech mein jao": "top_center",
            "right side par jao": "center_right",
            "left side mein ao": "center_left",
        }
        for t, target in cases.items():
            self.assertEqual(b49.parse_command(t),
                             {"action": "move", "target": target}, t)

    def test_move_not_hijacked(self):
        for t in ("you are right", "what is in the top right corner",
                  "right", "top", "that is correct, right?"):
            self.assertIsNone(b49.parse_command(t), t)

    def test_positions_clamped(self):
        self.assertEqual(b49.position_for("top_right", 1920, 1080),
                         (1724, 16))
        self.assertEqual(b49.position_for("top_left", 1920, 1080),
                         (16, 16))
        self.assertEqual(b49.position_for("center", 1920, 1080),
                         (870, 450))
        self.assertEqual(b49.position_for("bottom_left", 800, 600),
                         (16, 404))
        x, y = b49.position_for("bottom_right", 300, 200)
        self.assertTrue(0 <= x <= 120 and 0 <= y <= 20)

    def test_replies_in_character_and_language(self):
        self.assertIn("Sir", b49.settings_reply("settings kholo"))
        self.assertIn("Settings khol di",
                      b49.settings_reply("settings kholo"))
        self.assertIn("Sir", b49.move_reply("top right mein jao",
                                            "top_right"))
        self.assertIn("upar right",
                      b49.move_reply("upar right mein jao", "top_right"))
        self.assertNotIn("stuck", b49.move_reply("go center", "center"))


class TestBrainPromptAndWiring(unittest.TestCase):
    def test_body_prompt_never_stuck(self):
        self.assertIn("stuck in a chat box", b49.BODY_PROMPT)
        self.assertIn("NEVER say", b49.BODY_PROMPT)
        self.assertIn("Settings", b49.BODY_PROMPT)
        self.assertIn("stuck in a chat box", b49.FAST_BODY_PROMPT)

    def test_backend_prompts_carry_body(self):
        self.assertIn("import jarvis_build49 as b49", BACKEND_SRC)
        self.assertIn("b49.BODY_PROMPT", BACKEND_SRC)
        self.assertIn("b49.FAST_BODY_PROMPT", BACKEND_SRC)
        agent = backend.Agent({"provider": "openai", "api_key": "k",
                               "model": "m",
                               "base_url": "https://example.test/v1"})
        self.assertIn("BUILD 49: you have a BODY",
                      agent._system_prompt())

    def test_native_chat_dispatches_before_brain(self):
        src = JARVIS_SRC[JARVIS_SRC.index("def native_chat"):]
        self.assertIn("b49.parse_command", src)
        self.assertLess(src.index("b49.parse_command"),
                        src.index("_get_agent().chat"))
        self.assertIn("def _do_build49_command", JARVIS_SRC)
        self.assertIn("self.native_open_settings()", JARVIS_SRC)
        self.assertIn("b49.position_for", JARVIS_SRC)
        self.assertIn("_hold_until", JARVIS_SRC)
        self.assertIn('log_error("BUILD49"', JARVIS_SRC)

    def test_native_chat_actually_does_it(self):
        # Fake app/windows: settings opens, cat moves, brain
        # is never asked.
        class FakeWin:
            width = height = 180

            def __init__(self):
                self.shown = False
                self.moved = None

            def show(self):
                self.shown = True

            def restore(self):
                pass

            def move(self, x, y):
                self.moved = (x, y)

        class FakeSpeaker:
            def stop_speaking(self):
                pass

        class FakeApp:
            speaker = FakeSpeaker()

            def _get_agent(self):
                raise AssertionError("brain must not be asked")

        api = jarvis.JsApi(FakeApp())
        api._settings_window = FakeWin()
        api._cat_window = FakeWin()
        if hasattr(api, "_sleep"):
            del api._sleep
        # Wake first (he opens asleep by design).
        api.native_chat("wake up")
        reply = api.native_chat("settings kholo")
        self.assertTrue(api._settings_window.shown)
        self.assertIn("Sir", reply)
        reply = api.native_chat("top right corner mein jao")
        self.assertIsNotNone(api._cat_window.moved)
        self.assertGreater(api._cat_window.moved[0], 1000)
        self.assertLess(api._cat_window.moved[1], 100)
        self.assertIn("Sir", reply)

    def test_voice_command_actually_does_it(self):
        # Full-HUD/voice path (_run_command) must not bypass the
        # deterministic handler and ask the brain to refuse.
        app = jarvis.JarvisApp({"provider": "ollama",
                                "protected_paths": [],
                                "voice_enabled": False})
        spoken = []
        app.speaker.stop_speaking = lambda: None
        app.speaker.say = lambda text: spoken.append(text)
        app.hud.log = lambda text: None
        app._get_agent = lambda: (_ for _ in ()).throw(
            AssertionError("brain must not be asked"))
        class FakeWin:
            width = height = 180
            def __init__(self):
                self.shown = False
                self.moved = None
            def show(self):
                self.shown = True
            def restore(self):
                pass
            def move(self, x, y):
                self.moved = (x, y)
        api = jarvis.JsApi(app)
        api._settings_window = FakeWin()
        api._cat_window = FakeWin()
        app._js_api = api
        app._run_command("settings kholo")
        self.assertTrue(api._settings_window.shown)
        app._run_command("top right corner mein jao")
        self.assertIsNotNone(api._cat_window.moved)
        self.assertGreater(api._cat_window.moved[0], 1000)
        self.assertLess(api._cat_window.moved[1], 100)
        self.assertEqual(len(spoken), 2)
        self.assertIn("app._js_api = _hud_api", JARVIS_SRC)
        self.assertIn("app._js_api = api", JARVIS_SRC)


class TestHandsBlend(unittest.TestCase):
    PIV = {"armL": (134.4, 483.2), "armR": (435.2, 483.2)}

    def _disc(self, name):
        yy, xx = np.mgrid[0:736, 0:576]
        piv = self.PIV[name]
        return (xx - piv[0]) ** 2 + (yy - piv[1]) ** 2 <= 30 ** 2

    def test_black_sleeve_disc_white_forearm(self):
        for name in ("armL", "armR"):
            arm = _load("dextor-part-%s.png" % name)
            vis = arm[:, :, 3] >= 128
            mean = arm[:, :, :3].mean(axis=2)
            disc = self._disc(name)
            # Disc fully opaque black (the sleeve).
            self.assertTrue(vis[disc].all(), name)
            self.assertTrue((mean[disc] < 80).all(), name)
            # Outside disc: no black, forearm/hand white.
            self.assertEqual((vis & (mean < 80))[~disc].sum(), 0, name)
            self.assertGreater((vis & (mean > 180))[~disc].sum(), 2000,
                               name)

    def test_forearm_pixels_unchanged_outside_disc(self):
        for name in ("armL", "armR"):
            new = _load("dextor-part-%s.png" % name)
            old = np.array(Image.open(FIX / ("build49-old-%s.png" % name))
                           .convert("RGBA")).astype(int)
            disc = self._disc(name)
            sel = (old[:, :, 3] >= 128) & ~disc
            self.assertTrue((new[sel] == old[sel]).all(), name)


class TestTailTrailRootCause(unittest.TestCase):
    def test_body_is_one_component_no_stray_border(self):
        body = _load("dextor-part-body.png")
        mask = body[:, :, 3] >= 128
        self.assertEqual(int(mask.sum()), 62532)
        # No body pixels in the old tail-border loop region or
        # arm-loop / cheek stray regions.
        self.assertEqual(mask[:, 464:].sum(), 0)
        self.assertEqual(mask[:370].sum(), 0)
        self.assertEqual(mask[:, :112].sum(), 0)
        # Exactly one connected component.
        seen = np.zeros(mask.shape, dtype=bool)
        comps = 0
        for y, x in zip(*np.where(mask)):
            if seen[y, x]:
                continue
            comps += 1
            q = deque([(y, x)])
            seen[y, x] = True
            while q:
                cy, cx = q.popleft()
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = cy + dy, cx + dx
                    if (0 <= ny < 736 and 0 <= nx < 576
                            and mask[ny, nx] and not seen[ny, nx]):
                        seen[ny, nx] = True
                        q.append((ny, nx))
        self.assertEqual(comps, 1)

    def test_body_main_pixels_unchanged(self):
        new = _load("dextor-part-body.png")
        old = np.array(Image.open(FIX / "build49-old-body.png")
                       .convert("RGBA")).astype(int)
        kept = new[:, :, 3] >= 128
        self.assertTrue((new[kept] == old[kept]).all())
        removed = (old[:, :, 3] >= 128) & ~kept
        self.assertEqual(int(removed.sum()), 2956)

    def test_opaque_magenta_key_clear_reverted_build50(self):
        # BUILD 50 regression guard: the opaque magenta clear
        # above caused a solid magenta box on Faizan's PC
        # (screenshot 2026-12-15) and was reverted. It must
        # never come back.
        for src in (CAT_SRC, CAT_HTML):
            self.assertNotIn("KEY_MODE", src)
            self.assertNotIn("alpha: !KEY_MODE", src)
            self.assertNotIn("0xff00ff", src)
            self.assertIn("alpha: true", src)
            self.assertIn("renderer.setClearColor(0x000000, 0);",
                          src)
        # Exhausted approaches not retried.
        self.assertNotIn("WS_EX_COMPOSITED", CAT_SRC)


class TestOutlineAndSize(unittest.TestCase):
    def test_outline_shader_silhouette_not_box(self):
        for src in (CAT_SRC, CAT_HTML):
            self.assertIn("outlineMaterial", src)
            # Faizan picked the thinner #2 outline (6 texels,
            # half the first 12) on 2026-12-15.
            self.assertIn("OUTLINE_TEXELS = 6.0", src)
            self.assertIn("gl_FragColor = vec4(0.0, 0.0, 0.0, 1.0)",
                          src)
            self.assertIn("outline.renderOrder = -1", src)
            self.assertIn("-px, CHAR_H / 2 - py, -0.05", src)
            # No glow/aura returns.
            self.assertNotIn("filter: drop-shadow", src)

    def test_size_camera_pivots_unchanged(self):
        self.assertIn("var CHAR_H = 2.3;", CAT_SRC)
        self.assertIn("var CHAR_W = CHAR_H * (576 / 736);", CAT_SRC)
        self.assertIn("new THREE.PerspectiveCamera(35,", CAT_SRC)
        self.assertIn("camera.position.set(Math.sin(_rad) * 6.4, 1.5,",
                      CAT_SRC)
        self.assertIn("camera.lookAt(0, 1.15, 0)", CAT_SRC)
        for piv in ("armL: [-0.48, 0.79, 0.02]",
                    "armR: [0.46, 0.79, 0.02]",
                    "tail: [0.41, 0.43, -0.04]"):
            self.assertIn(piv, CAT_SRC)


class TestMarkerListsReadme(unittest.TestCase):
    def test_marker(self):
        mini = (ROOT / "dextor-mini.html").read_text(encoding="utf-8")
        self.assertIn('<span class="build-tag">BUILD 50</span>', mini)
        hud = (ROOT / "jarvis-hud.html").read_text(encoding="utf-8")
        self.assertLess(hud.index("BUILD 50"), hud.index("BUILD 49"))
        self.assertLess(hud.index("BUILD 49"), hud.index("BUILD 48"))
        self.assertLess(hud.index("BUILD 48"), hud.index("BUILD 47"))
        self.assertIn("BUILD 49", b49.BUILD49_MARKER)
        self.assertIn("NOT claimed", b49.BUILD49_MARKER)

    def test_build_lists_include_b49(self):
        for fname in ("appveyor.yml", "build.bat",
                      ".github/workflows/build-exe.yml"):
            text = (ROOT / fname).read_text(encoding="utf-8")
            self.assertIn('--add-data "jarvis_build48.py;." '
                          '--add-data "jarvis_build49.py;."', text, fname)
            self.assertIn("--hidden-import jarvis_build49", text, fname)
            self.assertEqual(text.count('"') % 2, 0, fname)
            self.assertNotIn("spike_composition", text, fname)

    def test_readme_build49_honest(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("## BUILD 49", text)
        self.assertIn("stuck in this chat box", text)
        self.assertIn("NOT claimed", text)
        self.assertIn("NOT pushed/uploaded", text)


if __name__ == "__main__":
    unittest.main()
