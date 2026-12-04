"""BUILD 30 — window buttons: Dextor jumps onto a window's
minimize / maximize / close button or the taskbar and reacts on
top of it. Tests the pure logic in jarvis_build30.py, the wiring
in jarvis.py (reaction + autonomous climb), the isSleeping hook in
the cat page, and the demo page's button jump. BUILD 36 (Faizan,
2026-12-04) removed the CLICK hook that drove him to the taskbar:
no click moves him any more — the autonomous climb is the only
way he gets onto a button now (see TestAutonomousButtonClimb)."""
import os
import random
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import jarvis_build28 as b28
import jarvis_build30 as b30

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.dirname(HERE)
CAT = open(os.path.join(CODE, "dextor-cat.html")).read()
JARVIS = open(os.path.join(CODE, "jarvis.py")).read()
DEMO = os.path.join(os.path.expanduser("~"), "workspace",
                    "dextor-3d-demo.html")

# A normal window: (left, top, right, bottom).
WIN = (100, 100, 900, 700)
# A taskbar along the bottom of a 1920x1080 screen.
TASK = (0, 1040, 1920, 1080)


def _sentences(line):
    return [s for s in re.split(r"[.!?]+", line) if s.strip()]


class TestClassifyButtonClick(unittest.TestCase):
    def test_close_is_the_rightmost_button(self):
        self.assertEqual(
            b30.classify_button_click(880, 110, WIN, "Notepad"), "close")

    def test_maximize_is_middle(self):
        self.assertEqual(
            b30.classify_button_click(830, 110, WIN, "Notepad"),
            "maximize")

    def test_minimize_is_leftmost_of_the_three(self):
        self.assertEqual(
            b30.classify_button_click(785, 110, WIN, "Notepad"),
            "minimize")

    def test_title_bar_text_is_not_a_button(self):
        self.assertIsNone(
            b30.classify_button_click(400, 110, WIN, "Notepad"))

    def test_below_the_title_bar_is_not_a_button(self):
        self.assertIsNone(
            b30.classify_button_click(880, 200, WIN, "Notepad"))

    def test_outside_the_window_is_not_a_button(self):
        self.assertIsNone(
            b30.classify_button_click(50, 110, WIN, "Notepad"))
        self.assertIsNone(
            b30.classify_button_click(880, 99, WIN, "Notepad"))

    def test_taskbar_by_class(self):
        self.assertEqual(
            b30.classify_button_click(500, 1060, TASK, "Shell_TrayWnd"),
            "taskbar")

    def test_secondary_taskbar_too(self):
        self.assertEqual(
            b30.classify_button_click(
                500, 1060, TASK, "Shell_SecondaryTrayWnd"), "taskbar")

    def test_taskbar_click_outside_its_rect_is_not_a_button(self):
        self.assertIsNone(
            b30.classify_button_click(
                2000, 1060, TASK, "Shell_TrayWnd"))

    def test_real_app_classes_classify_by_position(self):
        # Chrome, Explorer, Notepad — the buttons are in the same
        # place whatever the window is called.
        self.assertEqual(
            b30.classify_button_click(880, 110, WIN, "Chrome_WidgetWin_1"),
            "close")


class TestButtonTargetPosition(unittest.TestCase):
    def test_close_lands_directly_beneath_the_button(self):
        # Close button centre x = (855+900)//2 = 877; top = 100+32.
        self.assertEqual(
            b30.button_target_position("close", 880, 110, WIN, 180,
                                       1920, 1080),
            (877 - 90, 132))

    def test_minimize_and_maximize_centred_on_their_button(self):
        self.assertEqual(
            b30.button_target_position("minimize", 785, 110, WIN, 180,
                                       1920, 1080),
            (787 - 90, 132))
        self.assertEqual(
            b30.button_target_position("maximize", 830, 110, WIN, 180,
                                       1920, 1080),
            (832 - 90, 132))

    def test_taskbar_stands_on_top_of_it(self):
        # Feet on the taskbar's top edge (1040), 8 px of overlap.
        self.assertEqual(
            b30.button_target_position("taskbar", 500, 1060, TASK, 180,
                                       1920, 1080),
            (410, 868))

    def test_taskbar_click_near_the_left_edge_clamps_on_screen(self):
        pos = b30.button_target_position("taskbar", 50, 1060, TASK, 180,
                                         1920, 1080)
        self.assertEqual(pos[0], 0)
        self.assertEqual(pos[1], 868)

    def test_close_near_the_right_edge_clamps_inside_the_screen(self):
        near_right = (1700, 100, 1920, 700)
        pos = b30.button_target_position("close", 1900, 110, near_right,
                                         180, 1920, 1080)
        self.assertEqual(pos, (1920 - 180, 132))

    def test_unknown_button_is_none(self):
        self.assertIsNone(
            b30.button_target_position("start", 50, 1060, TASK, 180))


class TestButtonReaction(unittest.TestCase):
    def test_minimize_waves_goodbye(self):
        r = b30.button_reaction("minimize")
        self.assertEqual(r["anim"], "wave")
        self.assertIsNone(r["mood"])

    def test_maximize_is_a_happy_stretch(self):
        # Stretch appears in no video frame, so the maximize
        # reaction waves happily on top of the big window instead.
        r = b30.button_reaction("maximize")
        self.assertEqual(r["anim"], "wave")
        self.assertEqual(r["mood"], "happy")

    def test_close_is_sad(self):
        r = b30.button_reaction("close")
        self.assertIsNone(r["anim"])
        self.assertEqual(r["mood"], "sad")

    def test_taskbar_is_a_happy_pop(self):
        r = b30.button_reaction("taskbar")
        self.assertIsNone(r["anim"])
        self.assertEqual(r["mood"], "happy")

    def test_every_reaction_line_is_short_and_calls_him_sir(self):
        for button in ("minimize", "maximize", "close", "taskbar"):
            line = b30.button_reaction(button)["line"]
            self.assertIn("Sir", line)
            self.assertLessEqual(len(_sentences(line)), 3)

    def test_anim_is_a_real_cat_page_call(self):
        for button in ("minimize", "maximize", "close", "taskbar"):
            anim = b30.button_reaction(button)["anim"]
            self.assertTrue(
                anim is None or anim == "wave"
                or anim in b30.IDLE_ANIMATIONS,
                "%s has no such animation: %r" % (button, anim))

    def test_mood_is_a_real_mood(self):
        for button in ("minimize", "maximize", "close", "taskbar"):
            mood = b30.button_reaction(button)["mood"]
            self.assertTrue(mood is None or mood in b28.MOODS,
                            "%s has no such mood: %r" % (button, mood))

    def test_unknown_button_is_none(self):
        self.assertIsNone(b30.button_reaction("start"))


class TestButtonWiring(unittest.TestCase):
    def test_cat_page_exposes_is_sleeping(self):
        self.assertIn("window.isSleeping", CAT)

    def test_marker_mentions_window_buttons(self):
        self.assertIn("WINDOW BUTTONS", b30.BUILD30_MARKER)

    def test_jarvis_has_the_reaction_method(self):
        self.assertIn("def _react_to_button", JARVIS)

    def test_jarvis_reaction_wakes_him_first(self):
        i = JARVIS.index("def _react_to_button")
        block = JARVIS[i:i + 3000]
        self.assertIn("is_asleep()", block)
        self.assertIn("_push_sleep(False)", block)

    def test_jarvis_reaction_jumps_onto_the_button(self):
        # Faizan, 2026-12-01 — from his video: he JUMPS up onto
        # the button in an arc and lands on TOP of it — he does
        # NOT teleport there. The window travels a parabola (high
        # in the middle) while the cat page plays the jump-up body
        # motion. No instant move, no pop.
        i = JARVIS.index("def _react_to_button")
        block = JARVIS[i:i + 6000]
        self.assertIn("button_target_position", block)
        self.assertIn('evaluate_js("jumpUp()")', block)
        self.assertIn("arc_h = max(120.0, dist * 0.35)", block)
        self.assertIn("cat.move(int(_x), int(_y))", block)
        self.assertNotIn('evaluate_js("pop()")', block)
        self.assertIn("button_reaction", block)
        self.assertIn("showLine(", block)

    # BUILD 36 (Faizan, 2026-12-04): the click hook is REMOVED.
    # Clicks do NOT direct Dextor any more — he is fully
    # autonomous. These tests pin the removal. The autonomous
    # climb (_react_to_button via _auto_climb_button) is kept and
    # covered by TestAutonomousButtonClimb below.
    def test_no_mouse_hook_in_jarvis(self):
        self.assertNotIn("WH_MOUSE_LL", JARVIS)
        self.assertNotIn("SetWindowsHookExW", JARVIS)
        self.assertNotIn("WM_LBUTTONDOWN", JARVIS)
        self.assertNotIn("GetMessageW", JARVIS)
        self.assertNotIn("CallNextHookEx", JARVIS)

    def test_no_button_watch_function(self):
        self.assertNotIn("def _button_watch", JARVIS)
        self.assertNotIn("target=_button_watch", JARVIS)
        self.assertNotIn("_mouse_hook", JARVIS)

    def test_no_click_path_to_the_reaction(self):
        # No click handler hands a click to _react_to_button any
        # more — only the autonomous _auto_climb_button does.
        self.assertNotIn("_on_click", JARVIS)
        self.assertNotIn("classify_button_click", JARVIS)


class TestDemoButtons(unittest.TestCase):
    def test_demo_has_the_button_jump(self):
        self.assertTrue(os.path.exists(DEMO), "regenerate the demo first")
        demo = open(DEMO).read()
        self.assertIn("jumpToButton", demo)
        self.assertIn("data-btn", demo)
        self.assertIn("isSleeping", demo)

    def test_demo_buttons_cover_all_four(self):
        demo = open(DEMO).read()
        for button in ("minimize", "maximize", "close", "taskbar"):
            self.assertIn('data-btn="%s"' % button, demo)


class TestAutonomousButtonClimb(unittest.TestCase):
    def test_pick_random_button_target(self):
        # Faizan, 2026-12-01: on his own will, he climbs onto a
        # random window's button. The pick returns a caption button
        # with its centre point and the window rect.
        target = b30.pick_random_button_target([WIN], random.Random(1))
        self.assertIsNotNone(target)
        button, x, y, rect = target
        self.assertIn(button, ("minimize", "maximize", "close"))
        self.assertEqual(rect, WIN)
        # The point is the centre of that button (45 wide, 32 tall).
        n = {"minimize": 3, "maximize": 2, "close": 1}[button]
        self.assertEqual(x, WIN[2] - (n - 1) * 45 - 22)
        self.assertEqual(y, WIN[1] + 16)
        # The point classifies as the same button.
        self.assertEqual(
            b30.classify_button_click(x, y, WIN, "Notepad"), button)

    def test_pick_returns_none_without_a_usable_window(self):
        self.assertIsNone(
            b30.pick_random_button_target([], random.Random(1)))
        # Too narrow for three caption buttons.
        self.assertIsNone(
            b30.pick_random_button_target([(0, 0, 50, 20)],
                                          random.Random(1)))

    def test_auto_climb_wired_into_roam_loop(self):
        # The roam/teleport loop sometimes climbs a button on his
        # own instead of portal-teleporting, and the climb uses the
        # same jump + reaction as a click.
        self.assertIn("def _auto_climb_button", JARVIS)
        self.assertIn("def _visible_window_rects", JARVIS)
        self.assertIn("pick_random_button_target", JARVIS)
        self.assertIn("api._auto_climb_button()", JARVIS)
        self.assertIn("_react_to_button(button, x, y, rect)", JARVIS)


if __name__ == "__main__":
    unittest.main()
