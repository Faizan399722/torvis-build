"""BUILD 30 tests — Dextor sleeps, wakes up, and waits like a human."""

import pathlib
import random
import re
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import jarvis_build30 as b30

ROOT = pathlib.Path(__file__).resolve().parent.parent
# BUILD 34: the character tests read the SOURCE (dextor-cat.src.html),
# where the six part files are referenced by name. The exe loads the
# GENERATED dextor-cat.html, which inlines three.min.js + all part
# PNGs as base64 (see build_inline_cat.py + tests/test_build34.py),
# so its makePart calls carry data URIs, not file names.
HTML = (ROOT / "dextor-cat.src.html").read_text(encoding="utf-8")
JARVIS = (ROOT / "jarvis.py").read_text(encoding="utf-8")
BACKEND = (ROOT / "backend.py").read_text(encoding="utf-8")
B21 = (ROOT / "jarvis_build21.py").read_text(encoding="utf-8")
MINI = (ROOT / "dextor-mini.html").read_text(encoding="utf-8")


class TestBuild30Marker(unittest.TestCase):
    def test_marker(self):
        self.assertIn("BUILD 30", b30.BUILD30_MARKER)
        self.assertIn("NO PICTURES", b30.BUILD30_MARKER)


class TestBuild30WakeSleep(unittest.TestCase):
    def test_wake_english(self):
        for text in ("wake up", "WAKE UP", "wake up dextor",
                     "dextor, wake up", "good morning",
                     "rise and shine", "wake up and open the stream"):
            self.assertTrue(b30.is_wake_command(text), text)

    def test_wake_roman_urdu(self):
        for text in ("utho", "utho dextor", "uth jao", "uth ja",
                     "jaag jao", "jaag"):
            self.assertTrue(b30.is_wake_command(text), text)

    def test_not_wake(self):
        for text in ("open the stream", "what time is it",
                     "remind me at 5", "play a song", ""):
            self.assertFalse(b30.is_wake_command(text), text)

    def test_sleep_command(self):
        for text in ("go to sleep", "sleep", "so jao", "soja",
                     "good night", "take a nap", "so jao dextor"):
            self.assertTrue(b30.is_sleep_command(text), text)

    def test_not_sleep(self):
        for text in ("open the stream", "wake up", "play a song"):
            self.assertFalse(b30.is_sleep_command(text), text)

    def test_strip_wake_command(self):
        self.assertEqual(b30.strip_wake_command("wake up"), "")
        self.assertEqual(b30.strip_wake_command("utho dextor"), "")
        self.assertEqual(b30.strip_wake_command("dextor, wake up"), "")
        self.assertEqual(
            b30.strip_wake_command("wake up and open the stream"),
            "open the stream")
        self.assertEqual(
            b30.strip_wake_command("good morning, open youtube"),
            "open youtube")

    def test_sleep_state_starts_asleep(self):
        s = b30.SleepState()
        self.assertTrue(s.is_asleep())
        self.assertFalse(s.is_awake())

    def test_sleep_state_wake_then_sleep(self):
        s = b30.SleepState()
        self.assertEqual(s.wake(), b30.WAKE_LINES[0])
        self.assertTrue(s.is_awake())
        self.assertEqual(s.sleep(), b30.SLEEP_LINES[0])
        self.assertTrue(s.is_asleep())

    def test_sleepy_replies_rotate(self):
        s = b30.SleepState()
        seen = [s.sleepy_reply() for _ in range(3)]
        self.assertEqual(len(set(seen)), 3)  # all three, in order
        self.assertEqual(s.sleepy_reply(), b30.SLEEPY_REPLIES[0])


class TestBuild30Idle(unittest.TestCase):
    def test_too_soon_is_none(self):
        self.assertIsNone(b30.pick_idle_animation(0, rng=random.Random(0)))
        self.assertIsNone(b30.pick_idle_animation(44, rng=random.Random(0)))

    def test_cooldown_returns_a_real_animation(self):
        name = b30.pick_idle_animation(45, rng=random.Random(0))
        self.assertIn(name, b30.IDLE_ANIMATIONS)
        self.assertNotEqual(name, "coffee")  # needs 90s still

    def test_coffee_after_long_stillness(self):
        # Seeded: random() = 0.134 < 0.25, so coffee is picked.
        self.assertEqual(
            b30.pick_idle_animation(200, rng=random.Random(1)), "coffee")

    def test_coffee_never_below_90_seconds(self):
        for seed in range(20):
            name = b30.pick_idle_animation(89, rng=random.Random(seed))
            self.assertNotEqual(name, "coffee")

    def test_every_animation_has_a_duration(self):
        for name in b30.IDLE_ANIMATIONS:
            self.assertIn(name, b30.IDLE_DURATIONS)
            self.assertGreater(b30.IDLE_DURATIONS[name], 0)

    def test_only_coffee_talks(self):
        self.assertEqual(set(b30.IDLE_LINES), {"coffee"})
        for name in b30.IDLE_LINES:
            self.assertIn(name, b30.IDLE_ANIMATIONS)

    def test_coffee_after_is_longer_than_cooldown(self):
        self.assertGreater(b30.COFFEE_AFTER_SECONDS,
                           b30.IDLE_COOLDOWN_SECONDS)


class TestBuild30Wiring(unittest.TestCase):
    def test_jarvis_imports_b30(self):
        self.assertIn("import jarvis_build30 as b30", JARVIS)

    def test_push_sleep_and_play_idle_exist(self):
        self.assertIn("def _push_sleep", JARVIS)
        self.assertIn("def _play_idle", JARVIS)
        self.assertIn('evaluate_js("setSleep(true)")', JARVIS)
        self.assertIn('evaluate_js("wakeUp()")', JARVIS)
        self.assertIn('evaluate_js("playIdle(%r)"', JARVIS)

    def test_wake_up_comes_to_screen_centre(self):
        # Faizan, 2026-12-01: on wake-up he comes to the MIDDLE of
        # the screen, with motions — portal out at the old spot,
        # window moves to the screen centre, then the wake-up
        # fall/land/turn at the centre. Centre is (screen - cat
        # window) // 2; the move runs on a thread so waking never
        # blocks the chat; a plain wakeUp() stays as the fallback.
        self.assertIn("def _wake_to_centre", JARVIS)
        self.assertIn('evaluate_js("portalOut()")', JARVIS)
        self.assertIn("cat.move(_cx, _cy)", JARVIS)
        self.assertIn("(w - _cw) // 2", JARVIS)
        self.assertIn("(h - _cw) // 2", JARVIS)
        self.assertIn("threading.Thread(target=_wake_to_centre",
                      JARVIS)

    def test_native_chat_sleep_gate(self):
        self.assertIn("is_wake_command", JARVIS)
        self.assertIn("is_sleep_command", JARVIS)
        self.assertIn("strip_wake_command", JARVIS)
        self.assertIn("sleepy_reply", JARVIS)
        self.assertIn("self._sleep = b30.SleepState()", JARVIS)

    def test_mini_starts_asleep(self):
        self.assertIn("api._sleep = b30.SleepState()", JARVIS)
        self.assertIn("_greet_sleep", JARVIS)

    def test_teleport_skips_while_asleep(self):
        self.assertIn("teleporting in his sleep", JARVIS)
        self.assertIn("api._sleep.is_asleep()", JARVIS)
        self.assertIn("api._last_teleport_time", JARVIS)

    def test_idle_watch_plays_idle_animations(self):
        self.assertIn("pick_idle_animation", JARVIS)
        self.assertIn("IDLE_COOLDOWN_SECONDS", JARVIS)
        self.assertIn("api._play_idle(name)", JARVIS)


class TestBuild30Html(unittest.TestCase):
    def test_character_still_faizans(self):
        # BUILD 30, Faizan's own image (2026-12-01), cut into six
        # articulated parts — head, body, arms, legs, tail — each a
        # texture cut from his pixelized PNG. The "dox" lives in the
        # image, not drawn in code; no <img> tag (they are
        # textures), no SVG, no old rejected picture cat.
        for part in ("head", "body", "armL", "armR", "legs", "tail"):
            self.assertIn("dextor-part-%s.png" % part, HTML)
            self.assertTrue((ROOT / ("dextor-part-%s.png" % part)).exists())
        self.assertTrue((ROOT / "dextor-character.png").exists())
        self.assertIn("TextureLoader", HTML)
        self.assertNotIn('fillText("dex"', HTML)
        self.assertNotIn("<img", HTML)
        self.assertNotIn("<svg", HTML)
        self.assertNotIn("dextor-cat.png", HTML)

    def test_sleep_elements_present(self):
        self.assertIn("zzzG", HTML)
        self.assertIn("setSleep", HTML)
        self.assertIn("wakeUp", HTML)
        # Sleeping = LYING at 45° (Faizan, 2026-12-01 — from his
        # video, b7 f001/f003/f006, and his words: body a little
        # more than half under the blanket, head fully out,
        # character at 45°, legs under the blanket; and "face sidha
        # ku 45 degree pe kro"): the body tilts 45° (head to the
        # left) and the FACE tilts WITH it at 45° — NOT
        # counter-rotated level. The blanket covers the lower ~57%
        # of his diagonal body.
        self.assertIn("SLEEP_ROT_Z = Math.PI / 4", HTML)
        self.assertIn("charG.rotation.z = SLEEP_ROT_Z", HTML)
        self.assertNotIn("headG.rotation.z = -SLEEP_ROT_Z", HTML)
        self.assertIn("SLEEP_POS = [0.54, -0.14, 0]", HTML)
        self.assertIn("blanketG", HTML)
        self.assertIn("zzzSprite", HTML)
        self.assertIn("Zzz", HTML)

    def test_sleep_blanket_random_shape(self):
        # Faizan, 2026-12-01: "blanket ki shape ko us hisab se
        # ajust or redraw kro ksi aise tarah ke woh parts cover ho
        # jar tum proper shape na lo", "is blanket ki shape ko or
        # ajeeb kro", and "niche se ajeeb nhi upar se" — the blanket
        # is REDRAWN with the weirdness ON THE TOP edge only, NOT
        # the bottom: the top edge is wavy with a peak, bumps and
        # dips (uneven, hand-drawn), while the bottom edge is a
        # smooth gentle curve. It is an irregular hand-drawn outline
        # (smooth curve through wobbly points, no straight lines,
        # no perfect arcs) shaped to COVER the parts (legs and shirt
        # up to "dox"), top edge high over the "dox" and sloping
        # down on the left so the cheek stays out, always below the
        # chin. Only his head and the shirt above "dox" show. No
        # sphere anywhere.
        self.assertIn("new THREE.Shape()", HTML)
        self.assertIn("splineThru", HTML)
        self.assertIn("ExtrudeGeometry", HTML)
        self.assertNotIn("SphereGeometry(1.3", HTML)
        self.assertNotIn("SphereGeometry(1.1", HTML)
        self.assertNotIn("SphereGeometry(0.85", HTML)
        self.assertNotIn("SLEEP_ARML_POS", HTML)
        self.assertIn("blanketG.position.set(0, 0, 0.10)", HTML)

    def test_sleep_tail_under_blanket(self):
        # Faizan, 2026-12-01: "tail bhi under" — while he sleeps
        # his TAIL is UNDER the blanket too, so it hides while
        # asleep (sleep branch + resetPose) and comes back when he
        # wakes (waking sets it visible; lying-down hides it in the
        # second half as the blanket comes in).
        self.assertIn("tailG.visible = false;", HTML)
        self.assertIn("tailG.visible = !state.sleeping;", HTML)
        self.assertIn("tailG.visible = lie < 0.5;", HTML)
        self.assertIn("tailG.visible = true;", HTML)
        # Faizan, 2026-12-01: "left hand blanket ke under or right
        # hand blanket ke uper", "hand body se alag na ho",
        # "blanket shoulder ko bhi cover kr lein", and "right hand
        # aise kro ke body se bhi alag na ho or aisa lge ke blanket
        # ko character ne apne hathon se pakda ho" — while he
        # sleeps his LEFT hand is UNDER the blanket (at rest at his
        # side, hidden behind it) and his RIGHT hand HOLDS the
        # blanket — it grips the top edge, as if he is holding it
        # with his hand — and the hand must NOT look separate from
        # the body. The blanket's top edge is raised to cover BOTH
        # SHOULDERS (a peak at (0.30, 0.78) covers the right
        # shoulder pivot at world (0.31, 0.74); the left top edge
        # at (-0.28, 0.55) covers the body's left shoulder top at
        # (-0.28, 0.52)). So the right arm goes BEHIND the blanket
        # (z = 0.05, behind its back face at 0.10) — the shoulder
        # hides behind it — while the hand sits HIGH above the
        # blanket's top edge, so a good length of sleeve shows
        # where it comes out from under the blanket, joining the
        # hand to the body. The rotation is +0.52 so the hand lands
        # at world (0.46, 0.70), about 0.10 above the blanket's top
        # edge there (0.60), fingers over the edge as if holding it.
        self.assertIn("SLEEP_ARMR_ROT_Z = 0.52", HTML)
        self.assertIn("SLEEP_ARMR_Z = 0.05", HTML)
        self.assertIn("armRG.position.z = SLEEP_ARMR_Z", HTML)
        self.assertIn("armRG.rotation.z = SLEEP_ARMR_ROT_Z", HTML)
        self.assertNotIn("armLG.position.set(SLEEP_ARML_POS", HTML)
        self.assertIn("new THREE.Vector2(0.30, 0.78)", HTML)
        self.assertIn("new THREE.Vector2(0.45, 0.62)", HTML)
        self.assertIn("new THREE.Vector2(-0.28, 0.55)", HTML)
        self.assertIn("new THREE.Vector2(-0.45, 0.52)", HTML)

    def test_sleep_head_no_glasses_eyes_closed(self):
        # Faizan, 2026-12-01: while he sleeps he wears NO glasses
        # and his eyes are CLOSED. A second head texture
        # (dextor-part-head-sleep.png — same head, glasses painted
        # out in fur white, closed-eye curves drawn in) swaps in
        # while he sleeps and swaps back when he wakes.
        self.assertIn("dextor-part-head-sleep.png", HTML)
        self.assertIn("headTexSleep", HTML)
        self.assertIn("setHeadSleeping(true)", HTML)
        self.assertIn("setHeadSleeping(false)", HTML)
        self.assertIn("setHeadSleeping(state.sleeping)", HTML)

    def test_pillow_elements_present(self):
        # Faizan, 2026-12-01 — from his video (b7 f001/f003/f006)
        # and his words: NO bed, NO pillow. Sleep is him lying at
        # 45° under the lavender BLANKET mound, head fully out,
        # "Zzz" floating upper-right. The blanket is in the video
        # (the mound over his body); the pillow is not — the pillow
        # was my mistake, the blanket is the fix.
        self.assertNotIn("bedG", HTML)
        self.assertIn("blanketG", HTML)
        self.assertNotIn("blanketPhys", HTML)
        self.assertNotIn("pillowG", HTML)
        self.assertIn("zzzG", HTML)
        self.assertIn('name === "lying-down"', HTML)

    def test_pillow_hidden_until_sleep(self):
        # The blanket shows only while he sleeps (it scales in
        # during the second half of lying down); the body parts
        # stay VISIBLE — the upper chest shows above the blanket,
        # only the lower body and legs are covered by it.
        self.assertIn("SLEEP_ROT_Z = Math.PI / 4", HTML)
        self.assertIn("blanketG.visible", HTML)
        self.assertNotIn("pillowG.visible", HTML)
        self.assertNotIn("hideBody", HTML)

    def test_sleep_zzz_cycle(self):
        # Faizan, 2026-12-01 — from his video (b7 f001→f008): the
        # "Zzz" runs on a ~1s cycle — "Zzz" shows, then nothing,
        # then a single small "z", then nothing — not a slow 4s
        # shrink. The sprite sits just above his right ear (his
        # head tilts 45° with his body now, so the ear sits higher
        # and further left).
        self.assertIn("var zph = t % 1;", HTML)
        self.assertIn("zzzSprite.position.set(-0.25, 1.80", HTML)

    def test_sleep_waking_resets_tilt(self):
        # Faizan, 2026-12-01: he wakes by FALLING from the sky
        # UPRIGHT — the 45° sleep tilt, the blanket, and the
        # blanket-holding left hand are all gone the moment he
        # wakes, or he would fall tilted with a hand up and a
        # blanket floating under him.
        self.assertIn('name === "waking"', HTML)
        self.assertIn("headG.rotation.set(0, 0, 0);", HTML)
        self.assertIn("armLG.position.set(PIV.armL[0], PIV.armL[1], PIV.armL[2]);", HTML)
        self.assertIn("armLG.rotation.set(0, 0, 0);", HTML)

    def test_sleep_is_lying_down_not_standing(self):
        # Faizan, 2026-12-01: he was sleeping STANDING UP — wrong.
        # Going to sleep is a real "lying-down" animation (he tilts
        # to 45°, FACE tilting with his body, until he lies under
        # the lavender blanket with his head fully out); waking drops
        # him in from the sky, upright. No bed, no pillow — just
        # the cat lying at 45°, head out, "Zzz" above.
        self.assertIn('name === "lying-down"', HTML)
        self.assertIn("charG.rotation.z = SLEEP_ROT_Z * lie;", HTML)
        # He never sleeps standing (no tilted-back standing pose).
        self.assertNotIn("charG.position.y = -0.30", HTML)
        self.assertNotIn("charG.rotation.x = 0.10", HTML)

    def test_wake_up_appearance_from_the_sky(self):
        # Faizan, 2026-12-01 — from his video, verified in 3 frames
        # each: when they say "wake up Dextor", he does NOT just sit
        # up — he APPEARS by dropping down from the sky. First ~0.3s
        # there is NOTHING (empty sky, f001-f003). Then he appears at
        # the top, small, and FALLS — descending, growing bigger as he
        # comes down. He falls BACK-TO-CAMERA (no face visible during
        # the fall, f006/f008/f012/f014), NO tumbling, NO blue glow, NO
        # beam of light (neither is in any frame). He LANDS
        # back-to-camera, then turns to face forward in ONE frame
        # (f014 back-to-camera, f015 already facing forward), standing
        # upright — NO crouch, NO squash, NO stand-up hold.
        self.assertIn('name === "waking"', HTML)
        self.assertIn("charG.visible = false;", HTML)
        self.assertIn("charG.rotation.y = Math.PI;", HTML)
        self.assertIn("charG.position.set(0, 2.3 * (1 - drop), 0)", HTML)
        self.assertIn("var drop = fp * fp", HTML)
        self.assertNotIn("charG.scale.set(1 + 0.12 * lq, 1 - 0.14 * lq, 1)", HTML)
        self.assertNotIn("charG.rotation.z = SLEEP_ROT_Z * (1 - sitE)", HTML)
        # He must stay VISIBLE the whole wake-up once he appears —
        # never above the top of the frame (no y=3.0 / y=2.5 start).
        self.assertNotIn("charG.position.set(0, 3.0", HTML)
        self.assertNotIn("charG.position.set(0, 2.5 * (1 - drop)", HTML)

    def test_animation_queue_never_overlaps(self):
        # Refined spec: one animation at a time, fully finished
        # before the next starts. Every one-shot goes through the
        # queue; wake-up only stops being "sleeping" in the done
        # callback after its 3.1s, never mid-stretch.
        self.assertIn("function _runAnim", HTML)
        self.assertIn('_runAnim("pop", 800)', HTML)
        self.assertIn('_runAnim("portal-out", 700)', HTML)
        self.assertIn('_runAnim("waving", 1400)', HTML)
        self.assertIn('_runAnim("waking", 3100', HTML)
        self.assertIn('_runAnim("idle-" + name', HTML)
        self.assertIn("classList.remove(\"sleeping\")", HTML)

    def test_lip_sync(self):
        # A dark oval sits exactly over the mouth in his drawing
        # (measured from his image: pixel (556, 606), plane y 1.31)
        # and opens/closes while he speaks. It is a child of the
        # head group, so it moves with the head. Python still
        # tells the page when the voice starts/stops; at rest the
        # oval hides and his own small mouth shows.
        # Faizan, 2026-12-01 — from his videos, verified in 3 frames
        # each: the mouth opens WIDE (a tall dark oval, pink inside)
        # and closes again, in rhythm with his words — about 3 flaps
        # a second (talk1/talk2/talk3), open for a syllable, closed
        # between. The mouth opens to about 8-9% of his height. His
        # head stays ROCK STEADY — no nod, no bob, no tilt. The pink
        # interior is a child of the mouth oval, so it rides the flap.
        self.assertIn("setSpeaking", HTML)
        self.assertIn("mouthOpen", HTML)
        self.assertIn("mouthOpen.scale.y = 0.02 + 0.18 * Math.abs(Math.sin(t * 9.4))", HTML)
        self.assertIn("mouthOpen.visible = false", HTML)
        # The oval is laid over the mouth in his drawing, on the head.
        self.assertIn("headG.add(mouthOpen)", HTML)
        self.assertIn("0, 0.12, 0.02", HTML)
        self.assertIn("mouthPink", HTML)
        self.assertIn("mouthOpen.add(mouthPink)", HTML)
        # No head bob while talking — the head stays steady.
        self.assertNotIn("headG.position.y = PIV.head[1] + 0.02 * Math.abs(Math.sin(t * 9))", HTML)

    def test_talking_gesture_arm_and_hand_as_one(self):
        # Faizan, 2026-12-01 — from his video, verified in 3 frames
        # each: while he talks he moves his HANDS like a HUMAN does —
        # NOT one arm out to one side. BOTH hands come UP in front of
        # his chest and are HELD there as he speaks: the arms lift
        # from the shoulders and swing IN toward the chest (right arm
        # negative, left arm positive), so the hands rise up in front
        # of him, slightly apart, HELD still — the videos hold the
        # pose, they do not bob it. The hand is part of the arm image,
        # so it rides the arm as ONE natural unit — never a separate
        # hand and arm. His head stays ROCK STEADY and his body does
        # NOT lean in. This wins over the dance arms while he speaks.
        self.assertIn("TALKING GESTURE", HTML)
        self.assertIn("armRG.rotation.z = -0.70;", HTML)
        self.assertIn("armLG.rotation.z = 0.70;", HTML)
        self.assertNotIn("headG.rotation.x = 0.05 * Math.sin(t * 3)", HTML)
        self.assertNotIn("bodyG.rotation.x = 0.04;", HTML)
        # 3D (Faizan, 2026-12-01 — from his video): the hands do
        # NOT just swing in the flat plane — they come FORWARD
        # toward the viewer as they rise (rotation.x tilts them
        # out of the plane, position.z brings them closer to the
        # camera), so the gesture has real depth. When he stops
        # talking the arms return to the flat plane.
        self.assertIn("armRG.rotation.x = -0.45;", HTML)
        self.assertIn("armLG.rotation.x = -0.45;", HTML)
        self.assertIn("armRG.position.z = 0.17;", HTML)
        self.assertIn("armLG.position.z = 0.17;", HTML)
        self.assertIn("armRG.rotation.x = 0;", HTML)
        self.assertIn("armRG.position.z = PIV.armR[2];", HTML)

    def test_jump_down_from_icon(self):
        # Faizan, 2026-12-01 — from his video, jump1-dense, verified
        # in 3 frames each: when he is standing on an icon or a
        # window edge, he jumps DOWN from it. The clip starts with
        # him ALREADY mid-air at the top edge — he NEVER rises, never
        # crouches, only falls. His body is tilted diagonally,
        # head-left ~30° from vertical, legs extended straight down,
        # arms tucked at his sides/chest (not flung out). Fast and
        # snappy (~0.5s). No landing is in the video at all — no
        # squash. (The dark ghost/shadow duplicate is UNCONFIRMED —
        # it may be a recording artifact, so it is NOT added.)
        self.assertIn('name === "jump-down"', HTML)
        self.assertIn("function jumpDown() { _runAnim(\"jump-down\", 500); }", HTML)
        self.assertIn("window.jumpDown = jumpDown", HTML)
        self.assertIn("charG.rotation.z = 0.5;", HTML)
        self.assertIn("var drop = p * p;", HTML)
        self.assertIn("charG.position.y = 0.25 * (1 - drop);", HTML)
        self.assertNotIn("charG.scale.set(1 + 0.05 * crouch, 1 - 0.10 * crouch, 1)", HTML)
        self.assertNotIn("charG.position.y = 0.25 * up", HTML)
        self.assertNotIn("charG.scale.set(1 + 0.10 * sq, 1 - 0.12 * sq, 1)", HTML)

    def test_jump_up_onto_button(self):
        # Faizan, 2026-12-01 — from his video, jumpup-dense, verified
        # in 3 frames each: when he is on the ground and a button (or
        # any thing) is clicked, he JUMPS up onto it. NO crouch — he
        # stands straight, then is already airborne. In flight his
        # body is tilted diagonally ~35-45°, head up-right, feet
        # down-left; legs EXTENDED straight (not tucked); arms tucked
        # at his chest/sides (not out). He lands UPRIGHT on top of
        # the thing, normal proportions, arms at his sides — NO
        # squash. Flight ≈0.3s. NOT a teleport. The window travels
        # the arc (Python moves it, 0.3s); this is the BODY motion.
        self.assertIn('name === "jump-up"', HTML)
        self.assertIn("function jumpUp() { _runAnim(\"jump-up\", 300); }", HTML)
        self.assertIn("window.jumpUp = jumpUp", HTML)
        self.assertIn("charG.rotation.z = -0.6 * arc;", HTML)
        self.assertIn("charG.position.y = 0.30 * arc;", HTML)
        self.assertNotIn("charG.position.y = 0.30 * lu", HTML)
        self.assertNotIn("legsG.position.y = PIV.legs[1] - 0.08 * lu", HTML)
        self.assertNotIn("charG.position.y = 0.30 * (1 - ls)", HTML)

    def test_working_on_laptop(self):
        # Faizan, 2026-12-01 — from his video, work2-frames f003-f015,
        # verified in 3 frames each: when he works, he holds a SINGLE
        # dark portrait slab in front of his chest (taller than wide)
        # — both hands grip its sides, arms still (no tapping), his
        # head stays LEVEL (~0°, facing forward), no downward tilt.
        # The viewer sees its dark face. A small dark clip/tab sits
        # at the top centre of the slab (clipboard-style). No
        # horizontal base, no keyboard plane, no glowing screen.
        self.assertIn('name === "idle-work"', HTML)
        self.assertIn("laptopG.visible = true", HTML)
        self.assertIn("new THREE.BoxGeometry(0.35, 0.55, 0.03)", HTML)
        self.assertIn("new THREE.BoxGeometry(0.08, 0.05, 0.04)", HTML)
        self.assertIn("armRG.rotation.z = -0.45 * s", HTML)
        self.assertIn("armLG.rotation.z = 0.45 * s", HTML)
        self.assertIn("headG.rotation.x = 0;", HTML)
        self.assertNotIn("headG.rotation.x = 0.10 * s", HTML)
        self.assertNotIn("Math.sin(p * Math.PI * 6)", HTML)
        self.assertNotIn("new THREE.BoxGeometry(0.55, 0.04, 0.38)", HTML)
        self.assertNotIn("new THREE.BoxGeometry(0.55, 0.38, 0.03)", HTML)

    def test_guide_with_stick_and_shape(self):
        # Faizan, 2026-12-01 — from his video, guide2/v62, verified
        # in 3 frames each: when someone asks "how do I do this
        # thing", he points at it with a STICK and a gold ROUNDED
        # outline appears AROUND the thing — LARGER than the target
        # (~15% wider, ~30% taller), with a clear margin on all
        # sides. A thin gold LINE runs from his raised right hand
        # diagonally to the outline's corner/edge (roughly 1.5-2x
        # his height long). The stick is held in his right hand.
        # guideTo(x, y, w, h) places the shape and the line and
        # plays the guide animation.
        self.assertIn('name === "guide"', HTML)
        self.assertIn("stickG.visible = true", HTML)
        self.assertIn("guideBoxG.visible = true", HTML)
        self.assertIn("guideLineG.visible = true", HTML)
        self.assertIn("armRG.rotation.z = 1.1 * s", HTML)
        self.assertIn("function guideTo(x, y, w, h) {", HTML)
        self.assertIn("guideBoxG.position.set(x, y, 0.1)", HTML)
        self.assertIn("guideBoxG.scale.set(mw, mh, 1)", HTML)
        self.assertIn("var mw = w * 1.15, mh = h * 1.3;", HTML)
        self.assertIn("window.guideTo = guideTo", HTML)

    def test_guide_moves_with_a_trail_not_a_teleport(self):
        # Faizan, 2026-12-01 — from his video, 9f/v62/guide2,
        # verified in 3 frames each: while guiding there is NO
        # trail behind him in ANY frame — the trail was a misread,
        # so trailG is deleted entirely. Arrival is a CUT, not a
        # glide: in 9f he is absent in f021 and fully present with
        # the outline and line in f022 (one frame step); the outline
        # and line vanish while he moves between targets. Python
        # moves the window to beside the thing instantly (one move,
        # no glide, no thread).
        self.assertNotIn("trailG", HTML)
        self.assertNotIn("trailDots", HTML)
        self.assertIn("def _guide_to", JARVIS)
        gi = JARVIS.index("def _guide_to")
        gblock = JARVIS[gi:gi + 2500]
        self.assertIn("cat.move(x1, y1)", gblock)
        self.assertNotIn("time.sleep(0.6 / steps)", gblock)
        self.assertNotIn("_glide", gblock)

    def test_coffee_elements_present(self):
        # Faizan, 2026-12-01 — from his video, verified in 3 frames
        # (f021/f025/f028): the cup is plain GREY, NO gold band, NO
        # steam — neither is in any video frame. The cup stays
        # UPRIGHT the whole time (counter-rotated against the arm).
        self.assertIn("coffeeG", HTML)
        self.assertIn("color: 0x9a9a9a", HTML)
        self.assertNotIn("steam", HTML)
        self.assertNotIn("steamPuffs", HTML)
        self.assertIn("coffeeG.rotation.z = 2.4 * s", HTML)

    def test_all_idle_animations_present(self):
        for name in b30.IDLE_ANIMATIONS:
            # Wave is its own one-shot ("waving"), not "idle-wave" —
            # playIdle("wave") calls wave() directly.
            if name == "wave":
                self.assertIn("waving", HTML, name)
            else:
                self.assertIn("idle-" + name, HTML, name)
            self.assertIn("playIdle", HTML)

    def test_js_idle_durations_match_python(self):
        m = re.search(r"(?:const|var) IDLE_DUR = \{([^}]*)\}", HTML)
        self.assertIsNotNone(m)
        js = dict((k.strip(), int(v))
                  for k, v in (p.split(":") for p in m.group(1).split(",")))
        for name, secs in b30.IDLE_DURATIONS.items():
            self.assertEqual(js[name], secs * 1000 + 100, name)


class TestBuild30ImageCharacter(unittest.TestCase):
    """Faizan, 2026-12-01: he made a character image himself and
    said "use this character". So the character is HIS PNG — white
    cat, round black sunglasses, fluffy cheeks, BLACK shirt saying
    "dox", tail on the right — used EXACTLY as he made it. No brown
    shirt, no black hat, no tail removal: those were the old
    decisions for the old 3D model, and Faizan must be asked before
    any of them is changed on THIS image. And (Faizan, voice call,
    2026-12-01) a flat picture wiggling as a whole is NOT
    animation: the image is cut into SIX separate articulated
    parts — head, body, left arm, right arm, legs, tail — each
    moving on its own pivot, never the whole character shaking.
    The bed, blanket, coffee cup, sparkles and Zzz still work
    around it, and the JS API is unchanged."""

    def test_three_engine_bundled_locally(self):
        # The 3D engine is a local file in the exe, not a CDN link
        # the cat window depends on at runtime.
        self.assertTrue((ROOT / "three.min.js").exists())
        self.assertIn('<script src="three.min.js"></script>', HTML)
        self.assertNotIn("cdn.jsdelivr", HTML)
        self.assertNotIn("unpkg.com", HTML)

    def test_character_is_faizans_image(self):
        # His PNG, cut into six articulated parts. PIXEL LOOK
        # (Faizan, 2026-12-01): the parts are cut from a pixelized
        # copy of his image (downscaled to 72x92, upscaled with
        # nearest-neighbour to 576x736) — chunky square pixels, like
        # the old 2D character. The original stays untouched as
        # dextor-character.png. Each part is a full-size plane with
        # only that part's pixels opaque, in a pivot group at its
        # joint — so the parts align perfectly and each rotates
        # around its own joint. The plane is 2.3 tall (the same
        # height as the old 3D model, so he is the same size on
        # screen) and as wide as the image's aspect ratio.
        # MeshBasicMaterial shows his exact colours, unshaded.
        self.assertTrue((ROOT / "dextor-character.png").exists())
        self.assertTrue((ROOT / "dextor-character-pixel.png").exists())
        for part in ("head", "body", "armL", "armR", "legs", "tail"):
            self.assertTrue((ROOT / ("dextor-part-%s.png" % part)).exists())
            self.assertIn('makePart("dextor-part-%s.png"' % part, HTML)
        self.assertIn("TextureLoader", HTML)
        self.assertIn("charG", HTML)
        self.assertIn("CHAR_H = 2.3", HTML)

    def test_arm_includes_black_sleeve_to_shoulder(self):
        # Faizan, 2026-12-01: the arm is NOT just the white part.
        # Above the white hand there is a BLACK sleeve (part of the
        # arm) up to the shoulders. The arm part must contain BOTH
        # the black sleeve (upper arm, y ~385-490) and the white
        # hand (lower arm, y ~490-590) — so when the arm moves, the
        # whole arm moves, not just the white hand. The body part
        # must NOT contain the sleeve (it moves with the arm).
        from PIL import Image
        import numpy as np
        for part in ("armL", "armR"):
            a = np.array(Image.open(ROOT / ("dextor-part-%s.png" % part)).convert("RGBA"))
            opaque = a[:, :, 3] > 0
            black = opaque & (a[:, :, 0] < 60) & (a[:, :, 1] < 60) & (a[:, :, 2] < 60)
            white = opaque & (a[:, :, 0] > 200) & (a[:, :, 1] > 200) & (a[:, :, 2] > 200)
            # Black sleeve in the upper arm region (y 385-490).
            self.assertTrue(black[385:490, :].any(), part + " has no black sleeve")
            # White hand in the lower arm region (y 490-590).
            self.assertTrue(white[490:590, :].any(), part + " has no white hand")
            # The sleeve reaches up to the shoulder (y ~385-400).
            self.assertTrue(black[385:410, :].any(), part + " sleeve does not reach the shoulder")
        self.assertIn("CHAR_H * (576 / 736)", HTML)
        # BUILD 48: the part material gained alphaTest: 0.5
        # (glow/fringe removal — partial-alpha edge pixels are
        # discarded instead of blending into a halo). The map +
        # transparent character material itself is unchanged.
        self.assertIn("MeshBasicMaterial({ map: partTexture(src),",
                      HTML)
        self.assertIn("transparent: true,", HTML)
        self.assertIn("alphaTest: 0.5 })", HTML)
        # The old built 3D model is gone — no shaped body, head,
        # arms, legs, ears, glasses or mouth meshes. (Word
        # boundaries: "earR" also hides inside "clearRect".)
        for part in ("legL", "legR", "earL", "earR", "glassesG",
                     "hatG", "mouthClosed"):
            self.assertIsNone(re.search(r"\b" + part + r"\b", HTML), part)
        # But the layered parts ARE there, with their own pivots.
        for group in ("headG", "bodyG", "armLG", "armRG", "legsG", "tailG"):
            self.assertIn(group, HTML, group)
        self.assertIn("var PIV = {", HTML)

    def test_character_used_as_is(self):
        # Used exactly as he made it: BLACK shirt, NO hat, tail
        # in the picture. The old brown shirt and black hat are
        # gone — ask him before changing any of these.
        self.assertNotIn("0x8b5a2b", HTML)  # the old brown shirt
        self.assertNotIn("hatG", HTML)       # the old black hat
        self.assertNotIn("hatDome", HTML)
        self.assertIn("dextor-part-head.png", HTML)

    def test_wave_uses_right_arm_from_shoulder(self):
        # Faizan, 2026-12-01: the wave was wrong — a flat picture
        # wiggling. Now the RIGHT arm lifts and rotates from its
        # SHOULDER, the hand waves side to side, and the body stays
        # still. The whole picture never rotates for a wave. The
        # lift is only to shoulder height (~0.9 rad, about 50°) —
        # exactly like the video, NOT overhead (2.0 rad). And wave
        # is in the random idle pool because the cat waves in the
        # videos too.
        self.assertIn('name === "waving"', HTML)
        self.assertIn("armRG.rotation.z = (0.9 + 0.25 * Math.sin(p * Math.PI * 4)) * s", HTML)
        self.assertNotIn("armRG.rotation.z = (2.0 + 0.35 * Math.sin(p * Math.PI * 4)) * s", HTML)
        self.assertNotIn("charG.rotation.z = 0.15 * Math.sin(p * Math.PI * 4)", HTML)
        self.assertIn("wave", b30.IDLE_ANIMATIONS)
        self.assertIn('name === "wave"', HTML)

    def test_coffee_arm_lifts_cup_to_mouth(self):
        # The cup is held in the RIGHT hand (a child of the right
        # arm group), and the arm lifts it up toward the mouth while
        # the head stays UPRIGHT with the sunglasses level — NO
        # chin-up/backward tilt while drinking (Faizan, 2026-12-01 —
        # from his video, f023/f024/f025). The LEFT arm lifts HIGH
        # beside the head, the left paw coming to the cheek/face as
        # the cup rises to the mouth (f016/f018/f019/f020). The cup
        # travels with the arm — it is not floating at a fixed spot.
        # And the cup is COUNTER-ROTATED (+2.4 * s against the arm's
        # -2.4 * s) so it stays UPRIGHT — it never flips upside down.
        self.assertIn("armRG.add(coffeeG)", HTML)
        self.assertIn("armRG.rotation.z = -2.4 * s", HTML)
        self.assertIn("armLG.rotation.z = 1.6 * s", HTML)
        self.assertIn("armLG.rotation.x = -0.5 * s", HTML)
        self.assertNotIn("headG.rotation.x = -0.15 * s", HTML)
        self.assertIn("coffeeG.rotation.z = 2.4 * s", HTML)

    def test_clean_paw_uses_left_arm(self):
        # Faizan, 2026-12-01 — from his video, verified in 3 frames
        # each in TWO videos (sleep2-hires f088/f090/f092 and
        # random-frames f020/f021/f022): the LEFT arm lifts its paw
        # to the face/cheek-ear area, the head tilts slightly toward
        # it, and in the random video he turns to full PROFILE
        # (head/body sideways). The paw goes to the cheek/ear, NOT
        # over the mouth. ~0.8s — a quick lift, hold, lower. The
        # old code used the RIGHT arm (armRG -1.8) for 5s — wrong
        # arm, wrong duration.
        self.assertIn('name === "idle-clean"', HTML)
        self.assertIn("armLG.rotation.z = 1.8 * s", HTML)
        self.assertIn("headG.rotation.z = -0.12 * s", HTML)
        self.assertIn("charG.rotation.y = 0.8 * s", HTML)
        self.assertNotIn("armRG.rotation.z = -1.8 * s", HTML)
        self.assertIn('"clean": 1,', open("jarvis_build30.py").read())
        self.assertIn("clean: 1100", HTML)

    def test_sit_down_and_get_up(self):
        # Faizan, 2026-12-01 — from his video: he sits CROSS-LEGGED
        # on the ground (legs folded flat in front, arms resting on
        # his legs, tail to the side) and STAYS sitting. NO get-up —
        # the video shows him only sitting, not getting up. His
        # upper body stays UPRIGHT and the same size — NO squash,
        # NO extra lowering of the head or torso; only the legs
        # fold, so he sits down onto them. Strict rule: exactly
        # what the video shows, nothing added.
        self.assertIn('name === "idle-sit"', HTML)
        self.assertIn("charG.position.y = -0.45 * sd", HTML)
        self.assertIn("legsG.scale.set(1 + 0.35 * sd, 1 - 0.35 * sd, 1)", HTML)
        # Legs CROSSED (Faizan, 2026-12-01): the character does 3D
        # animations too, so while sitting the legs are crossed —
        # turned sideways and tilted forward in 3D, not just
        # spread flat. Hands ON his knees (3D: arms tilted
        # forward onto the knees).
        self.assertIn("legsG.rotation.y = 0.35 * sd", HTML)
        self.assertIn("legsG.rotation.x = -0.20 * sd", HTML)
        self.assertIn("armLG.rotation.x = -0.40 * sd", HTML)
        self.assertIn("armRG.rotation.x = -0.40 * sd", HTML)
        self.assertIn("legsG.rotation.y = 0.35;", HTML)
        self.assertIn("armLG.rotation.x = -0.40;", HTML)
        self.assertNotIn("legsG.scale.set(1 + 0.35 * (1 - up)", HTML)
        self.assertIn("state.sitting = true", HTML)
        self.assertIn("} else if (state.sitting) {", HTML)
        # No body squash in the sit — the torso and head keep their
        # size and height; only the legs fold.
        self.assertNotIn("bodyG.scale.set(1 + 0.05 * sd, 1 - 0.12 * sd, 1)", HTML)
        self.assertNotIn("bodyG.scale.set(1.05, 0.88", HTML)
        self.assertNotIn("headG.position.y = PIV.head[1] - 0.15 * sd", HTML)

    def test_emotions_change_face_and_posture(self):
        # Happy/sad/angry/sleepy/proud change the face (mouth shape)
        # and the posture (head tilt, body lean), not just a bob.
        for mouth in ("mouthSmile", "mouthFrown", "mouthFlat", "mouthO"):
            self.assertIn(mouth, HTML, mouth)
        self.assertIn('state.mood === "angry"', HTML)
        self.assertIn("headG.rotation.x = 0.15", HTML)   # angry, head forward
        self.assertIn("headG.rotation.x = 0.20", HTML)   # sad, head drooped
        self.assertIn("headG.rotation.x = -0.08", HTML)  # happy, head up

    def test_camera_frames_the_whole_cat(self):
        # Faizan, 2026-12-01: keep the approved character size.
        # The camera aims at the centre of the picture (feet at 0,
        # head top at ~2.3) so he sits fully inside the frame —
        # without moving the camera back or changing the field of
        # view, either of which would shrink him.
        self.assertIn("camera.lookAt(0, 1.15, 0)", HTML)
        self.assertIn("Math.sin(_rad) * 6.4", HTML)
        self.assertIn("PerspectiveCamera(35,", HTML)

    def test_always_on_life_is_gentle(self):
        # Breathing is the CHEST only (body scale pulse); the tail
        # swings BIG with the dance groove (~40-45°); the head tilts
        # with the slow sway. Never the whole picture shaking, never
        # a hop up, never arms pumping.
        self.assertIn("bodyG.scale.set(1 + 0.01 * Math.sin(t * 2.4)", HTML)
        self.assertIn("tailG.rotation.z = 0.7 * Math.sin(t * 2.5 + 0.5)", HTML)
        self.assertNotIn("cat.rotation", HTML)

    def test_idle_sway_from_faizans_video(self):
        # Faizan, 2026-12-01 — from his video, verified in 3 frames
        # each: he does NOT just lean in one place — he DANCES. But
        # first he stands STILL for ~1.1s (idle1 f002/f004 still,
        # first lean at f006 ~1.3s), then the groove starts. His feet
        # stay PLANTED — no hop up, no leg bounce (f013/f015/f017/
        # f018/f019). His arms stay GLUED to his sides — no pumping.
        # His head tilts WITH the slow sway (groove rate, same
        # direction as the body lean). The tail swings BIG (~40-45°).
        # The dance is OFF while he speaks. This is the always-on
        # idle life (so he dances whenever awake and idle), not a
        # one-shot.
        self.assertIn("IDLE DANCE", HTML)
        self.assertIn("var groove = Math.sin(t * 2.5)", HTML)
        self.assertIn("grooveAmp", HTML)
        # BUILD 38 — the lean moved from bodyG to charG so the
        # arms stay attached (Faizan, 2026-12-04: arms must not
        # separate from the body). The lean angle is unchanged;
        # the whole character leans as one unified body now.
        self.assertIn("charG.rotation.z = 0.08 * groove * grooveAmp", HTML)
        self.assertIn("bodyG.rotation.z = 0;", HTML)
        self.assertIn("headG.rotation.z = 0.04 * groove * grooveAmp", HTML)
        self.assertIn("tailG.rotation.z = 0.7 * Math.sin(t * 2.5 + 0.5) * grooveAmp", HTML)
        self.assertIn("if (!state.speaking && !state.anim)", HTML)
        self.assertNotIn("var beat = Math.sin(t * 5.0)", HTML)
        self.assertNotIn("charG.position.set(0, 0.05 * Math.abs(beat), 0)", HTML)
        self.assertNotIn("armLG.rotation.z = -0.12 * beat", HTML)

    def test_effects_present(self):
        # Portal on teleport (a filled purple disc of concentric
        # rings he sinks into, and the portal above his head when he
        # arrives), "Zzz" while sleeping, a little bounce when he is
        # happy (on the body and head, not the whole picture). The
        # portal breaks apart into scattered sparkle dots when it
        # ends (dd video f020, verified) — portalSparkles. NO steam
        # from the coffee cup — the videos show no steam (verified
        # in 3 frames, Faizan 2026-12-01).
        self.assertIn("portalG", HTML)
        self.assertIn("portalRings", HTML)
        self.assertIn("portalOut", HTML)
        self.assertIn("portalSparkles", HTML)
        self.assertNotIn("sparkleMeshes", HTML)
        self.assertIn("zzzG", HTML)
        self.assertNotIn("steamPuffs", HTML)
        self.assertIn("bodyG.position.y = PIV.body[1] + Math.abs(Math.sin(t * 6))", HTML)

    def test_portal_teleport(self):
        # Faizan, 2026-12-01 — from his videos, each verified in 3
        # frames: he appears on a PURPLE PORTAL (a filled disc of
        # concentric purple rings) and uses the same portal to
        # disappear and to go from one place to another. ARRIVE (7f
        # video, f010/g010): he is ALREADY standing at the new
        # place, the portal above his head, BOTH ARMS RAISED UP, and
        # the portal shrinks and fades. There is NO rise from below
        # in either portal video — the earlier pop rise was a
        # misread. DISAPPEAR (dd video, f012-f020): he stands ON the
        # portal (under his feet) with BOTH ARMS RAISED UP
        # (shoulder/head height, ~1.1 rad), then sinks down into it
        # until only his head shows, then gone; his arms lower to
        # the rim during the first half of the sink, and the portal
        # breaks apart into scattered sparkle dots (f020).
        self.assertIn("new THREE.RingGeometry", HTML)
        self.assertIn("new THREE.CircleGeometry", HTML)
        self.assertIn("0x9b30ff", HTML)
        self.assertNotIn("charG.position.y = -2.3 * (1 - rise)", HTML)
        self.assertIn("charG.position.y = -2.3 * sink", HTML)
        self.assertIn("window.portalOut = portalOut", HTML)
        self.assertIn('name === "portal-out"', HTML)
        self.assertIn("portalG.position.y = 1.9", HTML)
        self.assertIn("portalG.position.y = 0.02", HTML)
        self.assertIn("armLG.rotation.z = -1.1 * (1 - armDown)", HTML)
        self.assertIn("armRG.rotation.z = 1.1 * (1 - armDown)", HTML)
        self.assertIn("portalSparkles", HTML)
        self.assertIn("sparkleDots", HTML)

    def test_all_thirteen_animations_present(self):
        # sleep, wake-up, breathing, sit, clean paw, teleport, wave,
        # coffee, work, guide, talking — only the things the video
        # cat actually does (look/yawn/stretch/blink appear in no
        # video frame, so they are not here).
        for key in ("setSleep", "waking", "charG.scale",
                    "idle-sit", "idle-clean",
                    "idle-work", "idle-coffee", "guide",
                    "pop", "waving", "setSpeaking"):
            self.assertIn(key, HTML, key)

    def test_pose_param_for_previews(self):
        # ?pose= picks a pose so the character can be shown and
        # checked frame by frame before any upload.
        self.assertIn('get("pose")', HTML)
        for pose in ("sleep", "wake", "coffee", "talk", "wave",
                     "happy", "sit", "idle"):
            self.assertIn('pose === "%s"' % pose, HTML, pose)

    def test_builders_include_three_engine(self):
        for name in ("appveyor.yml", "build.bat",
                     ".github/workflows/build-exe.yml"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn("three.min.js", text, name)
            self.assertIn("dextor-cat.html", text, name)
            # The six articulated part textures.
            for part in ("head", "body", "armL", "armR", "legs", "tail"):
                self.assertIn("dextor-part-%s.png" % part, text, name)


class TestBuild30MiniBox(unittest.TestCase):
    """The BUILD 28 edit of dextor-mini.html deleted the $ helper
    and the speak() declaration, which broke the SEND button and
    the voice in the BUILD 29 exe. These tests pin them back."""

    def test_mini_box_helper_and_speak_intact(self):
        mini = (ROOT / "dextor-mini.html").read_text(encoding="utf-8")
        self.assertIn("const $ = id => document.getElementById(id);",
                      mini)
        self.assertIn("function speak(text) {", mini)
        self.assertIn("speechSynthesis.speak(u);", mini)

    def test_mini_box_reports_speech_for_lip_sync(self):
        mini = (ROOT / "dextor-mini.html").read_text(encoding="utf-8")
        self.assertIn("speaking_started", mini)
        self.assertIn("speaking_ended", mini)
        self.assertIn("u.onstart", mini)
        self.assertIn("u.onend", mini)


class TestBuild30BestFriend(unittest.TestCase):
    """Faizan, voice call 2026-11-30: Dextor must ACT like a real
    best friend, not just say polite AI words — casual, warm,
    jokes, light teasing, celebrates wins, cheers him up, nags
    fondly about pending tasks, remembers likes/dislikes, asks
    how his day was, greets him on open. Hard limits: never mean,
    never insulting, never sensitive, never sends anything; stop
    the joke at once + apologise when he says stop / sounds upset
    / says sorry. 'Serious mode' = plain professional until
    'friendly mode'. Still 'Sir', still short, still his language."""

    def test_system_prompt_has_best_friend_rule(self):
        self.assertIn("BUILD 30: BEST-FRIEND SPEAKING", BACKEND)
        for word in ("best friend", "teasing", "celebrates his wins",
                     "cheers him up", "comforts him when something fails",
                     "nags him fondly", "yaar, woh kaam abhi tak nahi kiya?",
                     "never mean", "never insulting",
                     "never actually sends anything to anyone",
                     "apologise sincerely", "serious mode",
                     "friendly mode", "Still call him 'Sir'",
                     "1–3 short sentences"):
            self.assertIn(word, BACKEND, word)

    def test_system_prompt_keeps_short_and_same_language(self):
        self.assertIn("keep replies short and natural by default",
                      BACKEND)
        self.assertIn("Reply in the same language the user used",
                      BACKEND)

    def test_fast_prompt_is_best_friend_too(self):
        # Fast chat is the default path for short messages — the
        # friendliness must live there as well, not only in the
        # full prompt.
        self.assertIn("best-friend", B21)
        self.assertIn("Serious mode", B21)
        self.assertIn("1-3 short sentences", B21)

    def test_serious_mode_reaches_the_brain(self):
        # The mode is a saved preference; both brain paths must
        # inject it, or serious mode would only work sometimes.
        self.assertIn("Serious mode is ON", BACKEND)
        self.assertIn("Serious mode: plain and professional", BACKEND)

    def test_friend_lines_short_and_sir(self):
        # Every proactive friend line is short (1-3 sentences)
        # and still calls him Sir.
        lines = []
        for bucket in b30.FRIENDLY_GREETINGS.values():
            lines.extend(bucket)
        lines.extend(b30.FRIENDLY_IDLE_LINES)
        lines.extend(b30.FRIENDLY_MISSED_YOU_LINES)
        lines.extend(b30.FRIENDLY_ENCOURAGEMENT_LINES)
        lines.extend(b30.SERIOUS_MODE_LINES)
        lines.extend(b30.FRIENDLY_MODE_LINES)
        lines.extend(b30.APOLOGY_LINES)
        for line in lines:
            self.assertIn("Sir", line, line)
            sentences = [s for s in re.split(r"[.!?]+", line) if s.strip()]
            self.assertLessEqual(len(sentences), 3, line)
        for line in b30.FRIENDLY_NAG_LINES:
            filled = line.format(tasks="2 tasks")
            self.assertIn("Sir", filled, filled)
            self.assertIn("2 tasks", filled)

    def test_greeting_for_hour(self):
        rng = random.Random(0)
        self.assertIn(b30.greeting_for_hour(8, rng=rng),
                      b30.FRIENDLY_GREETINGS["morning"])
        self.assertIn(b30.greeting_for_hour(14, rng=rng),
                      b30.FRIENDLY_GREETINGS["afternoon"])
        self.assertIn(b30.greeting_for_hour(19, rng=rng),
                      b30.FRIENDLY_GREETINGS["evening"])
        self.assertIn(b30.greeting_for_hour(23, rng=rng),
                      b30.FRIENDLY_GREETINGS["night"])
        self.assertIn(b30.greeting_for_hour(2, rng=rng),
                      b30.FRIENDLY_GREETINGS["night"])

    def test_last_turn_gap_hours(self):
        from datetime import datetime, timedelta
        now = datetime(2026, 11, 30, 22, 30)
        turns = [{"role": "user", "text": "hi",
                  "at": "2026-11-30T14:00"}]
        self.assertAlmostEqual(b30.last_turn_gap_hours(turns, now), 8.5)
        self.assertIsNone(b30.last_turn_gap_hours([]))
        self.assertIsNone(b30.last_turn_gap_hours(
            [{"role": "user", "text": "hi", "at": "not a date"}]))

    def test_mode_commands(self):
        for text in ("serious mode", "Serious mode please",
                     "be serious", "serious ho jao"):
            self.assertTrue(b30.is_serious_mode_command(text), text)
        for text in ("friendly mode", "normal mode", "be friendly"):
            self.assertTrue(b30.is_friendly_mode_command(text), text)
        # A mode word inside a task is NOT a mode switch.
        self.assertFalse(b30.is_serious_mode_command(
            "serious mode, open the file"))
        self.assertFalse(b30.is_friendly_mode_command(
            "friendly mode and open the stream"))
        self.assertFalse(b30.is_serious_mode_command("open the file"))

    def test_stop_joke_command(self):
        for text in ("stop", "sorry", "sorry Sir", "bas karo",
                     "mazak band karo", "not funny", "naraz hoon"):
            self.assertTrue(b30.is_stop_joke_command(text), text)
        # "Sorry, open the file" is a task with an apology
        # attached — it must NOT stop the joke path, or the task
        # would never run.
        self.assertFalse(b30.is_stop_joke_command(
            "sorry, open the file"))
        self.assertFalse(b30.is_stop_joke_command("stop the music"))
        self.assertFalse(b30.is_stop_joke_command(
            "sorry about that, I meant the other folder, please open it"))

    def test_wiring(self):
        # The mode gates run before the sleep gate, so they work
        # even while he is asleep; the greeting, idle line,
        # encouragement and nag are all wired in.
        self.assertLess(JARVIS.index("is_serious_mode_command"),
                        JARVIS.index("BUILD 30: sleep"))
        for word in ("is_friendly_mode_command", "is_stop_joke_command",
                     "_set_friend_mode", "_greet_friend",
                     "friendly_idle_line", "friendly_encouragement",
                     "nag_line", "missed_you_line",
                     "greeting_for_hour"):
            self.assertIn(word, JARVIS, word)
        self.assertIn("how was your day", MINI)


class TestBuild30SmallAndSettled(unittest.TestCase):
    def test_cat_stays_small(self):
        # Refined spec: the cat stays SMALL, about a quarter of
        # screen height. The bed fits in the same small window —
        # no window size change.
        import jarvis_build28 as b28
        self.assertLessEqual(max(b28.MOOD_SIZE.values()), 210)
        self.assertIn("width=180, height=180", JARVIS)

    def test_wake_settle_longer_than_wake_animation(self):
        self.assertGreater(b30.WAKE_SETTLE_SECONDS,
                           b30.WAKE_ANIMATION_SECONDS)

    def test_wake_settle_used_in_jarvis(self):
        self.assertIn("api._woke_at = 0", JARVIS)
        self.assertIn("self._woke_at = time.time()", JARVIS)
        self.assertIn("WAKE_SETTLE_SECONDS", JARVIS)

    def test_lip_sync_wired_in_jarvis(self):
        self.assertIn("def speaking_started", JARVIS)
        self.assertIn("def speaking_ended", JARVIS)
        self.assertIn('evaluate_js("setSpeaking(true)")', JARVIS)
        self.assertIn('evaluate_js("setSpeaking(false)")', JARVIS)


class TestBuild30Builders(unittest.TestCase):
    def test_builders_include_b30(self):
        for name in ("appveyor.yml", "build.bat",
                     ".github/workflows/build-exe.yml"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn('--add-data "jarvis_build30.py;."', text, name)
            self.assertIn("--hidden-import jarvis_build30", text, name)


if __name__ == "__main__":
    unittest.main()
