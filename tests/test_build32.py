"""BUILD 32 tests — Settings in its own window, opened on startup.

Run:  python3 -m unittest discover -s tests -v
Covers: the "#settings=1" window URL (build + detect), the
settings_auto_open flag (default ON, saved False respected, string
values from a hand-edited config), one Settings window only (open
again = focus, never a second window), and Back closing only the
Settings window — never quitting Dextor, never closing the cat or
text windows. Plus wiring checks: jarvis.py and jarvis-hud.html
carry the new methods, flag and checkbox. No network, no windows
created (pywebview is not started here).
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jarvis
import jarvis_build32 as b32

ROOT = Path(__file__).resolve().parent.parent
HUD = (ROOT / "jarvis-hud.html").read_text(encoding="utf-8")
JARVIS_SRC = (ROOT / "jarvis.py").read_text(encoding="utf-8")


class TestMarker(unittest.TestCase):
    def test_marker(self):
        self.assertIn("BUILD 32", b32.BUILD32_MARKER)
        self.assertIn("SETTINGS", b32.BUILD32_MARKER)


class TestSettingsWindowUrl(unittest.TestCase):
    def test_appends_flag_as_hash(self):
        # BUILD 33: hash fragment, not a query — a file:// URL with
        # "?settings=1" fails to load (ERR_FILE_NOT_FOUND).
        url = b32.settings_window_url("file:///x/jarvis-hud.html")
        self.assertEqual(url, "file:///x/jarvis-hud.html#settings=1")

    def test_existing_query_keeps_hash_flag(self):
        url = b32.settings_window_url("file:///x/jarvis-hud.html?x=1")
        self.assertEqual(url, "file:///x/jarvis-hud.html?x=1#settings=1")

    def test_already_flagged_is_unchanged(self):
        url = "file:///x/jarvis-hud.html#settings=1"
        self.assertEqual(b32.settings_window_url(url), url)
        old = "file:///x/jarvis-hud.html?settings=1"
        self.assertEqual(b32.settings_window_url(old), old)

    def test_empty_is_empty(self):
        self.assertEqual(b32.settings_window_url(""), "")

    def test_detects_settings_window(self):
        self.assertTrue(b32.is_settings_window_url(
            "file:///x/jarvis-hud.html#settings=1"))
        # Old query form is still detected (backward compatibility).
        self.assertTrue(b32.is_settings_window_url(
            "file:///x/jarvis-hud.html?settings=1"))
        self.assertTrue(b32.is_settings_window_url(
            "file:///x/jarvis-hud.html?x=1&settings=1"))

    def test_plain_hud_is_not_settings_window(self):
        self.assertFalse(b32.is_settings_window_url(
            "file:///x/jarvis-hud.html"))
        self.assertFalse(b32.is_settings_window_url(""))
        self.assertFalse(b32.is_settings_window_url(None))

    def test_flag_in_path_is_not_a_flag(self):
        # "settings=1" as a folder name must not count.
        self.assertFalse(b32.is_settings_window_url(
            "file:///settings=1/jarvis-hud.html"))
        self.assertFalse(b32.is_settings_window_url(
            "file:///x/jarvis-hud.html#settings=1x"))


class TestAutoOpenFlag(unittest.TestCase):
    def test_missing_flag_defaults_on(self):
        self.assertTrue(b32.should_auto_open_settings({}))
        self.assertTrue(b32.should_auto_open_settings(None))

    def test_saved_false_is_respected(self):
        self.assertFalse(b32.should_auto_open_settings(
            {"settings_auto_open": False}))

    def test_saved_true_is_on(self):
        self.assertTrue(b32.should_auto_open_settings(
            {"settings_auto_open": True}))

    def test_string_values_from_hand_edited_config(self):
        self.assertTrue(b32.coerce_settings_auto_open("true"))
        self.assertFalse(b32.coerce_settings_auto_open("false"))
        self.assertTrue(b32.coerce_settings_auto_open("1"))
        self.assertFalse(b32.coerce_settings_auto_open("0"))
        self.assertTrue(b32.coerce_settings_auto_open(None))
        self.assertFalse(b32.coerce_settings_auto_open(None, default=False))

    def test_non_dict_config_is_default(self):
        self.assertTrue(b32.should_auto_open_settings("nope"))


class TestOneWindowOnly(unittest.TestCase):
    def test_open_again_focuses(self):
        self.assertEqual(b32.open_settings_decision(True), "focus")

    def test_first_open_creates(self):
        self.assertEqual(b32.open_settings_decision(False), "create")

    def test_decision_never_quits(self):
        self.assertNotIn(b32.open_settings_decision(True), ("quit", "exit"))
        self.assertNotIn(b32.open_settings_decision(False), ("quit", "exit"))


class TestCloseAction(unittest.TestCase):
    def test_back_in_settings_window_closes_window(self):
        self.assertEqual(b32.settings_close_action(True), "close_window")

    def test_back_in_hud_panel_closes_panel_only(self):
        self.assertEqual(b32.settings_close_action(False), "close_panel")

    def test_close_never_quits_dextor(self):
        self.assertNotIn(b32.settings_close_action(True), ("quit", "exit"))
        self.assertNotIn(b32.settings_close_action(False), ("quit", "exit"))


class TestWindowSize(unittest.TestCase):
    def test_size_fits_settings_panel(self):
        width, height = b32.settings_window_size()
        # The panel is min(520px, 92vw) wide — the window is wider.
        self.assertGreaterEqual(width, 560)
        self.assertGreaterEqual(height, 700)


class TestWiring(unittest.TestCase):
    def test_jarvis_has_open_and_close_settings(self):
        self.assertIn("def native_open_settings", JARVIS_SRC)
        self.assertIn("def native_close_settings_window", JARVIS_SRC)
        self.assertIn("_create_settings_window", JARVIS_SRC)
        self.assertIn("_maybe_auto_open_settings", JARVIS_SRC)

    def test_jarvis_wires_flag_in_config(self):
        self.assertIn('"settings_auto_open": True', JARVIS_SRC)
        self.assertIn("settings_auto_open", JARVIS_SRC)

    def test_jarvis_imports_build32(self):
        self.assertIsNotNone(jarvis.b32)
        self.assertIn("BUILD 32", jarvis.b32.BUILD32_MARKER)

    def test_mini_still_default_no_full_hud_on_startup(self):
        # BUILD 26 settled: plain double-click opens mini only.
        self.assertIn("mini is the default", JARVIS_SRC.lower())

    def test_hud_has_settings_window_mode(self):
        self.assertIn("IS_SETTINGS_WINDOW", HUD)
        self.assertIn("settingsAutoOpenChk", HUD)
        self.assertIn("native_open_settings", HUD)
        self.assertIn("native_close_settings_window", HUD)
        self.assertIn("BUILD 32", HUD)


class TestCatWindowTransparent(unittest.TestCase):
    """BUILD 32 — cat window must be transparent (Faizan, 2026-12-03):
    BUILD 31's mini cat window opened as a solid WHITE box and the
    white cat was invisible against it. The cat page itself is
    already transparent (dextor-cat.html: background: transparent,
    WebGLRenderer alpha + clear color 0) — the pywebview window was
    created without transparent=True, so the window stayed opaque.
    The text window keeps its own dark panel, so it is untouched."""

    def test_cat_window_created_transparent(self):
        self.assertIn("transparent=True", JARVIS_SRC)
        cat = JARVIS_SRC[JARVIS_SRC.index('create_window("Dextor"'):]
        self.assertIn("transparent=True",
                      cat[:cat.index("js_api=api")])

    def test_cat_page_is_transparent(self):
        cat_html = (ROOT / "dextor-cat.html").read_text(encoding="utf-8")
        self.assertIn("background: transparent", cat_html)
        # BUILD 50 regression guard: BUILD 49's opaque magenta
        # clear showed a solid magenta box on Faizan's PC
        # (2026-12-15) — canvas pixels are not
        # TransparencyKey-keyed. Transparent clear only.
        self.assertIn("alpha: true", cat_html)
        self.assertIn("renderer.setClearColor(0x000000, 0);",
                      cat_html)
        self.assertNotIn("KEY_MODE", cat_html)
        self.assertNotIn("0xff00ff", cat_html)


if __name__ == "__main__":
    unittest.main()
