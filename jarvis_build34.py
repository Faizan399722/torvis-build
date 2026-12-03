"""BUILD 34 — DEXTOR: SELF-CONTAINED CAT PAGE (THE CHARACTER RENDERS).

Faizan ran the BUILD 33 exe and the character was VANISHED (no
white box any more — the window is transparent now — but no cat
either), and he could not send a message. Diagnosis (2026-12-03):
the cat page (dextor-cat.html) loaded three.min.js + the 7 part
PNGs through relative file:// URLs from PyInstaller's _MEIPASS
temp dir, and the exe's WebView2 fails to load those — so the
scene never draws. Proof by contrast: the text box works because
dextor-mini.html is fully self-contained (zero external files),
and the in-chat widget renders because it inlines three.min.js +
all part PNGs as base64 (build_dextor_widget.py).

Fix: the exe's cat page is now self-contained too. The
human-editable source is dextor-cat.src.html (relative refs);
build_inline_cat.py generates dextor-cat.html with three.min.js
and every part PNG inlined as base64 data URIs, so the page has
NO external file to fail on. The generator refuses to write a
file that still references a part file or the three.min.js
script src. The part PNGs stay in the repo and in the PyInstaller
--add-data list (harmless, and the old builder tests pin them).

Also in BUILD 34: the #stage error text (shown when the 3D
engine or WebGL fails) is now WHITE and readable on any
wallpaper — the old dark default was invisible on Faizan's dark
wallpaper, so a failure looked like a vanished window instead
of a readable reason.

Pure-logic module: no imports, no side effects on import.
"""

BUILD34_MARKER = ("BUILD 34 — SELF-CONTAINED CAT PAGE: three.min.js + "
                  "ALL PART PNGs INLINED AS BASE64, NO file:// "
                  "RESOURCE TO FAIL ON; #stage ERROR TEXT IS WHITE "
                  "AND READABLE")

# The part PNGs the cat page inlines (same set the widget uses).
CAT_PARTS = ("tail", "legs", "body", "armL", "armR", "head")
CAT_SLEEP_HEAD = "dextor-part-head-sleep.png"

import threading as _threading


def fire_and_forget(fn):
    """Run fn on a daemon thread and return at once.

    The cat/text windows are driven with pywebview evaluate_js,
    which BLOCKS the caller until the page's renderer runs the
    script. When the cat page is broken (its renderer hung or the
    page never loaded), a synchronous evaluate_js never returns —
    and native_chat (called from the text box's JS bridge) hangs
    with it, so the reply stays "…" forever (Faizan, 2026-12-03:
    SEND dabane ke baad "…" hi rehta hai). The mood/sleep pushes
    are fire-and-forget UI notifications — no caller uses their
    return value — so they run on a daemon thread: the chat
    answers at once, and a stuck renderer only stalls its own
    thread, never the reply.
    """
    t = _threading.Thread(target=fn, daemon=True)
    t.start()
    return t
