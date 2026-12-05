"""BUILD 39 tests — reply-box horizontal scrollbar removed.

Faizan circled a white horizontal bar in the mini text window
and asked to remove it. It was the reply box's horizontal
scrollbar (dextor-mini.html #reply had `overflow: auto`, so a
long line drew a white horizontal scrollbar in WebView2).
Fix: overflow-x hidden, long lines wrap, vertical scroll only
when needed, thin cyan vertical scrollbar. The reply text
itself is unchanged.
"""
import re
import unittest
from pathlib import Path

import jarvis_build39 as b39

ROOT = Path(__file__).resolve().parent.parent
MINI = ROOT / "dextor-mini.html"


def _reply_rule(html):
    """The main #reply { ... } CSS rule (not the comment above it,
    not the ::-webkit-scrollbar pseudo-element rules)."""
    m = re.search(r"#reply\s*\{[^}]*\}", html)
    assert m, "no #reply CSS rule found in dextor-mini.html"
    return m.group(0)


class TestReplyScrollbarRemoved(unittest.TestCase):
    def setUp(self):
        self.html = MINI.read_text(encoding="utf-8")
        self.rule = _reply_rule(self.html)

    def test_no_horizontal_scrollbar(self):
        self.assertIn(b39.REPLY_OVERFLOW_X, self.rule)

    def test_vertical_scroll_still_works(self):
        self.assertIn(b39.REPLY_OVERFLOW_Y, self.rule)

    def test_long_lines_wrap(self):
        self.assertIn(b39.REPLY_OVERFLOW_WRAP, self.rule)
        self.assertIn(b39.REPLY_WORD_BREAK, self.rule)

    def test_old_bare_overflow_auto_gone_from_rule(self):
        # A bare "overflow: auto" in the #reply rule would bring
        # the horizontal scrollbar back. (The word appears in the
        # comment above the rule; that is fine, so check the rule
        # only, not the whole file.)
        self.assertNotIn(b39.REPLY_OLD_OVERFLOW, self.rule)

    def test_thin_cyan_vertical_scrollbar(self):
        self.assertIn(b39.SCROLLBAR_WIDTH, self.html)
        self.assertIn(b39.SCROLLBAR_WIDTH_VALUE, self.html)
        self.assertIn(b39.SCROLLBAR_THUMB, self.html)
        self.assertIn(b39.SCROLLBAR_THUMB_VALUE, self.html)


class TestReplyBoxStillWorks(unittest.TestCase):
    def test_reply_area_and_input_untouched(self):
        html = MINI.read_text(encoding="utf-8")
        # Reply area, input and SEND button still there.
        self.assertIn('id="reply"', html)
        self.assertIn('id="cmdInput"', html)
        self.assertIn("Type a command", html)
        self.assertIn(">SEND<", html)
        # Greeting and the reply-writing code still there.
        self.assertIn("Good evening, Sir", html)
        self.assertIn("$(\"reply\").textContent", html)
        # No element was removed to "fix" the bar.
        self.assertIn('class="title"', html)
        self.assertIn("D.E.X.T.O.R.", html)


class TestBuild39InBuilders(unittest.TestCase):
    def test_builders_include_build39_and_mini(self):
        for name in ("appveyor.yml", "build.bat",
                     ".github/workflows/build-exe.yml"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn("jarvis_build39", text, name)
            self.assertIn("dextor-mini.html", text, name)

    def test_marker(self):
        self.assertIn("BUILD 39", b39.BUILD39_MARKER)
        self.assertIn("SCROLLBAR", b39.BUILD39_MARKER)


if __name__ == "__main__":
    unittest.main()
