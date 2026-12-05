"""BUILD 40 tests — visible build marker.

Faizan downloaded the BUILD 39 link but still saw the old
behaviour, and the file size (136 MB) is the same for old and
new builds while the Settings list topped out at BUILD 32, so
there was no way to tell which exe was running. BUILD 40 puts
the build number in the UI (mini title + Settings list top).
"""
import unittest
from pathlib import Path

import jarvis_build40 as b40

ROOT = Path(__file__).resolve().parent.parent


class TestMiniTitleShowsBuild40(unittest.TestCase):
    # BUILD 41 supersedes the BUILD 40 marker: the mini title now
    # reads BUILD 41 (the BUILD 40 line lives on in the Settings
    # list and in the BUILD 41 comment, so "BUILD 40" still
    # appears in the file — the title tag itself must say 41).
    def test_title_has_build40_tag(self):
        mini = (ROOT / "dextor-mini.html").read_text(encoding="utf-8")
        self.assertIn('<span class="build-tag">BUILD 41</span>', mini)
        self.assertIn(b40.MINI_TITLE_CLASS, mini)
        self.assertNotIn('<span class="build-tag">BUILD 40</span>', mini)
        # The scrollbar fix from BUILD 39 is still there.
        self.assertIn("overflow-x: hidden", mini)
        self.assertIn("overflow-wrap: anywhere", mini)
        # Reply area, input and SEND still there.
        self.assertIn('id="reply"', mini)
        self.assertIn('id="cmdInput"', mini)
        self.assertIn(">SEND<", mini)


class TestSettingsListShowsLatestBuilds(unittest.TestCase):
    def test_settings_starts_with_build40(self):
        hud = (ROOT / "jarvis-hud.html").read_text(encoding="utf-8")
        self.assertIn(b40.SETTINGS_BUILD40_LINE, hud)
        self.assertIn(b40.SETTINGS_BUILD39_LINE, hud)
        self.assertIn(b40.SETTINGS_BUILD38_LINE, hud)
        # BUILD 40 comes before BUILD 32 in the list (newest first).
        self.assertLess(hud.index("BUILD 40"), hud.index("BUILD 32"))


class TestBuild40InBuilders(unittest.TestCase):
    def test_builders_include_build40(self):
        for name in ("appveyor.yml", "build.bat",
                     ".github/workflows/build-exe.yml"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn("jarvis_build40", text, name)
            # BUILD 38 + 39 are still bundled too (all fixes).
            self.assertIn("jarvis_build38", text, name)
            self.assertIn("jarvis_build39", text, name)
            self.assertIn("dextor-mini.html", text, name)

    def test_marker(self):
        self.assertIn("BUILD 40", b40.BUILD40_MARKER)


if __name__ == "__main__":
    unittest.main()
