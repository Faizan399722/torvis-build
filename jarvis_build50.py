"""BUILD 50 — magenta box revert (transparent clear restored).

Faizan tested BUILD 49 on his PC (2026-12-15) and sent a
screenshot: a solid magenta rectangle around the character.
Cause: BUILD 49 changed the cat page clear in the exe
(file://) to alpha:false + opaque magenta clear, assuming
the WinForms TransparencyKey would remove canvas magenta
pixels. It does NOT — WebView2 canvas pixels are not
TransparencyKey-keyed. Transparency in BUILD 46-48 worked
because canvas alpha 0 let the form's magenta show through
and THAT was keyed. Opaque magenta canvas = visible magenta
box.

BUILD 50 reverts the cat page to the BUILD 48 clear exactly:
WebGLRenderer alpha:true always, setClearColor(0x000000, 0),
no KEY_MODE. Everything else from BUILD 49 stays: brain
settings/move commands, black sleeve hands blend, stray
border pixels removed from the body part (the tail-trail
root-cause fix), black silhouette outline 6 texels, size
unchanged. NEVER reintroduce an opaque key-colour clear.

Pure-logic marker module, following the jarvis_build49.py
pattern. No windows, no I/O.
"""

BUILD50_MARKER = ("BUILD 50 — MAGENTA BOX REVERT (BUILD 49's "
                  "opaque magenta canvas clear showed a solid "
                  "magenta box on Faizan's PC, screenshot "
                  "2026-12-15 — canvas pixels are not "
                  "TransparencyKey-keyed; back to BUILD 48 "
                  "transparent clear alpha:true, "
                  "setClearColor(0x000000, 0), no KEY_MODE) + "
                  "all BUILD 49 fixes kept (settings/move "
                  "commands, hands blend, tail border pixels "
                  "removed, black outline 6 texels, size "
                  "unchanged) — transparency proof is "
                  "Faizan's PC screenshot")

MINI_TITLE_BUILD_TAG = "BUILD 50"
SETTINGS_BUILD50_LINE = "BUILD 50"
SETTINGS_BUILD49_LINE = "BUILD 49"
