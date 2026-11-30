"""BUILD 26 tests — DEXTOR opens in mini mode by default.

Faizan, 2026-11-30: a plain double-click of DEXTOR.exe opened the
full HUD window. He does not want that interface any more. From
BUILD 26, no argument (and 'mini') means the floating cat + text
box only; the full HUD opens only with 'full'.
"""

import unittest
from pathlib import Path

import jarvis_build26 as b26


class TestBuild26DefaultMini(unittest.TestCase):
    def test_marker(self):
        self.assertIn("BUILD 26", b26.BUILD26_MARKER)
        self.assertIn("MINI BY DEFAULT", b26.BUILD26_MARKER)

    def test_plain_double_click_is_mini(self):
        self.assertEqual(b26.launch_mode([]), "mini")
        self.assertEqual(b26.launch_mode(["DEXTOR.exe"]), "mini")

    def test_mini_arg_is_mini(self):
        self.assertEqual(b26.launch_mode(["mini"]), "mini")
        self.assertEqual(b26.launch_mode(["DEXTOR.exe", "float"]), "mini")

    def test_full_arg_is_full(self):
        self.assertEqual(b26.launch_mode(["full"]), "full")
        self.assertEqual(b26.launch_mode(["DEXTOR.exe", "full"]), "full")
        self.assertTrue(b26.is_full_arg(["hud"]))
        self.assertFalse(b26.is_full_arg([]))

    def test_jarvis_routes_default_to_mini(self):
        src = Path("jarvis.py").read_text(encoding="utf-8")
        self.assertIn('launch_mode(sys.argv[1:]) == "full"', src)
        self.assertIn("_run_mini(app)", src)
        # The window title must not say J.A.R.V.I.S. any more.
        self.assertNotIn('"J.A.R.V.I.S."', src)
        self.assertIn('"D.E.X.T.O.R."', src)

    def test_hud_footer_renamed(self):
        html = Path("jarvis-hud.html").read_text(encoding="utf-8")
        self.assertIn("DEXTOR NATIVE", html)
        self.assertNotIn("TORVIS NATIVE", html)
        self.assertIn("BUILD 26", html)

    def test_builders_include_build26(self):
        for name in ("appveyor.yml", "build.bat",
                     ".github/workflows/build-exe.yml"):
            text = Path(name).read_text(encoding="utf-8")
            self.assertIn("jarvis_build26", text, name)


if __name__ == "__main__":
    unittest.main()
