"""BUILD 50 tests — magenta box revert (transparent clear).

Faizan's BUILD 49 PC test (2026-12-15): screenshot showed a
solid magenta rectangle around the character. BUILD 49's
opaque magenta canvas clear is NOT TransparencyKey-keyed in
WebView2; transparency needs canvas alpha 0 letting the
form's magenta show through (BUILD 46-48 way). BUILD 50
reverts to the BUILD 48 clear exactly and keeps every other
BUILD 49 fix. These tests are the regression guard: the
opaque key-colour clear must never come back.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jarvis_build50 as b50

ROOT = Path(__file__).resolve().parent.parent
CAT_SRC = (ROOT / "dextor-cat.src.html").read_text(encoding="utf-8")
CAT_HTML = (ROOT / "dextor-cat.html").read_text(encoding="utf-8")
JARVIS_SRC = (ROOT / "jarvis.py").read_text(encoding="utf-8")


class TestTransparentClearRevert(unittest.TestCase):
    def test_no_key_mode_no_opaque_magenta_clear(self):
        for src in (CAT_SRC, CAT_HTML):
            self.assertNotIn("KEY_MODE", src)
            self.assertNotIn("0xff00ff", src)
            self.assertNotIn("#FF00FF", src)
            self.assertNotIn("alpha: false", src)
            self.assertNotIn("alpha: !KEY_MODE", src)

    def test_build48_transparent_clear_exactly(self):
        for src in (CAT_SRC, CAT_HTML):
            self.assertIn("alpha: true", src)
            self.assertIn("renderer.setClearColor(0x000000, 0);",
                          src)
            self.assertIn("background: transparent", src)

    def test_honest_revert_comment_present(self):
        # The src comment must warn future builds off the
        # opaque key-colour clear, with the evidence.
        self.assertIn("BUILD 50", CAT_SRC)
        self.assertIn("magenta box", CAT_SRC)
        self.assertIn("NEVER reintroduce", CAT_SRC)
        self.assertIn("not\n    // TransparencyKey-keyed", CAT_SRC)

    def test_build49_rendering_fixes_kept(self):
        for src in (CAT_SRC, CAT_HTML):
            self.assertIn("antialias: false", src)
            self.assertIn("OUTLINE_TEXELS = 6.0", src)
            self.assertIn("outlineMaterial", src)
            self.assertNotIn("filter: drop-shadow", src)
            self.assertNotIn("WS_EX_COMPOSITED", src)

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
        self.assertNotIn('<span class="build-tag">BUILD 49</span>',
                         mini)
        hud = (ROOT / "jarvis-hud.html").read_text(encoding="utf-8")
        self.assertLess(hud.index("BUILD 50"), hud.index("BUILD 49"))
        self.assertLess(hud.index("BUILD 49"), hud.index("BUILD 48"))
        # BUILD 49 entry's opaque-clear claim corrected in HUD.
        self.assertIn("REVERTED IN BUILD 50", hud)
        self.assertIn("BUILD 50", b50.BUILD50_MARKER)
        self.assertIn("magenta box", b50.BUILD50_MARKER)
        self.assertEqual(b50.MINI_TITLE_BUILD_TAG, "BUILD 50")
        self.assertIn("import jarvis_build50 as b50", JARVIS_SRC)

    def test_build_lists_include_b50(self):
        for fname in ("appveyor.yml", "build.bat",
                      ".github/workflows/build-exe.yml"):
            text = (ROOT / fname).read_text(encoding="utf-8")
            self.assertIn('--add-data "jarvis_build49.py;." '
                          '--add-data "jarvis_build50.py;."', text,
                          fname)
            self.assertIn("--hidden-import jarvis_build50", text,
                          fname)
            self.assertEqual(text.count('"') % 2, 0, fname)
            self.assertNotIn("spike_composition", text, fname)

    def test_readme_build50_honest(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("## BUILD 50", text)
        self.assertIn("magenta rectangle", text)
        self.assertIn("REVERTED in BUILD 50", text)
        self.assertIn("Faizan's PC screenshot", text)
        self.assertIn("NOT pushed/uploaded", text)


if __name__ == "__main__":
    unittest.main()
