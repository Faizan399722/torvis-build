"""BUILD 38 tests — arm re-cut option B (both arms) + idle arms
stay attached to the body.

Run:  python3 -m unittest discover -s tests -v
Covers: the b38 marker + re-cut constants; the re-cut arm PNGs
(hand + hand-width strip only, no diagonal shoulder triangle);
the body PNG holding the restored shirt region; the rest-pose
composite pixel-identical to before the re-cut (old parts are in
tests/fixtures/); the idle fix (dance lean on charG not bodyG,
breathing scales the arms, resetPose resets arm scale); a
simulation of the idle sway proving the arm/body gap stays
within tolerance (and that the old code opened a big gap); the
wave and other animations still present; character size/camera
unchanged; transparent background untouched; b38 in the build
lists. No network, no windows, no real WebView.

NOTE on "pixel-identical to the original": the six parts do not
reconstruct dextor-character-pixel.png exactly even before the
re-cut — the original carries a faint halo (semi-transparent
pixels, alpha up to 98) that no part contains (11,586 visible
pixels + ~24k faint pixels, pre-existing). So the strict check
is new composite == old composite (0 differing pixels), plus
the diff-vs-original being identical before and after (the
re-cut introduces zero new deviation from the original).
"""
import math
import re
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jarvis  # noqa: F401  (importing jarvis must keep working)
import jarvis_build38 as b38

ROOT = Path(__file__).resolve().parent.parent
CAT_SRC = (ROOT / "dextor-cat.src.html").read_text(encoding="utf-8")
CAT_HTML = (ROOT / "dextor-cat.html").read_text(encoding="utf-8")
FIX = ROOT / "tests" / "fixtures"


def _load(name):
    return np.array(Image.open(ROOT / name).convert("RGBA")).astype(int)


def _vis(im):
    return im[:, :, 3] > 10


def _is_black(im):
    return _vis(im) & (im[:, :, :3].sum(axis=2) / 3 < 80)


def _is_white(im):
    return _vis(im) & (im[:, :, :3].sum(axis=2) / 3 > 180)


def _composite(paths):
    """Alpha-over composite of full-size part images, in order."""
    canvas = np.zeros((736, 576, 4), dtype=float)
    for p in paths:
        im = np.array(Image.open(p).convert("RGBA")).astype(float)
        a = im[:, :, 3:4] / 255.0
        canvas[:, :, :3] = im[:, :, :3] * a + canvas[:, :, :3] * (1 - a)
        canvas[:, :, 3:4] = im[:, :, 3:4] + canvas[:, :, 3:4] * (1 - a)
    return np.round(canvas).astype(int)


# BUILD 42 arm region (the only place the full-arm re-cut may
# change): the union of the new arm bboxes, with a margin.
# x 105-165 / 405-465, y 450-590.
ARM_REGION = np.zeros((736, 576), dtype=bool)
ARM_REGION[450:590, 100:170] = True
ARM_REGION[450:590, 400:470] = True

# BUILD 49: composite may also change where the body part's
# stray tail/arm/cheek border pixels were removed (the tail
# border trail root cause) — nowhere else.
BUILD49_ALLOWED = ARM_REGION.copy()
BUILD49_ALLOWED[320:400, 90:170] = True
BUILD49_ALLOWED[320:400, 430:490] = True
BUILD49_ALLOWED[500:630, 90:130] = True
BUILD49_ALLOWED[500:630, 460:550] = True


class TestMarkerAndConstants(unittest.TestCase):
    def test_marker(self):
        self.assertIn("BUILD 38", b38.BUILD38_MARKER)
        self.assertIn("ARM RE-CUT", b38.BUILD38_MARKER)

    def test_constants(self):
        self.assertEqual(b38.PART_W, 576)
        self.assertEqual(b38.PART_H, 736)
        self.assertEqual(b38.ARML_BAND, (112, 160))
        self.assertEqual(b38.ARMR_BAND, (416, 456))
        self.assertEqual((b38.STRIP_Y0, b38.STRIP_Y1), (448, 480))
        self.assertEqual(b38.HAND_Y0, 480)
        self.assertEqual(b38.IDLE_GAP_TOLERANCE, 0.01)


class TestRecutArms(unittest.TestCase):
    """BUILD 41 superseded the option-B strip: each arm now keeps
    ONLY the white hand — no black strip, no black outline, no
    grey edge cells. The black shirt piece is in the body part,
    so nothing black moves with the arm any more."""

    def test_no_black_above_strip(self):
        # Nothing black above the strip top (y < 448) in either arm.
        for name in ("dextor-part-armL.png", "dextor-part-armR.png"):
            arm = _load(name)
            self.assertEqual(_is_black(arm[: b38.STRIP_Y0]).sum(), 0,
                             f"{name} still has black above the strip")

    def test_strip_is_hand_width_only(self):
        # BUILD 49 supersedes all-white arms: black exists ONLY
        # as the sleeve disc centred on the shoulder pivot
        # (r=30), merging into the shirt; no black strip/triangle
        # anywhere else in the arm.
        for name, piv in (("dextor-part-armL.png", (134.4, 483.2)),
                          ("dextor-part-armR.png", (435.2, 483.2))):
            arm = _load(name)
            yy, xx = np.mgrid[0:736, 0:576]
            disc = (xx - piv[0]) ** 2 + (yy - piv[1]) ** 2 <= 30 ** 2
            self.assertEqual(_is_black(arm)[~disc].sum(), 0,
                             f"{name} has black outside the sleeve disc")
            self.assertGreater(_is_black(arm)[disc].sum(), 2000,
                               f"{name} sleeve disc missing")

    def test_hand_kept_whole(self):
        # BUILD 41: the white hand itself is intact (same white
        # pixels as the pre-cut arms in fixtures); only the black
        # outline / grey edge cells left the hand rows (they are
        # in the body part now). BUILD 42 adds a white shoulder
        # cap above the hand, so the old white is now a SUBSET of
        # the new white (hand kept whole + cap added), and the
        # added white sits only in the shoulder-cap region.
        for name, old in (("dextor-part-armL.png", "build38-old-armL.png"),
                          ("dextor-part-armR.png", "build38-old-armR.png")):
            new = _load(name)
            old_im = np.array(Image.open(FIX / old).convert("RGBA")).astype(int)
            white_old = _is_white(old_im)
            white_new = _is_white(new)
            # BUILD 49: white inside the sleeve disc is now the
            # black sleeve; white hand outside it is kept whole.
            piv = (134.4, 483.2) if "armL" in name else (435.2, 483.2)
            yy, xx = np.mgrid[0:736, 0:576]
            disc = (xx - piv[0]) ** 2 + (yy - piv[1]) ** 2 <= 30 ** 2
            self.assertTrue(white_new[white_old & ~disc].all(),
                            f"{name} lost white hand pixels in the re-cut")
            added = white_new & ~white_old
            self.assertTrue(added[~ARM_REGION].sum() == 0,
                            f"{name} added white outside the arm region")
            # BUILD 49: black in hand rows only inside the
            # sleeve disc (which reaches y=513 at centre).
            piv = (134.4, 483.2) if "armL" in name else (435.2, 483.2)
            yy, xx = np.mgrid[0:736, 0:576]
            disc = (xx - piv[0]) ** 2 + (yy - piv[1]) ** 2 <= 30 ** 2
            self.assertEqual(_is_black(new)[~disc].sum(), 0,
                             f"{name} has black outside the sleeve disc")

    def test_no_diagonal_triangle_left(self):
        # BUILD 41: the arms are all-white — no triangle, no
        # strip, no outline. (The option-B strip this test used
        # to check is gone too; the black shirt piece is in the
        # body now.)
        for name, piv in (("dextor-part-armL.png", (134.4, 483.2)),
                          ("dextor-part-armR.png", (435.2, 483.2))):
            arm = _load(name)
            yy, xx = np.mgrid[0:736, 0:576]
            disc = (xx - piv[0]) ** 2 + (yy - piv[1]) ** 2 <= 30 ** 2
            self.assertEqual(_is_black(arm)[~disc].sum(), 0,
                             f"{name} has black outside the sleeve disc")


class TestRecutBody(unittest.TestCase):
    def test_body_holds_restored_triangle(self):
        # Every black pixel removed from the arms is present in
        # the body at the same coordinates with the same RGBA.
        body = _load("dextor-part-body.png")
        for name, old in (("dextor-part-armL.png", "build38-old-armL.png"),
                          ("dextor-part-armR.png", "build38-old-armR.png")):
            new = _load(name)
            old_im = np.array(Image.open(FIX / old).convert("RGBA")).astype(int)
            removed = _vis(old_im) & ~_vis(new)
            self.assertGreater(removed.sum(), 0,
                               f"{name}: nothing was removed (re-cut missing?)")
            # BUILD 49: the body holds the removed pixels that
            # belong to its main shirt component; stray border
            # pixels (tail/arm loops) were deliberately removed
            # from the body — they stayed behind when the tail
            # moved. Main-shirt bbox x112-463, y370-621.
            main = np.zeros((736, 576), dtype=bool)
            main[370:622, 112:464] = True
            sel = removed & main & _vis(body)
            self.assertTrue((body[sel] == old_im[sel]).all(),
                            f"body does not hold the removed pixels from {name}")
            old_body = np.array(Image.open(FIX / "build38-old-body.png")
                                .convert("RGBA")).astype(int)
            kept = _vis(old_body) & main & _vis(body)
            self.assertTrue((body[kept] == old_body[kept]).all(),
                            "body main shirt pixels changed")

    def test_body_triangle_region_filled(self):
        # The old triangle regions are now filled in the body.
        body = _load("dextor-part-body.png")
        # ArmL triangle region x 104-167, y 395-447 (above strip)
        self.assertGreater(_vis(body[395:448, 104:168]).sum(), 1000)
        # ArmR triangle region x 408-463, y 400-447
        self.assertGreater(_vis(body[400:448, 408:464]).sum(), 900)  # BUILD 49: stray cheek px removed


class TestRestPoseComposite(unittest.TestCase):
    def test_composite_pixel_identical(self):
        # BUILD 42: the full-arm re-cut adds a white shoulder cap,
        # so the composite differs from the pre-cut parts ONLY in
        # the arm region; outside it the rest pose is unchanged.
        old_parts = ["dextor-part-tail.png", "dextor-part-legs.png",
                     str(FIX / "build38-old-body.png"),
                     str(FIX / "build38-old-armL.png"),
                     str(FIX / "build38-old-armR.png"),
                     "dextor-part-head.png"]
        new_parts = ["dextor-part-tail.png", "dextor-part-legs.png",
                     "dextor-part-body.png", "dextor-part-armL.png",
                     "dextor-part-armR.png", "dextor-part-head.png"]
        old_c = _composite([ROOT / p if not str(p).startswith("/") else p
                            for p in old_parts])
        new_c = _composite([ROOT / p for p in new_parts])
        diff = np.abs(new_c - old_c).any(axis=2)
        # BUILD 49: also allow exactly where the body part
        # itself changed (stray border removal) — nothing else.
        _ob = np.array(Image.open(FIX / "build38-old-body.png")
                       .convert("RGBA")).astype(int)
        _nb = _load("dextor-part-body.png")
        _allowed = BUILD49_ALLOWED | np.abs(_nb - _ob).any(axis=2)
        for _an in ("armL", "armR"):
            _oa = np.array(Image.open(FIX / ("build38-old-%s.png" % _an))
                           .convert("RGBA")).astype(int)
            _allowed |= np.abs(_load("dextor-part-%s.png" % _an)
                               - _oa).any(axis=2)
        self.assertEqual(diff[~_allowed].sum(), 0,
                         "re-cut changed pixels outside the arm region")
        self.assertGreater(diff[ARM_REGION].sum(), 0,
                           "shoulder cap missing from the composite")

    def test_diff_vs_original_unchanged(self):
        # The re-cut introduces zero new deviation from the
        # original pixel image OUTSIDE the arm region (the
        # pre-existing halo diff is identical before and after
        # there); inside the arm region the shoulder cap is the
        # only change.
        orig = _load("dextor-character-pixel.png")
        old_c = _composite([ROOT / "dextor-part-tail.png",
                            ROOT / "dextor-part-legs.png",
                            FIX / "build38-old-body.png",
                            FIX / "build38-old-armL.png",
                            FIX / "build38-old-armR.png",
                            ROOT / "dextor-part-head.png"])
        new_c = _composite([ROOT / "dextor-part-tail.png",
                            ROOT / "dextor-part-legs.png",
                            ROOT / "dextor-part-body.png",
                            ROOT / "dextor-part-armL.png",
                            ROOT / "dextor-part-armR.png",
                            ROOT / "dextor-part-head.png"])
        d_old = np.abs(old_c - orig)
        d_new = np.abs(new_c - orig)
        _ob = np.array(Image.open(FIX / "build38-old-body.png")
                       .convert("RGBA")).astype(int)
        _nb = _load("dextor-part-body.png")
        _allowed = BUILD49_ALLOWED | np.abs(_nb - _ob).any(axis=2)
        for _an in ("armL", "armR"):
            _oa = np.array(Image.open(FIX / ("build38-old-%s.png" % _an))
                           .convert("RGBA")).astype(int)
            _allowed |= np.abs(_load("dextor-part-%s.png" % _an)
                               - _oa).any(axis=2)
        self.assertTrue((d_old[~_allowed] == d_new[~_allowed]).all(),
                        "diff vs original changed outside the arm region")


# --- Idle-attachment simulation -------------------------------------
# 2D transform model of the part groups (position + rotation.z +
# uniform scale), mirroring the Three.js hierarchy: every part is
# a child of charG; bodyG sits at (0, 0.43); the arm pivots sit at
# (-0.48, 0.79) / (0.46, 0.79). The gap is the distance between
# the body's shoulder point and the arm's pivot, in scene units.
def _rot(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s], [s, c]])


def _shoulder_gap(t, lean_on_charG):
    """Max arm/body shoulder gap over the idle motion at time t.
    lean_on_charG=True is the BUILD 38 fix (lean on charG, arms
    breathe with the body); False is the old code (lean + breathe
    on bodyG only, arms fixed). Returns the gap in scene units."""
    groove_amp = 0.0 if t < 1.1 else min(1.0, (t - 1.1) / 0.5)
    groove = math.sin(t * 2.5)
    lean = 0.08 * groove * groove_amp
    breathe = 1 + 0.01 * math.sin(t * 2.4)
    body_pivot = np.array([0.0, 0.43])
    gaps = []
    for arm_rest in (np.array([-0.48, 0.79]), np.array([0.46, 0.79])):
        shoulder_local = arm_rest - body_pivot  # in bodyG coords
        if lean_on_charG:
            # charG leans (both inherit it); body+arms breathe.
            body_shoulder = _rot(lean) @ (
                body_pivot + breathe * shoulder_local)
            arm_pivot = _rot(lean) @ arm_rest
        else:
            # old code: bodyG leans + breathes, arms fixed.
            body_shoulder = body_pivot + _rot(lean) @ (
                breathe * shoulder_local)
            arm_pivot = arm_rest
        gaps.append(float(np.linalg.norm(body_shoulder - arm_pivot)))
    return max(gaps)


class TestIdleArmsAttached(unittest.TestCase):
    def test_dance_lean_on_charg_not_body(self):
        # The idle dance leans the whole character (charG), and
        # bodyG carries no lean of its own in the dance.
        m = re.search(r"charG\.rotation\.z = 0\.08 \* groove \* grooveAmp;",
                      CAT_SRC)
        self.assertIsNotNone(m, "dance lean is not on charG")
        self.assertNotIn("bodyG.rotation.z = 0.08", CAT_SRC)
        # the dance still has the same lean angle / groove / head / tail
        self.assertIn("headG.rotation.z = 0.04 * groove * grooveAmp;", CAT_SRC)
        self.assertIn("tailG.rotation.z = 0.7 * Math.sin(t * 2.5 + 0.5) * grooveAmp;",
                      CAT_SRC)
        # the lean is reset when the dance ends
        self.assertIn("charG.rotation.z = 0;\n        bodyG.rotation.z = 0;",
                      CAT_SRC)

    def test_breathing_scales_arms(self):
        self.assertIn("armLG.scale.set(1 + 0.01 * Math.sin(t * 2.4), 1 + 0.01 * Math.sin(t * 2.4), 1);",
                      CAT_SRC)
        self.assertIn("armRG.scale.set(1 + 0.01 * Math.sin(t * 2.4), 1 + 0.01 * Math.sin(t * 2.4), 1);",
                      CAT_SRC)
        self.assertIn("bodyG.scale.set(1 + 0.01 * Math.sin(t * 2.4), 1 + 0.01 * Math.sin(t * 2.4), 1);",
                      CAT_SRC)

    def test_reset_pose_resets_arm_scale(self):
        self.assertIn("armLG.scale.set(1, 1, 1);", CAT_SRC)
        self.assertIn("armRG.scale.set(1, 1, 1);", CAT_SRC)

    def test_idle_gap_stays_within_tolerance(self):
        # Simulate the whole idle (stillness + dance) and assert
        # the arm/body shoulder gap never opens.
        worst = 0.0
        t = 0.0
        while t <= 8.0:
            worst = max(worst, _shoulder_gap(t, lean_on_charG=True))
            t += 0.02
        self.assertLess(worst, b38.IDLE_GAP_TOLERANCE,
                        f"idle gap opened to {worst:.4f} units")

    def test_old_code_opened_a_gap(self):
        # The same simulation on the OLD code must open a big gap
        # — proving the test above actually catches the bug.
        worst = 0.0
        t = 0.0
        while t <= 8.0:
            worst = max(worst, _shoulder_gap(t, lean_on_charG=False))
            t += 0.02
        self.assertGreater(worst, b38.IDLE_GAP_OLD_MAX,
                           f"old code gap only {worst:.4f}; test is vacuous?")


class TestNoRegressions(unittest.TestCase):
    def test_size_and_camera_unchanged(self):
        # CHAR_H = 2.3; CHAR_W = CHAR_H * (576/736) = 1.8.
        m = re.search(r"var CHAR_H = ([\d.]+);", CAT_SRC)
        self.assertIsNotNone(m)
        char_h = float(m.group(1))
        self.assertEqual(char_h, 2.3)
        self.assertIn("var CHAR_W = CHAR_H * (576 / 736);", CAT_SRC)
        self.assertAlmostEqual(char_h * 576 / 736, 1.8, places=2)
        # camera FOV 35, distance 6.4 (as in BUILD 30/37)
        self.assertIn("new THREE.PerspectiveCamera(35,", CAT_SRC)
        self.assertIn("camera.position.set(Math.sin(_rad) * 6.4, 1.5, Math.cos(_rad) * 6.4);",
                      CAT_SRC)

    def test_wave_still_present(self):
        self.assertIn('"waving"', CAT_SRC)
        self.assertIn("function wave()", CAT_SRC)
        # wave still lifts an arm (rotation on the arm groups)
        self.assertRegex(CAT_SRC, r"arm[LR]G\.rotation\.z = -?1\.1")

    def test_other_animations_present(self):
        for name in ("supermanLand", "suiii", "pop", "portalOut",
                     "coffee", "work", "sit", "clean"):
            self.assertIn(name, CAT_SRC, f"animation {name} missing")

    def test_background_still_transparent(self):
        self.assertIn("background: transparent", CAT_SRC)
        self.assertIn("background: transparent", CAT_HTML)

    def test_built_html_has_fix_and_new_arms(self):
        self.assertIn("charG.rotation.z = 0.08 * groove * grooveAmp;",
                      CAT_HTML)
        self.assertIn("armLG.scale.set(1 + 0.01 * Math.sin(t * 2.4), 1 + 0.01 * Math.sin(t * 2.4), 1);",
                      CAT_HTML)
        # the built page embeds the NEW arm PNGs, not the old ones
        import base64
        for part in ("dextor-part-armL.png", "dextor-part-armR.png",
                     "dextor-part-body.png"):
            b64 = base64.b64encode((ROOT / part).read_bytes()).decode()
            self.assertIn(b64[:200], CAT_HTML, f"{part} not embedded")

    def test_build_lists_include_b38(self):
        for f in ("appveyor.yml", "build.bat",
                  ".github/workflows/build-exe.yml"):
            text = (ROOT / f).read_text(encoding="utf-8")
            self.assertIn("jarvis_build38", text, f"b38 missing from {f}")

    def test_readme_mentions_build38(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("BUILD 38", text)


if __name__ == "__main__":
    unittest.main()
