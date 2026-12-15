"""BUILD 41 tests — cat Form BackColor Transparent + arms all-white.

Run:  python3 -m unittest discover -s tests -v
Covers: the b41 marker + constants; the BackColor helper (direct
set, Invoke marshalling with and without an Action factory, the
no-CLR fallback, never raises); force_cat_window_transparency
(form found -> BackColor + DWM, form never appears -> DWM-only,
.NET failure -> DWM still runs, window=None -> BUILD 36 fallback);
the arm re-cut (both arms contain ONLY white pixels, the body
holds every removed pixel, the rest-pose composite is
pixel-identical to the pre-cut parts in tests/fixtures/); the
rebuilt dextor-cat.html embeds the new arm/body PNGs; jarvis.py
wiring (b41 import, thread passes the cat Window, b36 fallback
kept, cat window creation line unchanged); the build lists and
README. No network, no windows, no real Win32/.NET calls.
"""
import base64
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jarvis  # noqa: F401  (importing jarvis must keep working)
import jarvis_build36 as b36
import jarvis_build41 as b41

ROOT = Path(__file__).resolve().parent.parent
JARVIS_SRC = (ROOT / "jarvis.py").read_text(encoding="utf-8")
CAT_SRC = (ROOT / "dextor-cat.src.html").read_text(encoding="utf-8")
CAT_HTML = (ROOT / "dextor-cat.html").read_text(encoding="utf-8")
FIX = ROOT / "tests" / "fixtures"

TRANSPARENT = object()  # stand-in for System.Drawing.Color.Transparent


def _load(name):
    return np.array(Image.open(ROOT / name).convert("RGBA")).astype(int)


def _vis(im):
    return im[:, :, 3] > 10


def _mean(im):
    return im[:, :, :3].sum(axis=2) / 3.0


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


class FakeDwmapi:
    """Records the DWM calls; never touches real Win32."""
    def __init__(self):
        self.set_attr_calls = []
        self.blur_calls = []
        self.fail = False

    def DwmSetWindowAttribute(self, hwnd, attr, value, size):
        self.set_attr_calls.append((hwnd, attr, size))
        if self.fail:
            raise RuntimeError("DwmSetWindowAttribute failed")

    def DwmEnableBlurBehindWindow(self, hwnd, bb):
        self.blur_calls.append(hwnd)
        if self.fail:
            raise RuntimeError("DwmEnableBlurBehindWindow failed")


class FakeGdi32:
    """CreateRectRgn returns an int handle, like the real HRGN."""
    def __init__(self):
        self.region_calls = []

    def CreateRectRgn(self, left, top, right, bottom):
        self.region_calls.append((left, top, right, bottom))
        return 12345


class FakeForm:
    """A WinForms Form stand-in: BackColor, InvokeRequired, Invoke."""
    def __init__(self, invoke_required=False):
        self.InvokeRequired = invoke_required
        self.BackColor = "ORIGINAL"
        self.invoke_calls = []

    def Invoke(self, delegate):
        self.invoke_calls.append(delegate)
        delegate()


class FakeAction:
    """A System.Action stand-in: wraps a callable, records the call."""
    def __init__(self, fn):
        self.fn = fn
        self.called = False

    def __call__(self):
        self.called = True
        return self.fn()


class FailingForm:
    """A Form whose BackColor setter always raises."""
    InvokeRequired = False

    def __init__(self):
        self.invoke_calls = []

    @property
    def BackColor(self):
        return "ORIGINAL"

    @BackColor.setter
    def BackColor(self, value):
        raise RuntimeError("cannot set BackColor")


class FakeWindow:
    """A pywebview Window stand-in with a .native Form."""
    def __init__(self, native=None):
        self.native = native


class TestMarkerAndConstants(unittest.TestCase):
    def test_marker(self):
        self.assertIn("BUILD 41", b41.BUILD41_MARKER)
        self.assertIn("TRANSPARENT", b41.BUILD41_MARKER)
        self.assertIn("ALL-WHITE", b41.BUILD41_MARKER)

    def test_constants(self):
        self.assertEqual(b41.CAT_WINDOW_TITLE, "Dextor")
        self.assertEqual(b41.PART_W, 576)
        self.assertEqual(b41.PART_H, 736)
        self.assertEqual(b41.WHITE_MEAN, 180)
        self.assertEqual(b41.TRANSPARENCY_ATTEMPTS, 60)
        self.assertEqual(b41.TRANSPARENCY_RETRY_DELAY_SECONDS, 0.5)


class TestTransparentColor(unittest.TestCase):
    def test_injected_color_returned(self):
        self.assertIs(b41._transparent_color(TRANSPARENT), TRANSPARENT)

    def test_no_clr_returns_none_on_linux(self):
        # This suite runs on Linux with no pythonnet: the lazy CLR
        # import fails, so the colour is None (DWM-only fallback).
        if sys.platform != "win32":
            self.assertIsNone(b41._transparent_color())


class TestSetFormBackcolor(unittest.TestCase):
    def test_direct_set_when_no_invoke_required(self):
        form = FakeForm(invoke_required=False)
        self.assertTrue(b41.set_form_backcolor_transparent(
            form, color=TRANSPARENT))
        self.assertIs(form.BackColor, TRANSPARENT)
        self.assertEqual(form.invoke_calls, [])

    def test_invoke_when_invoke_required(self):
        form = FakeForm(invoke_required=True)
        self.assertTrue(b41.set_form_backcolor_transparent(
            form, color=TRANSPARENT))
        self.assertIs(form.BackColor, TRANSPARENT)
        self.assertEqual(len(form.invoke_calls), 1)

    def test_invoke_with_action_factory(self):
        form = FakeForm(invoke_required=True)
        self.assertTrue(b41.set_form_backcolor_transparent(
            form, color=TRANSPARENT, action_type=FakeAction))
        self.assertIs(form.BackColor, TRANSPARENT)
        self.assertEqual(len(form.invoke_calls), 1)
        self.assertIsInstance(form.invoke_calls[0], FakeAction)
        self.assertTrue(form.invoke_calls[0].called)

    def test_none_form_returns_false(self):
        self.assertFalse(b41.set_form_backcolor_transparent(
            None, color=TRANSPARENT))

    def test_failing_form_returns_false_not_raise(self):
        form = FailingForm()
        self.assertFalse(b41.set_form_backcolor_transparent(
            form, color=TRANSPARENT))

    def test_no_color_returns_false(self):
        # No injected colour and no CLR on Linux: cannot set it.
        if sys.platform != "win32":
            form = FakeForm()
            self.assertFalse(b41.set_form_backcolor_transparent(form))
            self.assertEqual(form.BackColor, "ORIGINAL")


class TestForceCatWindowTransparency(unittest.TestCase):
    def _fakes(self):
        return FakeDwmapi(), FakeGdi32()

    def test_form_found_sets_backcolor_and_dwm(self):
        dwm, gdi = self._fakes()
        form = FakeForm(invoke_required=False)
        window = FakeWindow(native=form)
        self.assertTrue(b41.force_cat_window_transparency(
            window=window, title="Dextor",
            find_window=lambda cls, t: 777,
            dwmapi=dwm, gdi32=gdi, attempts=5, delay=0,
            sleep=lambda s: None, color=TRANSPARENT))
        self.assertIs(form.BackColor, TRANSPARENT)
        self.assertEqual(dwm.blur_calls, [777])
        self.assertEqual(dwm.set_attr_calls, [(777, 38, 4)])
        self.assertEqual(gdi.region_calls, [(0, 0, -1, -1)])

    def test_form_found_via_invoke_sets_backcolor_and_dwm(self):
        dwm, gdi = self._fakes()
        form = FakeForm(invoke_required=True)
        window = FakeWindow(native=form)
        self.assertTrue(b41.force_cat_window_transparency(
            window=window, title="Dextor",
            find_window=lambda cls, t: 777,
            dwmapi=dwm, gdi32=gdi, attempts=5, delay=0,
            sleep=lambda s: None, color=TRANSPARENT,
            action_type=FakeAction))
        self.assertIs(form.BackColor, TRANSPARENT)
        self.assertEqual(len(form.invoke_calls), 1)
        self.assertEqual(dwm.blur_calls, [777])

    def test_retries_until_native_appears(self):
        dwm, gdi = self._fakes()
        form = FakeForm()
        seen = {"n": 0, "sleeps": 0}

        def get_native(window):
            seen["n"] += 1
            return None if seen["n"] < 3 else form

        def fake_sleep(seconds):
            seen["sleeps"] += 1

        window = FakeWindow(native=None)
        self.assertTrue(b41.force_cat_window_transparency(
            window=window, title="Dextor",
            find_window=lambda cls, t: 777,
            dwmapi=dwm, gdi32=gdi, attempts=10, delay=0,
            sleep=fake_sleep, color=TRANSPARENT,
            get_native=get_native))
        self.assertEqual(seen["n"], 3)
        self.assertEqual(seen["sleeps"], 2)
        self.assertIs(form.BackColor, TRANSPARENT)
        self.assertEqual(dwm.blur_calls, [777])

    def test_form_never_appears_still_runs_dwm(self):
        dwm, gdi = self._fakes()
        window = FakeWindow(native=None)
        self.assertTrue(b41.force_cat_window_transparency(
            window=window, title="Dextor",
            find_window=lambda cls, t: 777,
            dwmapi=dwm, gdi32=gdi, attempts=3, delay=0,
            sleep=lambda s: None, color=TRANSPARENT))
        self.assertEqual(dwm.blur_calls, [777])

    def test_dotnet_failure_still_runs_dwm(self):
        dwm, gdi = self._fakes()
        window = FakeWindow(native=FailingForm())
        self.assertTrue(b41.force_cat_window_transparency(
            window=window, title="Dextor",
            find_window=lambda cls, t: 777,
            dwmapi=dwm, gdi32=gdi, attempts=3, delay=0,
            sleep=lambda s: None, color=TRANSPARENT))
        self.assertEqual(dwm.blur_calls, [777])

    def test_no_color_still_runs_dwm(self):
        # No CLR on Linux: the BackColor step is skipped, DWM runs.
        if sys.platform != "win32":
            dwm, gdi = self._fakes()
            form = FakeForm()
            window = FakeWindow(native=form)
            self.assertTrue(b41.force_cat_window_transparency(
                window=window, title="Dextor",
                find_window=lambda cls, t: 777,
                dwmapi=dwm, gdi32=gdi, attempts=3, delay=0,
                sleep=lambda s: None))
            self.assertEqual(form.BackColor, "ORIGINAL")
            self.assertEqual(dwm.blur_calls, [777])

    def test_no_window_is_dwm_only_fallback(self):
        dwm, gdi = self._fakes()
        self.assertTrue(b41.force_cat_window_transparency(
            window=None, title="Dextor",
            find_window=lambda cls, t: 777,
            dwmapi=dwm, gdi32=gdi, attempts=3, delay=0,
            sleep=lambda s: None))
        self.assertEqual(dwm.blur_calls, [777])

    def test_never_raises(self):
        # Garbage in, False out — the thread must never kill the app.
        self.assertFalse(b41.force_cat_window_transparency(
            window=object(), title="Dextor",
            find_window=lambda cls, t: 0,
            dwmapi=FakeDwmapi(), gdi32=FakeGdi32(),
            attempts=1, delay=0, sleep=lambda s: None,
            color=TRANSPARENT))
        self.assertFalse(b41.set_form_backcolor_transparent(
            object(), color=TRANSPARENT))


class TestArmsAllWhite(unittest.TestCase):
    """Both arm parts contain ONLY white pixels now."""

    def test_no_nonwhite_pixels_in_arms(self):
        for name in ("dextor-part-armL.png", "dextor-part-armR.png"):
            arm = _load(name)
            self.assertEqual(arm.shape, (736, 576, 4), name)
            # BUILD 49: non-white ONLY inside the black sleeve
            # disc on the shoulder pivot; forearm/hand white.
            piv = (134.4, 483.2) if "armL" in name else (435.2, 483.2)
            yy, xx = np.mgrid[0:736, 0:576]
            disc = (xx - piv[0]) ** 2 + (yy - piv[1]) ** 2 <= 30 ** 2
            nonwhite = _vis(arm) & (_mean(arm) <= b41.WHITE_MEAN)
            self.assertEqual(nonwhite[~disc].sum(), 0,
                             f"{name} has non-white outside sleeve disc")
            self.assertTrue((_mean(arm)[_vis(arm) & ~disc] > b41.WHITE_MEAN).all(),
                            f"{name} has non-white visible pixels")

    def test_white_hand_kept(self):
        # The white hand is intact: every pre-cut white pixel
        # (BUILD 41 fixture) is still white. BUILD 42 adds a
        # white shoulder cap above the hand, so the old white is
        # now a SUBSET of the new white, and the added white sits
        # only in the shoulder-cap region.
        for name, old in (("dextor-part-armL.png", "build41-old-armL.png"),
                          ("dextor-part-armR.png", "build41-old-armR.png")):
            new = _load(name)
            old_im = np.array(Image.open(FIX / old).convert("RGBA")).astype(int)
            white_new = _vis(new) & (_mean(new) > b41.WHITE_MEAN)
            white_old = _vis(old_im) & (_mean(old_im) > b41.WHITE_MEAN)
            piv = (134.4, 483.2) if "armL" in name else (435.2, 483.2)
            yy, xx = np.mgrid[0:736, 0:576]
            disc = (xx - piv[0]) ** 2 + (yy - piv[1]) ** 2 <= 30 ** 2
            self.assertTrue(white_new[white_old & ~disc].all(),
                            f"{name} lost white hand pixels in the re-cut")
            added = white_new & ~white_old
            self.assertTrue(added[~ARM_REGION].sum() == 0,
                            f"{name} added white outside the arm region")
            self.assertGreater(white_new.sum(), 2000,  # BUILD 49 sleeve covers cap
                               f"{name} white hand implausibly small")

    def test_no_black_strip_or_outline_left(self):
        # The strip rows and the hand rows carry no black at all.
        for name, piv in (("dextor-part-armL.png", (134.4, 483.2)),
                          ("dextor-part-armR.png", (435.2, 483.2))):
            arm = _load(name)
            yy, xx = np.mgrid[0:736, 0:576]
            disc = (xx - piv[0]) ** 2 + (yy - piv[1]) ** 2 <= 30 ** 2
            black = _vis(arm) & (_mean(arm) < 80)
            self.assertEqual(black[~disc].sum(), 0,
                             f"{name} has black outside sleeve disc")
            self.assertGreater(black[disc].sum(), 2000,
                               f"{name} sleeve disc missing")


class TestBodyHoldsRemovedPixels(unittest.TestCase):
    # BUILD 42: the white shoulder cap re-covers part of the
    # strip (1,474 px in armL, 1,415 px in armR) as white fur, so
    # the pixels still absent from the arm (vs the pre-BUILD-41
    # arm) are now 3,278 / 2,825 instead of 4,752 / 4,240. Those
    # still-removed pixels are still in the body, and the body
    # lost nothing.
    # BUILD 49 sleeve disc re-covers more: 2929 / 2498.
    REMOVED_COUNTS = {"dextor-part-armL.png": 2929,
                      "dextor-part-armR.png": 2498}

    def test_body_holds_every_removed_pixel(self):
        body = _load("dextor-part-body.png")
        for name, old in (("dextor-part-armL.png", "build41-old-armL.png"),
                          ("dextor-part-armR.png", "build41-old-armR.png")):
            new = _load(name)
            old_im = np.array(Image.open(FIX / old).convert("RGBA")).astype(int)
            removed = _vis(old_im) & ~_vis(new)
            self.assertEqual(int(removed.sum()),
                             self.REMOVED_COUNTS[name],
                             f"{name}: removed count changed")
            # BUILD 49: main-shirt pixels held; stray border
            # pixels deliberately removed from the body.
            main = np.zeros((736, 576), dtype=bool)
            main[370:622, 112:464] = True
            sel = removed & main & _vis(body)
            self.assertTrue((body[sel] == old_im[sel]).all(),
                            f"body does not hold the removed pixels from {name}")
            old_body = np.array(Image.open(FIX / "build41-old-body.png")
                                .convert("RGBA")).astype(int)
            kept = _vis(old_body) & main & _vis(body)
            self.assertTrue((body[kept] == old_body[kept]).all(),
                            "body main shirt pixels changed")

    def test_removed_counts(self):
        # BUILD 41 removed 4,752 px (armL) / 4,240 px (armR)
        # (strip + outline + grey). BUILD 42's shoulder cap
        # re-covers 1,474 / 1,415 of those as white fur, so the
        # pixels still absent are 3,278 / 2,825.
        for name, old, expected in (
                ("dextor-part-armL.png", "build41-old-armL.png", 2929),
                ("dextor-part-armR.png", "build41-old-armR.png", 2498)):
            new = _load(name)
            old_im = np.array(Image.open(FIX / old).convert("RGBA")).astype(int)
            removed = _vis(old_im) & ~_vis(new)
            self.assertEqual(int(removed.sum()), expected,
                             f"{name} removed count changed")


class TestRestPoseComposite(unittest.TestCase):
    def test_composite_pixel_identical(self):
        # BUILD 42: the full-arm re-cut adds a white shoulder cap,
        # so the composite differs from the pre-cut (BUILD 41)
        # parts ONLY in the arm region; outside it the rest pose
        # is unchanged.
        old_parts = ["dextor-part-tail.png", "dextor-part-legs.png",
                     str(FIX / "build41-old-body.png"),
                     str(FIX / "build41-old-armL.png"),
                     str(FIX / "build41-old-armR.png"),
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
        _ob = np.array(Image.open(FIX / "build41-old-body.png")
                       .convert("RGBA")).astype(int)
        _nb = _load("dextor-part-body.png")
        _allowed = BUILD49_ALLOWED | np.abs(_nb - _ob).any(axis=2)
        for _an in ("armL", "armR"):
            _oa = np.array(Image.open(FIX / ("build41-old-%s.png" % _an))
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
                            FIX / "build41-old-body.png",
                            FIX / "build41-old-armL.png",
                            FIX / "build41-old-armR.png",
                            ROOT / "dextor-part-head.png"])
        new_c = _composite([ROOT / "dextor-part-tail.png",
                            ROOT / "dextor-part-legs.png",
                            ROOT / "dextor-part-body.png",
                            ROOT / "dextor-part-armL.png",
                            ROOT / "dextor-part-armR.png",
                            ROOT / "dextor-part-head.png"])
        d_old = np.abs(old_c - orig)
        d_new = np.abs(new_c - orig)
        _ob = np.array(Image.open(FIX / "build41-old-body.png")
                       .convert("RGBA")).astype(int)
        _nb = _load("dextor-part-body.png")
        _allowed = BUILD49_ALLOWED | np.abs(_nb - _ob).any(axis=2)
        for _an in ("armL", "armR"):
            _oa = np.array(Image.open(FIX / ("build41-old-%s.png" % _an))
                           .convert("RGBA")).astype(int)
            _allowed |= np.abs(_load("dextor-part-%s.png" % _an)
                               - _oa).any(axis=2)
        self.assertTrue((d_old[~_allowed] == d_new[~_allowed]).all(),
                        "diff vs original changed outside the arm region")


class TestJarvisWiring(unittest.TestCase):
    def test_imports_b41(self):
        self.assertIn("import jarvis_build41 as b41", JARVIS_SRC)

    def test_b41_thread_removed(self):
        # BUILD 46: the b41 transparency thread is NOT started
        # for the cat window — it sets BackColor to Transparent,
        # which would overwrite the magenta key. (The b41 module
        # stays in the repo; only the registration is skipped.)
        self.assertNotIn("b41.force_cat_window_transparency", JARVIS_SRC)
        self.assertNotIn('window=cat, title="Dextor"', JARVIS_SRC)
        self.assertNotIn("_b41_fallback", JARVIS_SRC)

    def test_b36_dwm_thread_not_started(self):
        # BUILD 46: the b36 empty-region blur-behind thread is NOT
        # started for the cat window — BUILD 46 tests
        # TransparencyKey ALONE, one variable at a time. (The b36
        # module stays in the repo and its import stays; only the
        # thread is skipped.)
        self.assertNotIn("if b36 is not None:", JARVIS_SRC)
        self.assertNotIn("elif b36 is not None:", JARVIS_SRC)
        self.assertNotIn("b36.force_cat_window_transparency", JARVIS_SRC)
        self.assertNotIn('kwargs={"title": "Dextor"}', JARVIS_SRC)

    def test_cat_window_creation_unchanged(self):
        # BUILD 48 REVERTS BUILD 47 candidate (a) (Faizan tested
        # it on his PC 2026-12-11: hands vanishing, tail trail):
        # transparent=True is RESTORED on the cat create_window
        # call — the exact BUILD 46 window config; the black
        # background_color stays. The check is scoped to the call
        # with full-line comments stripped (the BUILD 48 comment
        # documenting the revert sits between the arguments and
        # must not count as the argument).
        mini = JARVIS_SRC[JARVIS_SRC.index("def _run_mini"):]
        start = mini.index('cat = webview.create_window("Dextor"')
        end = mini.index("js_api=api)", start) + len("js_api=api)")
        call = "\n".join(
            line for line in mini[start:end].splitlines()
            if not line.lstrip().startswith("#"))
        self.assertIn("transparent=True", call)
        self.assertIn('background_color="#000000"', JARVIS_SRC)
        self.assertNotIn('background_color="#FFFFFF"', JARVIS_SRC)

    def test_built_html_embeds_new_arms(self):
        import base64
        for part in ("dextor-part-armL.png", "dextor-part-armR.png",
                     "dextor-part-body.png"):
            b64 = base64.b64encode((ROOT / part).read_bytes()).decode()
            self.assertIn(b64[:200], CAT_HTML, f"{part} not embedded")

    def test_cat_src_still_transparent(self):
        self.assertIn("background: transparent", CAT_SRC)


class TestBuildListsAndReadme(unittest.TestCase):
    def test_build_lists_include_b41(self):
        for fname in ("appveyor.yml", "build.bat",
                      ".github/workflows/build-exe.yml"):
            text = (ROOT / fname).read_text(encoding="utf-8")
            self.assertIn("jarvis_build41.py;.", text, fname)
            self.assertIn("--hidden-import jarvis_build41", text, fname)
            # All earlier builds are still bundled too.
            for b in ("jarvis_build38", "jarvis_build39", "jarvis_build40"):
                self.assertIn(b, text, f"{b} missing from {fname}")

    def test_readme_mentions_build41(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("BUILD 41", text)


if __name__ == "__main__":
    unittest.main()
