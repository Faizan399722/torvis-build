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
import jarvis_build42 as b42
import jarvis_build43 as b43
import jarvis_build44 as b44
import jarvis_build45 as b45
import jarvis_build46 as b46
import jarvis_build47 as b47
import jarvis_build48 as b48

ROOT = Path(__file__).resolve().parent.parent


class TestMiniTitleShowsBuild40(unittest.TestCase):
    # BUILD 48 supersedes the BUILD 47 marker: the mini title now
    # reads BUILD 48 (the BUILD 47 line lives on in the Settings
    # list, so "BUILD 47" still appears in the file — the title
    # tag itself must say 48).
    def test_title_has_build40_tag(self):
        mini = (ROOT / "dextor-mini.html").read_text(encoding="utf-8")
        self.assertIn('<span class="build-tag">BUILD 50</span>', mini)
        self.assertIn(b40.MINI_TITLE_CLASS, mini)
        self.assertNotIn('<span class="build-tag">BUILD 47</span>', mini)
        self.assertNotIn('<span class="build-tag">BUILD 46</span>', mini)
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
        # BUILD 48 tops the list, then 47, 46, 45, 44, 43, 42, 41, 40, 39, 38 (newest first).
        self.assertIn(b48.SETTINGS_BUILD48_LINE, hud)
        self.assertIn(b47.SETTINGS_BUILD47_LINE, hud)
        self.assertIn(b46.SETTINGS_BUILD46_LINE, hud)
        self.assertIn(b45.SETTINGS_BUILD45_LINE, hud)
        self.assertIn(b44.SETTINGS_BUILD44_LINE, hud)
        self.assertIn(b43.SETTINGS_BUILD43_LINE, hud)
        self.assertIn(b42.SETTINGS_BUILD42_LINE, hud)
        self.assertIn(b42.SETTINGS_BUILD41_LINE, hud)
        self.assertIn(b40.SETTINGS_BUILD40_LINE, hud)
        self.assertIn(b40.SETTINGS_BUILD39_LINE, hud)
        self.assertIn(b40.SETTINGS_BUILD38_LINE, hud)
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
        self.assertLess(hud.index("BUILD 40"), hud.index("BUILD 39"))
        self.assertLess(hud.index("BUILD 39"), hud.index("BUILD 38"))
        # BUILD 48/47 come before BUILD 32 in the list (newest first).
        self.assertLess(hud.index("BUILD 47"), hud.index("BUILD 32"))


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
