"""BUILD 25 tests — DEXTOR mini mode: floating cat roams the screen,
text box always floating bottom-right, no full window.

The cat is an ORIGINAL drawing (SVG in dextor-cat.html) — not Dexter's
exact mascot: no copied image, no "dex" branding.
"""

import random
import unittest
from pathlib import Path

import jarvis_build25 as b25


class TestBuild25Mini(unittest.TestCase):
    def test_marker(self):
        self.assertIn("BUILD 25", b25.BUILD25_MARKER)
        self.assertIn("DEXTOR", b25.BUILD25_MARKER)

    def test_mini_arg(self):
        self.assertTrue(b25.is_mini_arg(["mini"]))
        self.assertTrue(b25.is_mini_arg(["DEXTOR.exe", "float"]))
        self.assertFalse(b25.is_mini_arg([]))
        self.assertFalse(b25.is_mini_arg(["DEXTOR.exe"]))

    def test_text_window_is_bottom_right(self):
        x, y = b25.text_window_position(1920, 1080)
        self.assertEqual((x, y), (1920 - 340 - 16, 1080 - 150 - 16))
        self.assertGreaterEqual(x, 0)
        self.assertGreaterEqual(y, 0)

    def test_cat_roams_and_never_stands_still(self):
        rng = random.Random(7)
        cur = (100, 100)
        seen = set()
        for _ in range(10):
            nxt = b25.next_roam_position(1920, 1080, cur, rng=rng)
            self.assertNotEqual(nxt, cur)
            self.assertGreaterEqual(nxt[0], 16)
            self.assertGreaterEqual(nxt[1], 16)
            self.assertLessEqual(nxt[0], 1920 - 180 - 16)
            self.assertLessEqual(nxt[1], 1080 - 180 - 16)
            # Never lands on the bottom-right text box.
            tx, ty = b25.text_window_position(1920, 1080)
            self.assertFalse(nxt[0] < tx + 340 and nxt[0] + 180 > tx
                             and nxt[1] < ty + 150 and nxt[1] + 180 > ty)
            seen.add(nxt)
            cur = nxt
        self.assertGreater(len(seen), 5)

    def test_glide_is_smooth_not_a_teleport(self):
        steps = b25.glide_steps((0, 0), (120, 0))
        self.assertGreater(len(steps), 5)
        self.assertEqual(steps[-1], (120, 0))
        for (x1, _), (x2, _) in zip(steps, steps[1:]):
            self.assertLessEqual(abs(x2 - x1), 13)

    def test_roam_interval(self):
        self.assertGreaterEqual(b25.ROAM_MIN_SECONDS, 5)
        self.assertLessEqual(b25.ROAM_MAX_SECONDS, 30)

    def test_mini_pages_exist_and_are_original(self):
        # BUILD 34: this test is about OUR content (no Dexter
        # branding, a real 3D character, no pictures) — it reads
        # the SOURCE, because the generated dextor-cat.html
        # inlines the third-party three.min.js library, whose
        # minified code legitimately contains "dex" inside words
        # like "index".
        cat = Path("dextor-cat.src.html").read_text(encoding="utf-8")
        # BUILD 30 3D: the cat is a real 3D character built live
        # from Three.js shapes — shirt says "dox" (Dextor's own
        # name), no pictures, no copied art.
        self.assertIn("three.min.js", cat)
        self.assertIn("THREE.", cat)
        self.assertIn("dox", cat)
        self.assertIn("Dextor", cat)
        self.assertNotIn("<img", cat)
        self.assertNotIn("<svg", cat)
        self.assertNotIn("dex\"", cat.lower())
        self.assertNotIn('src="http', cat)  # no copied image, self-drawn only
        self.assertNotIn('href="http', cat)
        mini = Path("dextor-mini.html").read_text(encoding="utf-8")
        self.assertIn('id="cmdInput"', mini)
        self.assertIn("native_chat", mini)
        # The text box is always visible — never hidden by default.
        self.assertNotIn("display:none", mini)
        self.assertNotIn("visibility:hidden", mini)
        self.assertNotIn('hidden"', mini)

    def test_jarvis_routes_mini_arg(self):
        src = Path("jarvis.py").read_text(encoding="utf-8")
        self.assertIn("_run_mini(app)", src)
        # BUILD 26: routing moved to launch_mode in jarvis_build26 —
        # 'mini' is the default, the full HUD needs 'full'.
        self.assertIn('launch_mode(sys.argv[1:]) == "full"', src)
        self.assertIn("dextor-cat.html", src)
        self.assertIn("dextor-mini.html", src)

    def test_builders_include_mini_files(self):
        for name in ("appveyor.yml", "build.bat",
                     ".github/workflows/build-exe.yml"):
            text = Path(name).read_text(encoding="utf-8")
            self.assertIn("jarvis_build25", text, name)
            self.assertIn("dextor-mini.html", text, name)
            self.assertIn("dextor-cat.html", text, name)


if __name__ == "__main__":
    unittest.main()
