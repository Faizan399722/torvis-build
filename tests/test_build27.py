"""BUILD 27 tests — the cat, fixed the way Faizan asked.

- Proper white-cat picture (dextor-cat.png), not the ugly drawn SVG.
- Moves at RANDOM times: sometimes seconds, sometimes 2-3 minutes.
- TELEPORTS to the new spot — never glides smoothly.
- Voice in the mini text box: calm male natural voice, slower +
  lower (closest match to the voice in the videos; no voice clone).
"""

import random
import unittest
from pathlib import Path

import jarvis_build27 as b27


class TestBuild27Cat(unittest.TestCase):
    def test_marker(self):
        self.assertIn("BUILD 27", b27.BUILD27_MARKER)
        self.assertIn("TELEPORT", b27.BUILD27_MARKER)

    def test_random_times_not_a_fixed_beat(self):
        # Sometimes a few seconds, sometimes 2 minutes, sometimes 3.
        rng = random.Random(11)
        waits = [b27.roam_interval_seconds(rng=rng) for _ in range(200)]
        self.assertEqual(b27.ROAM_MIN_SECONDS, 5)
        self.assertEqual(b27.ROAM_MAX_SECONDS, 180)
        self.assertLess(min(waits), 60)
        self.assertGreater(max(waits), 120)
        self.assertGreater(len(set(waits)), 50)

    def test_teleport_not_glide(self):
        self.assertTrue(b27.CAT_TELEPORTS)
        self.assertFalse(b27.CAT_GLIDES)
        src = Path("jarvis.py").read_text(encoding="utf-8")
        self.assertIn("_teleport", src)
        self.assertIn("move_cat", src)
        self.assertNotIn("glide_steps", src)
        self.assertNotIn("def _roam", src)
        self.assertNotIn("target=_roam", src)
        self.assertNotIn("roam_interval_seconds() if b25", src)

    def test_cat_is_a_picture_not_the_drawn_svg(self):
        cat = Path("dextor-cat.html").read_text(encoding="utf-8")
        self.assertIn("dextor-cat.png", cat)
        self.assertIn("mix-blend-mode: screen", cat)
        self.assertNotIn("<svg", cat)
        self.assertIn("move_cat", cat)
        self.assertTrue(Path("dextor-cat.png").exists())
        self.assertGreater(Path("dextor-cat.png").stat().st_size, 100_000)

    def test_voice_is_calm_male_slower_lower(self):
        mini = Path("dextor-mini.html").read_text(encoding="utf-8")
        self.assertIn("Microsoft Guy Online", mini)
        self.assertIn("Microsoft Christopher Online", mini)
        # BUILD 28: rate/pitch now follow the mood (MOOD_VOICE table);
        # neutral is still 0.9 / 0.9, the calm slower-lower voice.
        self.assertIn("MOOD_VOICE", mini)
        self.assertIn("neutral: [0.9, 0.9]", mini)
        self.assertIn("u.rate = tone[0]", mini)
        self.assertIn("u.pitch = tone[1]", mini)
        # No bare default-voice speak any more.
        self.assertNotIn("speechSynthesis.speak(new SpeechSynthesisUtterance(text))", mini)
        self.assertEqual(b27.SPEECH_RATE, 0.9)
        self.assertEqual(b27.SPEECH_PITCH, 0.9)
        self.assertIn("Guy", b27.VOICE_PREFS[0])

    def test_builders_include_cat_picture_and_build27(self):
        for name in ("appveyor.yml", "build.bat",
                     ".github/workflows/build-exe.yml"):
            text = Path(name).read_text(encoding="utf-8")
            self.assertIn("jarvis_build27", text, name)
            self.assertIn("dextor-cat.png", text, name)


if __name__ == "__main__":
    unittest.main()
