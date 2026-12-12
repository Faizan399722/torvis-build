"""BUILD 36 tests — truly transparent cat window (DWM forced),
no pop on teleport arrival, fully autonomous movement (click
hook removed).

Run:  python3 -m unittest discover -s tests -v
Covers: the b36 marker + DWM constants, force_window_transparency
(mocked dwmapi/gdi32: both DWM calls, empty blur region, failure
paths, non-Windows guard), force_cat_window_transparency (retries
until the window appears, gives up when it never does), the
jarvis.py wiring (b36 import, black background_color on the cat
window, the DWM thread, no pop() on teleport, portalOut() kept,
click hook gone, _react_to_button/_auto_climb_button kept), the
pywebview version pin, and jarvis_build36.py in the build lists.
No network, no windows, no real Win32 calls.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jarvis  # noqa: F401  (importing jarvis must keep working)
import jarvis_build36 as b36

ROOT = Path(__file__).resolve().parent.parent
JARVIS_SRC = (ROOT / "jarvis.py").read_text(encoding="utf-8")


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


class TestMarkerAndConstants(unittest.TestCase):
    def test_marker(self):
        self.assertIn("BUILD 36", b36.BUILD36_MARKER)
        self.assertIn("TRANSPARENT", b36.BUILD36_MARKER)

    def test_dwm_constants(self):
        # dwmapi.h values — the DWM calls must use these exact numbers.
        self.assertEqual(b36.DWMWA_SYSTEMBACKDROP_TYPE, 38)
        self.assertEqual(b36.DWMSBT_NONE, 1)
        self.assertEqual(b36.DWM_BB_ENABLE, 0x00000001)
        self.assertEqual(b36.DWM_BB_BLURREGION, 0x00000002)
        self.assertEqual(b36.DWM_BB_ENABLE | b36.DWM_BB_BLURREGION, 0x3)

    def test_cat_window_title(self):
        self.assertEqual(b36.CAT_WINDOW_TITLE, "Dextor")

    def test_blurbehind_struct_fields(self):
        bb = b36._DWMBlurBehind()
        bb.dwFlags = b36.DWM_BB_ENABLE | b36.DWM_BB_BLURREGION
        bb.fEnable = True
        bb.hRgnBlur = 12345
        bb.fTransitionOnMaximized = False
        self.assertEqual(bb.dwFlags, 0x3)
        self.assertTrue(bb.fEnable)
        self.assertEqual(bb.hRgnBlur, 12345)
        self.assertFalse(bb.fTransitionOnMaximized)


class TestForceWindowTransparency(unittest.TestCase):
    def test_success_calls_both_dwm_apis(self):
        dwm = FakeDwmapi()
        gdi = FakeGdi32()
        self.assertTrue(b36.force_window_transparency(
            999, dwmapi=dwm, gdi32=gdi))
        # Backdrop NONE (attr 38), size of a c_int.
        self.assertEqual(dwm.set_attr_calls, [(999, 38, 4)])
        # Empty blur region: CreateRectRgn(0, 0, -1, -1).
        self.assertEqual(gdi.region_calls, [(0, 0, -1, -1)])
        self.assertEqual(dwm.blur_calls, [999])

    def test_no_hwnd_returns_false(self):
        self.assertFalse(b36.force_window_transparency(
            0, dwmapi=FakeDwmapi(), gdi32=FakeGdi32()))
        self.assertFalse(b36.force_window_transparency(
            None, dwmapi=FakeDwmapi(), gdi32=FakeGdi32()))

    def test_dwm_failure_returns_false(self):
        dwm = FakeDwmapi()
        dwm.fail = True
        self.assertFalse(b36.force_window_transparency(
            999, dwmapi=dwm, gdi32=FakeGdi32()))

    def test_non_windows_without_injection_returns_false(self):
        # This suite runs on Linux: with no injected handles there
        # is no Win32 to call, so it must return False, not raise.
        if sys.platform != "win32":
            self.assertFalse(b36.force_window_transparency(999))


class TestForceCatWindowTransparency(unittest.TestCase):
    def test_retries_until_window_appears(self):
        dwm = FakeDwmapi()
        gdi = FakeGdi32()
        seen = {"n": 0, "sleeps": 0}

        def fake_find(cls, title):
            seen["n"] += 1
            self.assertEqual(title, "Dextor")
            return 0 if seen["n"] < 3 else 777

        def fake_sleep(seconds):
            seen["sleeps"] += 1

        self.assertTrue(b36.force_cat_window_transparency(
            find_window=fake_find, dwmapi=dwm, gdi32=gdi,
            attempts=10, delay=0, sleep=fake_sleep))
        self.assertEqual(seen["n"], 3)
        self.assertEqual(seen["sleeps"], 2)
        self.assertEqual(dwm.blur_calls, [777])

    def test_gives_up_when_window_never_appears(self):
        dwm = FakeDwmapi()
        gdi = FakeGdi32()
        seen = {"n": 0}

        def never_find(cls, title):
            seen["n"] += 1
            return 0

        self.assertFalse(b36.force_cat_window_transparency(
            find_window=never_find, dwmapi=dwm, gdi32=gdi,
            attempts=3, delay=0, sleep=lambda s: None))
        self.assertEqual(seen["n"], 3)
        self.assertEqual(dwm.blur_calls, [])

    def test_non_windows_without_injection_returns_false(self):
        if sys.platform != "win32":
            self.assertFalse(b36.force_cat_window_transparency(
                attempts=1, delay=0, sleep=lambda s: None))


class TestJarvisWiring(unittest.TestCase):
    def test_imports_b36(self):
        self.assertIn("import jarvis_build36 as b36", JARVIS_SRC)

    def test_cat_window_black_background(self):
        # background_color defaults to white in pywebview; the cat
        # window must be black (the DWM transparent key), never white.
        self.assertIn('background_color="#000000"', JARVIS_SRC)
        self.assertNotIn('background_color="#FFFFFF"', JARVIS_SRC)
        self.assertNotIn("background_color='#FFFFFF'", JARVIS_SRC)

    def test_dwm_thread_started_in_mini(self):
        # BUILD 46/48: the b41 transparency thread is NOT started
        # (it sets BackColor to Transparent, which would
        # overwrite the magenta key); the BUILD 36 DWM-only thread
        # (empty-region blur-behind) is NOT started either — BUILD
        # 46 tests TransparencyKey ALONE, one variable at a time,
        # and BUILD 48 keeps it that way (it reverts BUILD 47
        # candidate (a) after Faizan's 2026-12-11 test failure —
        # no WS_EX_COMPOSITED, no DWM thread).
        # (The b36 module stays in the repo and its import stays;
        # only the thread is skipped.)
        self.assertNotIn("b41.force_cat_window_transparency", JARVIS_SRC)
        self.assertNotIn("_b41_fallback", JARVIS_SRC)
        self.assertNotIn("if b36 is not None:", JARVIS_SRC)
        self.assertNotIn("elif b36 is not None:", JARVIS_SRC)
        self.assertNotIn("b36.force_cat_window_transparency", JARVIS_SRC)
        self.assertNotIn('kwargs={"title": "Dextor"}', JARVIS_SRC)

    def test_no_pop_on_teleport(self):
        # The only pop() call site was the _teleport loop; it is gone.
        self.assertNotIn('evaluate_js("pop()")', JARVIS_SRC)
        # The departure (sink into the portal) is unchanged.
        self.assertIn('evaluate_js("portalOut()")', JARVIS_SRC)

    def test_click_hook_removed(self):
        # No low-level mouse hook is installed any more, so no click
        # can move Dextor (or wake him by clicking).
        self.assertNotIn("SetWindowsHookExW", JARVIS_SRC)
        self.assertNotIn("WH_MOUSE_LL", JARVIS_SRC)
        self.assertNotIn("_button_watch", JARVIS_SRC)
        self.assertNotIn("target=_button_watch", JARVIS_SRC)
        self.assertNotIn("_mouse_hook", JARVIS_SRC)

    def test_autonomous_climb_kept(self):
        # _react_to_button and _auto_climb_button stay: Dextor still
        # climbs onto buttons ON HIS OWN WILL via the roam loop.
        self.assertIn("def _react_to_button(self, button, x, y, rect)",
                      JARVIS_SRC)
        self.assertIn("def _auto_climb_button(self)", JARVIS_SRC)
        self.assertIn("self._react_to_button(button, x, y, rect)",
                      JARVIS_SRC)
        self.assertIn("api._auto_climb_button()", JARVIS_SRC)

    def test_pop_function_kept_in_cat_page(self):
        src = (ROOT / "dextor-cat.src.html").read_text(encoding="utf-8")
        self.assertIn("function pop()", src)


class TestPywebviewPin(unittest.TestCase):
    def test_pywebview_pinned_to_transparent_version(self):
        req = (ROOT / "requirements.txt").read_text(encoding="utf-8")
        self.assertIn("pywebview>=6.2.1", req)
        self.assertNotIn("pywebview>=4.4", req)


class TestBuildLists(unittest.TestCase):
    def test_build36_in_build_lists(self):
        for fname in ("appveyor.yml", "build.bat"):
            text = (ROOT / fname).read_text(encoding="utf-8")
            self.assertIn("jarvis_build36.py;.", text, fname)
            self.assertIn("--hidden-import jarvis_build36", text, fname)


if __name__ == "__main__":
    unittest.main()
