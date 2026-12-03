"""BUILD 33 tests — Settings window loads, tray Quit works in mini
mode, no connection-status announcements at startup.

Run:  python3 -m unittest discover -s tests -v
Covers: the b33 marker + import, the "#settings=1" hash flag in
jarvis-hud.html (IS_SETTINGS_WINDOW reads location.hash), the mini
quit path (app._on_quit = _quit_mini, shutdown before destroy, all
three windows destroyed), the silent startup briefing (no Gmail /
calendar connection lines), and jarvis_build33.py in the build
lists. No network, no windows created (pywebview is not started).
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jarvis
import jarvis_build21 as b21
import jarvis_build32 as b32
import jarvis_build33 as b33

ROOT = Path(__file__).resolve().parent.parent
HUD = (ROOT / "jarvis-hud.html").read_text(encoding="utf-8")
JARVIS_SRC = (ROOT / "jarvis.py").read_text(encoding="utf-8")


def _function_source(src, name):
    start = src.index("def %s" % name)
    indent = src[max(0, start - 8):start]
    indent = indent[indent.rfind("\n") + 1:]
    marker = "\n%sdef " % indent
    rest = src[start + 10:]
    end = rest.find(marker)
    return src[start:] if end == -1 else src[start:start + 10 + end]


class TestMarker(unittest.TestCase):
    def test_marker(self):
        self.assertIn("BUILD 33", b33.BUILD33_MARKER)

    def test_jarvis_imports_b33(self):
        self.assertIn("import jarvis_build33 as b33", JARVIS_SRC)

    def test_mini_quit_windows(self):
        self.assertEqual(b33.MINI_QUIT_WINDOWS, ("cat", "text", "settings"))


class TestSettingsHashFlag(unittest.TestCase):
    def test_hud_reads_location_hash(self):
        self.assertIn("location.hash", HUD)
        self.assertIn("IS_SETTINGS_WINDOW", HUD)

    def test_url_builder_uses_hash(self):
        url = b32.settings_window_url("file:///C:/x/jarvis-hud.html")
        self.assertEqual(url, "file:///C:/x/jarvis-hud.html#settings=1")
        self.assertNotIn("?settings=1", url)


class TestMiniQuit(unittest.TestCase):
    def _mini_source(self):
        return _function_source(JARVIS_SRC, "_run_mini")

    def test_mini_sets_on_quit(self):
        self.assertIn("app._on_quit = _quit_mini", self._mini_source())

    def test_quit_mini_shuts_down_first(self):
        src = self._mini_source()
        quit_at = src.index("def _quit_mini():")
        shut_at = src.index("app.shutdown()", quit_at)
        destroy_at = src.index("_w.destroy()", quit_at)
        self.assertLess(shut_at, destroy_at)

    def test_quit_mini_destroys_all_three_windows(self):
        src = self._mini_source()
        quit_at = src.index("def _quit_mini():")
        block = src[quit_at:quit_at + 800]
        self.assertIn("cat, text", block)
        self.assertIn('_settings_window', block)
        self.assertIn("_w.destroy()", block)


class TestSilentStartupBriefing(unittest.TestCase):
    def test_gmail_line_silent_when_not_connected(self):
        self.assertEqual(b21.gmail_briefing_line(None), "")
        self.assertEqual(b21.gmail_briefing_line({"connected": False}), "")

    def test_gmail_line_silent_when_no_mail(self):
        self.assertEqual(
            b21.gmail_briefing_line(
                {"connected": True, "ok": True, "messages": []}), "")
        self.assertEqual(
            b21.gmail_briefing_line(
                {"connected": True, "ok": False, "messages": [],
                 "error": "boom"}), "")

    def test_gmail_line_reports_real_mail(self):
        line = b21.gmail_briefing_line(
            {"connected": True, "ok": True,
             "messages": [{"subject": "Whop payout update"}]})
        self.assertIn("Whop payout update", line)

    def test_briefing_has_no_connection_lines(self):
        text = b21.build_startup_briefing(
            "last work", ["Upload the Canva pack"], ["Call Ali"],
            "", {"connected": False}, when_str="Thursday 03 December 2026")
        self.assertNotIn("not connected", text.lower())
        self.assertNotIn("gmail", text.lower())
        self.assertIn("Upload the Canva pack", text)

    def test_startup_briefing_only_mentions_meetings_when_fetched(self):
        src = _function_source(JARVIS_SRC, "startup_briefing")
        self.assertIn('if res.get("ok"):', src)
        self.assertNotIn("Calendar not connected yet", src)


class TestBuildLists(unittest.TestCase):
    def test_build33_in_build_lists(self):
        for fname in ("appveyor.yml", "build.bat"):
            text = (ROOT / fname).read_text(encoding="utf-8")
            self.assertIn('jarvis_build33.py;.', text, fname)
            self.assertIn("--hidden-import jarvis_build33", text, fname)


if __name__ == "__main__":
    unittest.main()
