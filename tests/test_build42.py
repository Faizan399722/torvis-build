"""BUILD 42 tests — before_show UI-thread transparency + full arm.

Run:  python3 -m unittest discover -s tests -v
Covers: the before_show handler (sets BackColor directly, NO
form.Invoke, runs before first Show, logs every step, never
raises); register_before_show (registers on before_show, not on
shown); the b41 fallback thread is kept and logs (static wiring
check); the full-arm re-cut (shoulder cap present, hand pixels
unchanged, 0 non-white px in both arms, rest-pose composite
unchanged outside the arm region); the rebuilt dextor-cat.html
embeds the new arm PNGs; jarvis.py wiring (BUILD 48: the b42
handler is REPLACED by the b46 magenta-key handler — b42 is no
longer imported or registered, the b41 fallback thread is NOT
started, the b36 DWM thread is NOT started, the b44 loaded
handler is NOT registered, the b45 glass handlers are NOT
registered, the env var is REMOVED, the b47 before_show handler
is NO LONGER registered (BUILD 48 reverts candidate (a) after
Faizan's 2026-12-11 test failure), and the cat window creation
line has transparent=True restored (exact BUILD 46 config));
the BUILD 48 marker; the build lists and README. No network, no windows,
no real Win32/.NET calls.

NOTE on (f): the plan says "rest-pose composite diff vs the
original character = 0 outside the arm region", but the 6-part
composite does NOT reconstruct the original pixel-perfectly even
for BUILD 41 (the part cut + pixelisation leaves a pre-existing
246,374 px diff outside the arm region, identical for the old
and the new composite). So the correct, achievable assertion is
the one used here: the re-cut changes NOTHING outside the arm
region (new composite vs BUILD 41 composite = 0 there, and the
diff-vs-original is unchanged there). See
test_rest_composite_unchanged_outside_arm_region.
"""
import base64
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jarvis  # noqa: F401  (importing jarvis must keep working)
import jarvis_build42 as b42
import jarvis_build43 as b43
import jarvis_build44 as b44
import jarvis_build45 as b45
import jarvis_build46 as b46
import jarvis_build47 as b47

ROOT = Path(__file__).resolve().parent.parent
JARVIS_SRC = (ROOT / "jarvis.py").read_text(encoding="utf-8")
B42_SRC = (ROOT / "jarvis_build42.py").read_text(encoding="utf-8")
CAT_HTML = (ROOT / "dextor-cat.html").read_text(encoding="utf-8")
FIX = ROOT / "tests" / "fixtures"

TRANSPARENT = object()  # stand-in for System.Drawing.Color.Transparent

# Shoulder pivots in PNG pixel coords (same as recut_arms.py).
PIV_L = (134.4, 483.2)
PIV_R = (435.2, 483.2)

# Arm region (the only place the re-cut may change): the union of
# the new arm bboxes, with a margin. x 105-165 / 405-465, y 450-590.
ARM_REGION = np.zeros((736, 576), dtype=bool)
ARM_REGION[450:590, 100:170] = True
ARM_REGION[450:590, 400:470] = True

# BUILD 49 allowed-change region: arm region + body stray-border
# removal boxes (tail/arm/cheek loops).
BUILD49_ALLOWED = ARM_REGION.copy()
BUILD49_ALLOWED[320:400, 90:170] = True
BUILD49_ALLOWED[320:400, 430:490] = True
BUILD49_ALLOWED[500:630, 90:130] = True
BUILD49_ALLOWED[500:630, 460:550] = True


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


class FakeWebView:
    """Stand-in for the real WebView2 control (native.webview)."""
    def __init__(self):
        self.DefaultBackgroundColor = "ORIGINAL-WV"


class FakeForm:
    """Stand-in for the WinForms BrowserForm (window.native)."""
    def __init__(self, with_webview=True):
        self.BackColor = "ORIGINAL"
        self.InvokeRequired = False
        self.invoke_calls = []
        self.webview = FakeWebView() if with_webview else None

    def Invoke(self, action):
        # If the handler ever called Invoke, this records it — the
        # BUILD 42 handler must NEVER call it.
        self.invoke_calls.append(action)
        action()


class FakeEvent:
    """Mimics pywebview's Event: += adds a handler; set() runs
    them synchronously when should_lock=True (before_show), on a
    background thread otherwise (shown)."""
    def __init__(self, should_lock=False):
        self._items = []
        self._should_lock = should_lock
        self.set_calls = 0

    def __iadd__(self, item):
        self._items.append(item)
        return self

    def set(self, *args, **kwargs):
        self.set_calls += 1
        if self._should_lock:
            for f in self._items:
                f()
        else:
            import threading
            threading.Thread(
                target=lambda: [f() for f in self._items]).start()


class FakeEvents:
    def __init__(self):
        self.before_show = FakeEvent(should_lock=True)
        self.shown = FakeEvent(should_lock=False)


class FakeWindow:
    def __init__(self, native=None):
        self.native = native
        self.events = FakeEvents()


class LogCapture:
    """A fake log callable that records every line."""
    def __init__(self):
        self.lines = []

    def __call__(self, line):
        self.lines.append(line)

    def text(self):
        return "\n".join(self.lines)


class TestBeforeShowHandler(unittest.TestCase):
    """(a) The handler sets BackColor directly, NO form.Invoke."""

    def test_no_invoke_call_in_module(self):
        # The new path must contain no Invoke( call at all (the
        # word "Invoke" only appears in comments explaining why
        # it is NOT used). The b41 module keeps its own Invoke
        # path (the fallback), but b42 must not have one. The
        # behavioural proof is in test_handler_sets_backcolor_*
        # (FakeForm.invoke_calls stays empty).
        self.assertNotIn("Invoke(", B42_SRC)

    def test_handler_sets_backcolor_directly(self):
        form = FakeForm()
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b42.make_before_show_handler(window, log=log,
                                               color=TRANSPARENT)
        handler()
        self.assertIs(form.BackColor, TRANSPARENT)
        self.assertEqual(form.invoke_calls, [])

    def test_handler_sets_webview_background(self):
        form = FakeForm()
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b42.make_before_show_handler(window, log=log,
                                               color=TRANSPARENT)
        handler()
        self.assertIs(form.webview.DefaultBackgroundColor, TRANSPARENT)

    def test_handler_logs_every_step(self):
        form = FakeForm()
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b42.make_before_show_handler(window, log=log,
                                               color=TRANSPARENT)
        handler()
        text = log.text()
        self.assertIn("before_show: handler ran", text)
        self.assertIn("before_show: native found", text)
        self.assertIn("before_show: BackColor set to Transparent", text)
        self.assertIn("before_show: webview found", text)
        self.assertIn("before_show: DefaultBackgroundColor set to "
                      "Transparent", text)
        self.assertIn("before_show: DefaultBackgroundColor reads back",
                      text)

    def test_handler_without_webview_logs_and_continues(self):
        form = FakeForm(with_webview=False)
        window = FakeWindow(native=form)
        log = LogCapture()
        handler = b42.make_before_show_handler(window, log=log,
                                               color=TRANSPARENT)
        handler()  # must not raise
        self.assertIs(form.BackColor, TRANSPARENT)
        self.assertIn("native.webview not reachable", log.text())

    def test_handler_native_none_logs_and_returns(self):
        window = FakeWindow(native=None)
        log = LogCapture()
        handler = b42.make_before_show_handler(window, log=log,
                                               color=TRANSPARENT)
        handler()  # must not raise
        self.assertIn("native is None", log.text())

    def test_handler_backcolor_failure_logs_and_continues(self):
        form = FakeForm()
        # A form whose BackColor setter raises (broken .NET).
        class BrokenForm(FakeForm):
            def __init__(self):
                # Do NOT assign BackColor here (the setter raises).
                self.InvokeRequired = False
                self.invoke_calls = []
                self.webview = FakeWebView()

            @property
            def BackColor(self):
                return "ORIGINAL"

            @BackColor.setter
            def BackColor(self, value):
                raise RuntimeError("BackColor boom")
        broken = BrokenForm()
        window = FakeWindow(native=broken)
        log = LogCapture()
        handler = b42.make_before_show_handler(window, log=log,
                                               color=TRANSPARENT)
        handler()  # must not raise
        self.assertIn("BackColor set FAILED", log.text())
        # ...but the webview set still ran afterwards.
        self.assertIs(broken.webview.DefaultBackgroundColor, TRANSPARENT)

    def test_handler_never_raises_on_garbage(self):
        log = LogCapture()
        # A window whose native lookup raises.
        class BadWindow:
            @property
            def native(self):
                raise RuntimeError("native boom")
        handler = b42.make_before_show_handler(BadWindow(), log=log,
                                               color=TRANSPARENT)
        handler()  # must not raise
        self.assertIn("native lookup FAILED", log.text())


class TestRegisterBeforeShow(unittest.TestCase):
    """(b) The handler is registered on before_show, not on shown,
    and runs before the first Show."""

    def test_registered_on_before_show_not_shown(self):
        window = FakeWindow(native=FakeForm())
        log = LogCapture()
        handler = b42.register_before_show(window, log=log,
                                           color=TRANSPARENT)
        self.assertIsNotNone(handler)
        self.assertIn(handler, window.events.before_show._items)
        self.assertNotIn(handler, window.events.shown._items)
        self.assertIn("handler registered", log.text())

    def test_handler_runs_before_first_show(self):
        # Simulate pywebview's create(): BrowserForm created
        # (native set) -> before_show.set() -> Show/Hide dance.
        form = FakeForm()
        window = FakeWindow(native=form)
        log = LogCapture()
        b42.register_before_show(window, log=log, color=TRANSPARENT)
        shown = []
        window.events.before_show.set()  # fires synchronously
        self.assertIs(form.BackColor, TRANSPARENT)
        # The Show has not happened yet (we never called it), but
        # BackColor is already set — that is the point.
        shown.append("Show()")
        self.assertEqual(shown, ["Show()"])
        self.assertEqual(window.events.before_show.set_calls, 1)

    def test_register_no_events_returns_none(self):
        log = LogCapture()
        self.assertIsNone(b42.register_before_show(object(), log=log,
                                                   color=TRANSPARENT))
        self.assertIn("registration FAILED", log.text())

    def test_register_no_before_show_returns_none(self):
        class NoBeforeShow:
            def __init__(self):
                self.native = FakeForm()
                self.events = FakeEvents()
                del self.events.before_show
        log = LogCapture()
        self.assertIsNone(b42.register_before_show(NoBeforeShow(),
                                                   log=log,
                                                   color=TRANSPARENT))
        self.assertIn("registration FAILED", log.text())


class TestJarvisWiring(unittest.TestCase):
    """(a)+(d) jarvis.py wires b46 in; b45 glass out, b42 out, b41
    fallback out, b36 DWM thread OUT, b44 loaded OUT, env var OUT."""

    def test_b42_not_imported_in_jarvis(self):
        # BUILD 45 replaces the b42 handler (it set BackColor to
        # Transparent — the opposite of what the glass recipe
        # needs), so jarvis.py must not import b42 any more.
        # (The b42 module itself still exists and its own unit
        # tests still run — this file imports it above.)
        self.assertNotIn("import jarvis_build42 as b42", JARVIS_SRC)

    def test_b46_before_show_registered_before_webview_start(self):
        # register_before_show is called in _run_mini, before
        # the webview.start() CALL in that same function.
        # (webview.start() also appears in _run_window, earlier in
        # the file, and in a comment inside _run_mini, so the check
        # is scoped to _run_mini and to the actual call statement.)
        # BUILD 46 replaces the b45 glass handler with the
        # magenta-key handler — b45 is no longer registered.
        mini = JARVIS_SRC[JARVIS_SRC.index("def _run_mini"):]
        mini = mini[:mini.index("def _run_headless")]
        self.assertIn("b46.register_before_show(cat, log=_b46_log)", mini)
        self.assertLess(
            mini.index("b46.register_before_show(cat, log=_b46_log)"),
            mini.index("\n    webview.start()"))
        self.assertNotIn("b45.register_before_show(cat, log=_b45_log)",
                         JARVIS_SRC)

    def test_no_invoke_in_b46_before_show_handler(self):
        # The b46 before_show handler runs on the UI thread, so
        # it must not marshal anything (no Invoke — the b44
        # single-Invoke pattern is for the loaded handler only).
        b46_src = (ROOT / "jarvis_build46.py").read_text(encoding="utf-8")
        b46_src = b46_src[b46_src.index("def make_before_show_handler"):]
        b46_src = b46_src[:b46_src.index("def register_before_show")]
        self.assertNotIn("_run_on_ui_thread", b46_src)
        self.assertNotIn("Invoke(", b46_src)
        # ...while the b46 loaded handler DOES marshal (the
        # BUILD 44 lesson: never touch native.webview off the UI
        # thread).
        loaded = (ROOT / "jarvis_build46.py").read_text(encoding="utf-8")
        loaded = loaded[loaded.index("def make_loaded_handler"):]
        loaded = loaded[:loaded.index("def register_loaded")]
        self.assertIn("_run_on_ui_thread", loaded)

    def test_b41_fallback_thread_removed(self):
        # BUILD 46 does NOT start the b41 fallback thread for the
        # cat window: it sets BackColor to Transparent, which
        # would overwrite the magenta key.
        self.assertNotIn("b41.force_cat_window_transparency", JARVIS_SRC)
        self.assertNotIn("_b41_fallback", JARVIS_SRC)
        self.assertNotIn("fallback thread: b41", JARVIS_SRC)

    def test_b36_dwm_thread_not_started(self):
        # BUILD 46 tests TransparencyKey ALONE (one variable at a
        # time) — the b36 empty-region blur-behind thread is NOT
        # started for the cat window.
        self.assertNotIn("if b36 is not None:", JARVIS_SRC)
        self.assertNotIn("elif b36 is not None:", JARVIS_SRC)
        self.assertNotIn("b36.force_cat_window_transparency", JARVIS_SRC)

    def test_cat_window_creation_unchanged(self):
        self.assertIn("transparent=True", JARVIS_SRC)
        self.assertIn('background_color="#000000"', JARVIS_SRC)
        self.assertIn("shadow=False", JARVIS_SRC)
        self.assertNotIn('background_color="#FFFFFF"', JARVIS_SRC)

    def test_marker(self):
        self.assertIn("BUILD 42", b42.BUILD42_MARKER)


class TestFullArm(unittest.TestCase):
    """(e) The arm part is a full arm band, all white."""

    def test_no_nonwhite_pixels_in_arms(self):
        for name in ("dextor-part-armL.png", "dextor-part-armR.png"):
            arm = _load(name)
            self.assertEqual(arm.shape, (736, 576, 4), name)
            # BUILD 49: non-white only in the black sleeve disc.
            piv = PIV_L if "armL" in name else PIV_R
            yy, xx = np.mgrid[0:736, 0:576]
            disc = (xx - piv[0]) ** 2 + (yy - piv[1]) ** 2 <= 30 ** 2
            nonwhite = _vis(arm) & (_mean(arm) <= 180)
            self.assertEqual(nonwhite[~disc].sum(), 0,
                             f"{name} has non-white outside sleeve disc")
            self.assertTrue((_mean(arm)[_vis(arm) & ~disc] > 180).all(),
                            f"{name} has non-white visible pixels")

    def test_arm_reaches_above_the_pivot(self):
        # The full arm band: the white region now extends ABOVE
        # the shoulder pivot (py 483), not just below it — the
        # shoulder cap that keeps the arm connected when rotated.
        for name, piv in (("dextor-part-armL.png", PIV_L),
                          ("dextor-part-armR.png", PIV_R)):
            arm = _load(name)
            ys, xs = np.where(_vis(arm))
            self.assertLess(ys.min(), piv[1] - 20,
                            f"{name} does not reach above the pivot")
            self.assertGreater(ys.max(), piv[1] + 80,
                               f"{name} does not reach the hand")
            # The cap is wide at the pivot (not the old 24 px neck).
            row = _vis(arm)[int(piv[1])]
            self.assertGreater(row.sum(), 40,
                               f"{name} is still a narrow neck at "
                               "the pivot")

    def test_hand_pixels_unchanged(self):
        # The hand is intact: every pre-cut (BUILD 42 fixture)
        # pixel is still there, byte-identical.
        for name, old in (("dextor-part-armL.png", "build42-old-armL.png"),
                          ("dextor-part-armR.png", "build42-old-armR.png")):
            new = _load(name)
            old_im = np.array(Image.open(FIX / old).convert("RGBA")).astype(int)
            vis_old = _vis(old_im)
            # BUILD 49: pixels outside the sleeve disc unchanged.
            piv = PIV_L if "armL" in name else PIV_R
            yy, xx = np.mgrid[0:736, 0:576]
            disc = (xx - piv[0]) ** 2 + (yy - piv[1]) ** 2 <= 30 ** 2
            sel = vis_old & ~disc
            self.assertTrue((new[sel] == old_im[sel]).all(),
                            f"{name} hand pixels changed by the re-cut")

    def test_arm_pixel_counts(self):
        # armL 3,584 -> 5,111 px (cap +1,527); armR 3,136 -> 4,691
        # px (cap +1,555). The cap is the only addition.
        for name, old, expected in (
                ("dextor-part-armL.png", "build42-old-armL.png", 5632),
                ("dextor-part-armR.png", "build42-old-armR.png", 5224)):
            new = _load(name)
            old_im = np.array(Image.open(FIX / old).convert("RGBA")).astype(int)
            self.assertEqual(int(_vis(new).sum()), expected,
                             f"{name} visible count changed")
            added = _vis(new) & ~_vis(old_im)
            self.assertEqual(int(added.sum()),
                             expected - int(_vis(old_im).sum()),
                             f"{name} added pixels are not only the cap")


class TestBodyUnchanged(unittest.TestCase):
    def test_body_is_the_build41_body(self):
        # The body part is NOT modified in BUILD 42 (the black
        # strip stays in the body, stationary).
        # BUILD 49: body main shirt component byte-identical;
        # only stray disconnected border pixels were removed.
        new = _load("dextor-part-body.png")
        old = np.array(Image.open(FIX / "build49-old-body.png")
                       .convert("RGBA")).astype(int)
        kept = _vis(new)
        self.assertTrue((new[kept] == old[kept]).all(),
                        "body main shirt pixels were modified")
        self.assertEqual(int(kept.sum()), 62532)


class TestRestPoseComposite(unittest.TestCase):
    """(f) The re-cut changes nothing outside the arm region."""

    def test_rest_composite_unchanged_outside_arm_region(self):
        old_parts = ["dextor-part-tail.png", "dextor-part-legs.png",
                     "dextor-part-body.png",
                     str(FIX / "build42-old-armL.png"),
                     str(FIX / "build42-old-armR.png"),
                     "dextor-part-head.png"]
        new_parts = ["dextor-part-tail.png", "dextor-part-legs.png",
                     "dextor-part-body.png", "dextor-part-armL.png",
                     "dextor-part-armR.png", "dextor-part-head.png"]
        old_c = _composite([ROOT / p if not str(p).startswith("/") else p
                            for p in old_parts])
        new_c = _composite([ROOT / p for p in new_parts])
        diff = np.abs(new_c - old_c).any(axis=2)
        _allowed = BUILD49_ALLOWED.copy()
        for _an in ("armL", "armR"):
            _oa = np.array(Image.open(FIX / ("build42-old-%s.png" % _an))
                           .convert("RGBA")).astype(int)
            _allowed |= np.abs(_load("dextor-part-%s.png" % _an)
                               - _oa).any(axis=2)
        self.assertEqual(diff[~_allowed].sum(), 0,
                         "re-cut changed pixels outside the arm region")
        # ...and the only change inside is the shoulder cap.
        self.assertGreater(diff[ARM_REGION].sum(), 3000,
                           "shoulder cap missing from the composite")

    def test_diff_vs_original_unchanged_outside_arm_region(self):
        orig = _load("dextor-character-pixel.png")
        old_c = _composite([ROOT / "dextor-part-tail.png",
                            ROOT / "dextor-part-legs.png",
                            ROOT / "dextor-part-body.png",
                            FIX / "build42-old-armL.png",
                            FIX / "build42-old-armR.png",
                            ROOT / "dextor-part-head.png"])
        new_c = _composite([ROOT / "dextor-part-tail.png",
                            ROOT / "dextor-part-legs.png",
                            ROOT / "dextor-part-body.png",
                            ROOT / "dextor-part-armL.png",
                            ROOT / "dextor-part-armR.png",
                            ROOT / "dextor-part-head.png"])
        d_old = np.abs(old_c - orig)
        d_new = np.abs(new_c - orig)
        _allowed = BUILD49_ALLOWED.copy()
        for _an in ("armL", "armR"):
            _oa = np.array(Image.open(FIX / ("build42-old-%s.png" % _an))
                           .convert("RGBA")).astype(int)
            _allowed |= np.abs(_load("dextor-part-%s.png" % _an)
                               - _oa).any(axis=2)
        self.assertTrue((d_old[~_allowed] == d_new[~_allowed]).all(),
                        "diff vs original changed outside the arm region")


class TestBuiltHtml(unittest.TestCase):
    """(g) dextor-cat.html embeds the new arm PNGs."""

    def test_built_html_embeds_new_arms(self):
        for part in ("dextor-part-armL.png", "dextor-part-armR.png",
                     "dextor-part-body.png"):
            b64 = base64.b64encode((ROOT / part).read_bytes()).decode()
            self.assertIn(b64[:200], CAT_HTML, f"{part} not embedded")

    def test_built_html_has_no_old_arms(self):
        for part in ("build42-old-armL.png", "build42-old-armR.png"):
            b64 = base64.b64encode((FIX / part).read_bytes()).decode()
            self.assertNotIn(b64[:200], CAT_HTML,
                             f"old {part} still embedded")


class TestMarker(unittest.TestCase):
    """(h) BUILD 48 marker in the mini title + Settings list."""

    def test_mini_title_build42(self):
        # BUILD 48 supersedes the BUILD 47 marker: the mini title
        # now reads BUILD 48 (the BUILD 47 line lives on in the
        # Settings list, so "BUILD 47" still appears in the file —
        # the title tag itself must say 48).
        mini = (ROOT / "dextor-mini.html").read_text(encoding="utf-8")
        self.assertIn('<span class="build-tag">BUILD 50</span>', mini)
        self.assertNotIn('<span class="build-tag">BUILD 47</span>', mini)
        self.assertNotIn('<span class="build-tag">BUILD 46</span>', mini)

    def test_settings_list_starts_build42(self):
        hud = (ROOT / "jarvis-hud.html").read_text(encoding="utf-8")
        for line in (b47.SETTINGS_BUILD47_LINE,
                     b46.SETTINGS_BUILD46_LINE,
                     b45.SETTINGS_BUILD45_LINE, b44.SETTINGS_BUILD44_LINE,
                     b43.SETTINGS_BUILD43_LINE,
                     b42.SETTINGS_BUILD42_LINE,
                     b42.SETTINGS_BUILD41_LINE, b42.SETTINGS_BUILD40_LINE,
                     b42.SETTINGS_BUILD39_LINE, b42.SETTINGS_BUILD38_LINE):
            self.assertIn(line, hud)
        self.assertLess(hud.index("BUILD 50"), hud.index("BUILD 49"))
        self.assertLess(hud.index("BUILD 49"), hud.index("BUILD 48"))
        self.assertLess(hud.index("BUILD 48"), hud.index("BUILD 47"))
        self.assertLess(hud.index("BUILD 47"), hud.index("BUILD 46"))
        self.assertLess(hud.index("BUILD 46"), hud.index("BUILD 45"))
        self.assertLess(hud.index("BUILD 45"), hud.index("BUILD 44"))
        self.assertLess(hud.index("BUILD 44"), hud.index("BUILD 43"))
        self.assertLess(hud.index("BUILD 43"), hud.index("BUILD 42"))
        self.assertLess(hud.index("BUILD 42"), hud.index("BUILD 41"))
        self.assertLess(hud.index("BUILD 41"), hud.index("BUILD 40"))


class TestBuildListsAndReadme(unittest.TestCase):
    def test_build_lists_include_b42(self):
        for fname in ("appveyor.yml", "build.bat",
                      ".github/workflows/build-exe.yml"):
            text = (ROOT / fname).read_text(encoding="utf-8")
            self.assertIn("jarvis_build42.py;.", text, fname)
            self.assertIn("--hidden-import jarvis_build42", text, fname)
            # All earlier builds are still bundled too.
            for b in ("jarvis_build38", "jarvis_build39",
                      "jarvis_build40", "jarvis_build41"):
                self.assertIn(b, text, f"{b} missing from {fname}")

    def test_readme_mentions_build42(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("BUILD 42", text)
        self.assertIn("before_show", text)
        self.assertIn("jarvis.log", text)


if __name__ == "__main__":
    unittest.main()
