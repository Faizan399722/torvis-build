"""BUILD 40 — VISIBLE BUILD MARKER (so the running build is obvious).

Faizan (2026-12-05) downloaded the BUILD 39 link I sent but still
saw the white background and the old behaviour, and said it was my
fault for sending the wrong link. The file size (136 MB) is the
same for the old and the new builds, and the Settings window's
hardcoded build list topped out at BUILD 32, so there was NO way
to tell which exe was actually running. That ambiguity is what
this build fixes.

Changes (all cosmetic / diagnostic — the BUILD 38 + BUILD 39
fixes are untouched and still in this build):
* dextor-mini.html: the mini text box title now reads
  "D.E.X.T.O.R. BUILD 40" (gold title + cyan build tag), so the
  running build is visible at a glance. If it does not say
  BUILD 40, it is an old exe — delete all old exes and run only
  the fresh download.
* jarvis-hud.html: the Settings build-notes list now starts with
  BUILD 40, BUILD 39 and BUILD 38 at the top (newest first), so
  the Settings window also shows the running build.
* The cat window transparency fix from BUILD 36 (black
  background_color + DWM blur-behind thread) is unchanged.

Pure-logic module: no imports with side effects, no windows.
"""

BUILD40_MARKER = ("BUILD 40 — VISIBLE BUILD MARKER (mini title + "
                  "Settings list show the running build)")

# The exact strings the UI must show.
MINI_TITLE_BUILD_TAG = "BUILD 40"
MINI_TITLE_CLASS = "build-tag"
SETTINGS_BUILD40_LINE = "BUILD 40"
SETTINGS_BUILD39_LINE = "BUILD 39"
SETTINGS_BUILD38_LINE = "BUILD 38"
