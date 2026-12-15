"""BUILD 37 tests — arrival animations: Superman landing /
Ronaldo Suiii, picked at random 50/50 on every teleport arrival.

Run:  python3 -m unittest discover -s tests -v
Covers: the b37 marker + durations + pick (forced each way via a
fake rng, both reachable via seeded Randoms, default rng), the cat
page animations (both applyAnim branches, API functions, window
exports, no-op fallbacks in both failure blocks, ?pose= support,
durations, no glow/beam/shake/dust/audio/text added, character
size and camera unchanged, transparent background untouched), the
jarvis.py _teleport wiring (b37 import, random pick after
cat.move(), the picked JS call, pop() still never called,
portalOut() departure unchanged, failure swallowed so he just
stands normally), and jarvis_build37.py in the build lists.
No network, no windows, no real WebView.
"""
import random
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jarvis  # noqa: F401  (importing jarvis must keep working)
import jarvis_build37 as b37

ROOT = Path(__file__).resolve().parent.parent
JARVIS_SRC = (ROOT / "jarvis.py").read_text(encoding="utf-8")
CAT_SRC = (ROOT / "dextor-cat.src.html").read_text(encoding="utf-8")
CAT_HTML = (ROOT / "dextor-cat.html").read_text(encoding="utf-8")


class _FakeRng:
    """choice() returns exactly what it is told to, and records
    the sequence it was offered."""
    def __init__(self, pick):
        self.pick = pick
        self.seen_seq = None

    def choice(self, seq):
        self.seen_seq = seq
        return self.pick


class TestMarkerAndDurations(unittest.TestCase):
    def test_marker(self):
        self.assertIn("BUILD 37", b37.BUILD37_MARKER)
        self.assertIn("SUPERMAN", b37.BUILD37_MARKER)
        self.assertIn("SUIII", b37.BUILD37_MARKER)

    def test_arrival_animations(self):
        self.assertEqual(b37.ARRIVAL_ANIMATIONS,
                         ("supermanLand", "suiii"))

    def test_durations(self):
        # Superman ~1.1s, Suiii ~1.6s — matches the _runAnim calls.
        self.assertEqual(b37.SUPERMAN_LAND_MS, 1100)
        self.assertEqual(b37.SUIII_MS, 1600)


class TestPickArrivalAnimation(unittest.TestCase):
    def test_forced_superman(self):
        rng = _FakeRng("supermanLand")
        self.assertEqual(b37.pick_arrival_animation(rng), "supermanLand")
        self.assertEqual(rng.seen_seq, b37.ARRIVAL_ANIMATIONS)

    def test_forced_suiii(self):
        rng = _FakeRng("suiii")
        self.assertEqual(b37.pick_arrival_animation(rng), "suiii")
        self.assertEqual(rng.seen_seq, b37.ARRIVAL_ANIMATIONS)

    def test_both_reachable(self):
        # A 50/50 pick over many seeded Randoms must produce both.
        seen = set()
        for seed in range(200):
            seen.add(b37.pick_arrival_animation(random.Random(seed)))
            if len(seen) == 2:
                break
        self.assertEqual(seen, {"supermanLand", "suiii"})

    def test_default_rng_returns_one_of_the_two(self):
        for _ in range(20):
            self.assertIn(b37.pick_arrival_animation(),
                          b37.ARRIVAL_ANIMATIONS)

    def test_js_call_for_each_pick(self):
        # The _teleport loop formats the pick as a JS call — the
        # call must name exactly the picked animation.
        for forced, expected in (("supermanLand", "supermanLand()"),
                                 ("suiii", "suiii()")):
            pick = b37.pick_arrival_animation(_FakeRng(forced))
            self.assertEqual("%s()" % pick, expected)


class TestCatPageAnimations(unittest.TestCase):
    def test_apply_anim_branches_exist_in_source(self):
        self.assertIn('name === "superman-land"', CAT_SRC)
        self.assertIn('name === "suiii"', CAT_SRC)

    def test_api_functions_exist_in_source(self):
        self.assertIn("function supermanLand()", CAT_SRC)
        self.assertIn("function suiii()", CAT_SRC)

    def test_run_anim_durations(self):
        self.assertIn('_runAnim("superman-land", 1100)', CAT_SRC)
        self.assertIn('_runAnim("suiii", 1600)', CAT_SRC)

    def test_window_exports_in_source_and_built_page(self):
        for text in (CAT_SRC, CAT_HTML):
            self.assertIn("window.supermanLand = supermanLand;", text)
            self.assertIn("window.suiii = suiii;", text)

    def test_noop_fallbacks_in_both_failure_blocks(self):
        # THREE missing AND WebGL failed must both define the new
        # API as no-ops, so the text box keeps working.
        self.assertEqual(
            CAT_SRC.count("window.supermanLand = function () {};"), 2)
        self.assertEqual(
            CAT_SRC.count("window.suiii = function () {};"), 2)

    def test_pose_param_support(self):
        self.assertIn('pose === "superman"', CAT_SRC)
        self.assertIn('pose === "suiii"', CAT_SRC)

    def test_built_page_has_both_animations(self):
        self.assertIn('name === "superman-land"', CAT_HTML)
        self.assertIn('name === "suiii"', CAT_HTML)
        self.assertIn("function supermanLand()", CAT_HTML)
        self.assertIn("function suiii()", CAT_HTML)

    def test_superman_has_no_glow_beam_shake_or_dust(self):
        branch = CAT_SRC.split('name === "superman-land"')[1]
        branch = branch.split('} else if (name === "suiii")')[0]
        # Strip // comments (the header comment itself names what
        # is NOT added) — only the code may not add them.
        code = "\n".join(
            line for line in branch.splitlines()
            if not line.strip().startswith("//"))
        for banned in ("glow", "beam", "shake", "dust", "sparkle"):
            self.assertNotIn(banned, code.lower())

    def test_suiii_has_no_audio_or_text(self):
        branch = CAT_SRC.split('name === "suiii"')[1]
        branch = branch.split('} else if (name === "waving")')[0]
        self.assertNotIn("Audio", branch)
        self.assertNotIn("fillText", branch)
        self.assertNotIn("Siu", branch)

    def test_animations_return_to_base_pose(self):
        # Superman: the crouch eases back to 0 by the end.
        self.assertIn("crouch = 1 - (rp * rp * (3 - 2 * rp))", CAT_SRC)
        # Suiii: the spin and the spread both ease back to 0.
        self.assertIn("spin = Math.PI * (1 - se)", CAT_SRC)
        self.assertIn("spread = 1.5 * (1 - se)", CAT_SRC)

    def test_character_size_and_camera_unchanged(self):
        # Size and camera NEVER change — the new animations only
        # move the existing parts.
        self.assertIn("var CHAR_H = 2.3;", CAT_SRC)
        self.assertIn("CHAR_H * (576 / 736)", CAT_SRC)
        self.assertIn("PerspectiveCamera(35,", CAT_SRC)
        self.assertIn(
            "camera.position.set(Math.sin(_rad) * 6.4, 1.5,"
            " Math.cos(_rad) * 6.4)", CAT_SRC)
        self.assertIn("camera.lookAt(0, 1.15, 0)", CAT_SRC)

    def test_transparent_background_untouched(self):
        # No background behind the character: the page stays
        # transparent and the renderer clears with alpha 0.
        self.assertIn("background: transparent", CAT_SRC)
        # BUILD 50 regression guard: no opaque key-colour clear
        # (magenta box on Faizan's PC, 2026-12-15).
        self.assertIn("renderer.setClearColor(0x000000, 0);",
                      CAT_SRC)
        self.assertNotIn("KEY_MODE", CAT_SRC)
        self.assertNotIn("0xff00ff", CAT_SRC)


class TestTeleportWiring(unittest.TestCase):
    def _teleport_block(self):
        i = JARVIS_SRC.index("def _teleport():")
        return JARVIS_SRC[i:i + 6000]

    def test_imports_b37(self):
        self.assertIn("import jarvis_build37 as b37", JARVIS_SRC)

    def test_random_pick_after_move(self):
        block = self._teleport_block()
        self.assertIn("cat.move(nxt[0], nxt[1])", block)
        # The pick happens after the move (arrival, not departure).
        self.assertLess(block.index("cat.move(nxt[0], nxt[1])"),
                        block.index("b37.pick_arrival_animation(_random)"))

    def test_picked_js_call(self):
        block = self._teleport_block()
        self.assertIn('cat.evaluate_js("%s()" % _arrival)', block)

    def test_pop_still_never_called_on_arrival(self):
        self.assertNotIn('evaluate_js("pop()")', JARVIS_SRC)

    def test_portal_out_departure_unchanged(self):
        self.assertIn('evaluate_js("portalOut()")', JARVIS_SRC)

    def test_arrival_failure_is_swallowed(self):
        # The JS call sits in a try/except: if it fails he just
        # stands normally at the new spot — never a crash.
        block = self._teleport_block()
        call = block.index('cat.evaluate_js("%s()" % _arrival)')
        tail = block[call:call + 500]
        self.assertIn("except Exception", tail)

    def test_fallback_pick_without_b37(self):
        # If the module is ever missing, the loop still picks
        # 50/50 from the same two names.
        block = self._teleport_block()
        self.assertIn('_random.choice(\n', block)
        self.assertIn('"supermanLand", "suiii"', block)


class TestBuildLists(unittest.TestCase):
    def test_build37_in_build_lists(self):
        for fname in ("appveyor.yml", "build.bat",
                      ".github/workflows/build-exe.yml"):
            text = (ROOT / fname).read_text(encoding="utf-8")
            self.assertIn("jarvis_build37.py;.", text, fname)
            self.assertIn("--hidden-import jarvis_build37", text, fname)


if __name__ == "__main__":
    unittest.main()
