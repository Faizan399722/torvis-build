"""BUILD 39 — REPLY-BOX HORIZONTAL SCROLLBAR REMOVED.

Faizan (2026-12-04) sent a screenshot of the mini text window
(D.E.X.T.O.R.) with a horizontal bar circled in blue between the
title and the "Type a command, Sir..." input. He said: remove the
highlighted thing, it is not needed.

What it was: the REPLY BOX's horizontal scrollbar. In
dextor-mini.html the reply area (<div id="reply">) had
`overflow: auto`, so whenever a long line overflowed sideways
(a long reply with no spaces, or a long word), WebView2 drew a
white horizontal scrollbar at the bottom of the reply box.
That white bar was the circled element.

Fix (in dextor-mini.html, #reply CSS only):
* `overflow-x: hidden` — no horizontal scrollbar, ever.
* `overflow-y: auto` — vertical scrolling still works when the
  reply is longer than the box.
* `overflow-wrap: anywhere` + `word-break: break-word` — long
  lines/words wrap onto the next line instead of overflowing
  sideways, so nothing is ever cut off.
* A thin cyan vertical scrollbar (6px, rgba(0,229,255,.45))
  replaces the default white one, to match the theme.
The reply TEXT itself is unchanged — it still shows in the same
box, and the greeting, the input and the SEND button are untouched.

Faizan picked "Alag build mein karo" (separate build) on
2026-12-05, so this fix is its own build (BUILD 39), not folded
into BUILD 38. BUILD 38 (arm re-cut + idle fix) is unaffected.

Pure-logic module: no imports with side effects, no windows.
The constants below describe the fixed #reply CSS, so tests can
import them instead of hard-coding the rules.
"""

BUILD39_MARKER = ("BUILD 39 — REPLY-BOX HORIZONTAL SCROLLBAR REMOVED "
                  "(overflow-x hidden, long lines wrap, thin cyan "
                  "vertical scrollbar)")

# The #reply CSS rules the fix requires (exact substrings).
REPLY_OVERFLOW_X = "overflow-x: hidden"
REPLY_OVERFLOW_Y = "overflow-y: auto"
REPLY_OVERFLOW_WRAP = "overflow-wrap: anywhere"
REPLY_WORD_BREAK = "word-break: break-word"
# The old rule that caused the white horizontal scrollbar. It
# must NOT appear in the #reply rule any more (a bare
# "overflow: auto" would re-enable horizontal scrolling).
REPLY_OLD_OVERFLOW = "overflow: auto"
# Thin cyan vertical scrollbar (WebKit pseudo-elements).
SCROLLBAR_WIDTH = "#reply::-webkit-scrollbar"
SCROLLBAR_WIDTH_VALUE = "width: 6px"
SCROLLBAR_THUMB = "#reply::-webkit-scrollbar-thumb"
SCROLLBAR_THUMB_VALUE = "rgba(0,229,255,.45)"
