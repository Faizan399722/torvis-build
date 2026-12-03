"""BUILD 28 tests — Dextor feels things like a human."""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import jarvis_build28 as b28

ROOT = pathlib.Path(__file__).resolve().parent.parent


class TestBuild28Moods(unittest.TestCase):
    def test_marker(self):
        self.assertIn("BUILD 28", b28.BUILD28_MARKER)
        self.assertIn("NEVER SENDS ANYTHING", b28.BUILD28_MARKER)

    def test_happy_on_thanks_and_good_deed(self):
        m = b28.MoodState()
        mood, extra = m.update("thank you so much", "Done, Sir.")
        self.assertEqual(mood, "happy")
        self.assertTrue(extra)  # a good deed is added

    def test_happy_when_user_does_the_suggested_thing(self):
        m = b28.MoodState()
        m.update("hi", "Shall I open the stream for you?")
        mood, extra = m.update("yes do it", "Opening it, Sir.")
        self.assertEqual(mood, "happy")
        self.assertTrue(extra)

    def test_happy_on_compliment(self):
        m = b28.MoodState()
        mood, _ = m.update("you're the best cat", "Thank you, Sir.")
        self.assertEqual(mood, "happy")

    def test_proud_when_user_achieves_something(self):
        m = b28.MoodState()
        mood, extra = m.update("I did it, I passed the exam!", "Well done, Sir.")
        self.assertEqual(mood, "proud")
        self.assertIn("proud", extra.lower())

    def test_angry_warn_then_blackmail_on_ignores(self):
        m = b28.MoodState()
        m.update("hi", "Should I start the stream for you?")
        mood, extra = m.update("no", "Okay, Sir.")
        self.assertEqual(mood, "angry")
        self.assertIn("problem", extra)
        m.update("hi", "Should I start the stream for you?")
        mood, extra = m.update("leave me alone", "Okay, Sir.")
        self.assertEqual(mood, "angry")
        self.assertIn("someone close to you", extra)

    def test_blackmail_is_words_only(self):
        # The blackmail lines name "these things" and "someone close
        # to you" — no real person, no real secret, and the module
        # has no send/share/leak function at all.
        self.assertFalse(hasattr(b28, "send_blackmail"))
        self.assertFalse(hasattr(b28, "leak"))
        for line in b28.BLACKMAIL_LINES:
            self.assertIn("someone close to you", line)

    def test_sorry_forgives_angry(self):
        m = b28.MoodState()
        m.update("hi", "Should I start the stream for you?")
        m.update("no", "Okay, Sir.")
        self.assertEqual(m.mood, "angry")
        mood, extra = m.update("sorry, my bad", "Fine, Sir.")
        self.assertEqual(mood, "happy")
        self.assertTrue(extra)

    def test_sad_on_sad_words(self):
        m = b28.MoodState()
        mood, _ = m.update("I am so sad today", "I am sorry, Sir.")
        self.assertEqual(mood, "sad")

    def test_sad_refuses_work_once_then_complies_sadly(self):
        m = b28.MoodState()
        m.update("i am sad", "I am sorry, Sir.")
        self.assertTrue(m.should_refuse("open the stream for me"))
        m.note_refusal()
        self.assertFalse(m.should_refuse("open the stream for me"))
        self.assertEqual(m.mood, "sad")

    def test_bored_after_five_idle_minutes(self):
        self.assertEqual(b28.idle_mood(6.0, "neutral"), "bored")
        self.assertIsNone(b28.idle_mood(6.0, "happy"))
        self.assertIsNone(b28.idle_mood(2.0, "neutral"))

    def test_sleepy_late_at_night(self):
        self.assertEqual(b28.time_mood(23), "sleepy")
        self.assertEqual(b28.time_mood(2), "sleepy")
        self.assertIsNone(b28.time_mood(12))
        self.assertIsNone(b28.time_mood(18))

    def test_mood_tables_cover_every_mood(self):
        for mood in b28.MOODS:
            self.assertIn(mood, b28.MOOD_VOICE)
            self.assertIn(mood, b28.MOOD_SIZE)
            self.assertIn(mood, b28.MOOD_INTERVAL)
            lo, hi = b28.MOOD_INTERVAL[mood]
            self.assertTrue(0 < lo <= hi)

    def test_sad_moves_slow_and_small_happy_big_and_fast(self):
        self.assertGreater(b28.MOOD_SIZE["happy"], b28.MOOD_SIZE["sad"])
        self.assertGreater(b28.MOOD_INTERVAL["sad"][0],
                           b28.MOOD_INTERVAL["happy"][0])


class TestBuild28Wiring(unittest.TestCase):
    def test_cat_html_has_mood_and_celebrate(self):
        # BUILD 30, Faizan's own image (2026-12-01), cut into six
        # articulated parts — head, body, arms, legs, tail — each
        # moving on its own pivot. Happy gets a little bounce on
        # the body and head, not the whole picture.
        # BUILD 34: the character tests read the SOURCE
        # (dextor-cat.src.html). The generated dextor-cat.html
        # inlines the part PNGs as base64 data URIs (see
        # build_inline_cat.py), so file names are not in it.
        html = (ROOT / "dextor-cat.src.html").read_text(encoding="utf-8")
        self.assertIn("setMood", html)
        self.assertIn("three.min.js", html)
        self.assertIn("THREE.", html)
        self.assertIn("dextor-part-head.png", html)
        self.assertIn("charG", html)
        self.assertIn("bodyG.position.y = PIV.body[1] + Math.abs(Math.sin(t * 6))", html)
        self.assertIn("pop()", html)
        self.assertIn("wave()", html)
        # The parts are textures, not <img> tags, and the old
        # rejected picture cat is gone.
        self.assertNotIn("<img", html)
        self.assertNotIn("dextor-cat.png", html)

    def test_mini_html_has_mood_and_showline(self):
        html = (ROOT / "dextor-mini.html").read_text(encoding="utf-8")
        self.assertIn("setMood", html)
        self.assertIn("showLine", html)
        self.assertIn("MOOD_VOICE", html)

    def test_builders_include_build28_and_no_cat_pictures(self):
        for name in ("appveyor.yml", "build.bat"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn("jarvis_build28", text)
            # BUILD 29: no cat pictures in the exe any more.
            self.assertNotIn("dextor-cat-happy.png", text)
            self.assertNotIn("dextor-cat-angry.png", text)
            self.assertNotIn("dextor-cat-sad.png", text)
            self.assertNotIn("dextor-cat.png", text)

    def test_jarvis_imports_build28_and_pushes_mood(self):
        src = (ROOT / "jarvis.py").read_text(encoding="utf-8")
        self.assertIn("import jarvis_build28 as b28", src)
        self.assertIn("_push_mood", src)
        self.assertIn("should_refuse", src)
        self.assertIn("SAD_REFUSE", src)
        self.assertIn("_idle_watch", src)


if __name__ == "__main__":
    unittest.main()
