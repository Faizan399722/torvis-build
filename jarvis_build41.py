"""BUILD 41 — CAT WINDOW TRULY TRANSPARENT (Form BackColor) +
ARMS ALL-WHITE (no black shirt piece moves with the arm).

Faizan (2026-12-05) confirmed he IS running BUILD 40 (the mini
title says BUILD 40), yet the white background is still there,
the character still does not load fully, and the shirt still
moves with the arm. So this is NOT an old exe — the fixes
themselves do not work on his PC.

1. WHITE BACKGROUND — ROOT CAUSE (verified from the pywebview
6.2.1 source). With transparent=True, pywebview sets the
WebView2 DefaultBackgroundColor to Transparent and the Form's
SupportsTransparentBackColor style — but it NEVER sets the
Form's BackColor (it stays the default light grey/white) and
never calls DwmEnableBlurBehindWindow. So the transparent
WebView2 shows the Form's opaque white BackColor behind the
page: a white rectangle. The BUILD 36 DWM thread
(DwmEnableBlurBehindWindow, empty region) cannot fix that,
because the Form's pixels are opaque white — there is no alpha
for DWM to compose.

Fix (this module + a thread in _run_mini): set the cat Form's
BackColor to Transparent. The Form is reachable as the
pywebview Window's native object (cat.native is the WinForms
BrowserForm — winforms.py sets self.pywebview_window.native =
self in BrowserForm.__init__). The pythonnet import (clr /
System.Drawing.Color) is lazy, inside the function, because the
CLR is only loaded once webview.start() runs; the set is
marshalled to the UI thread with form.Invoke when
InvokeRequired, otherwise set directly. The BUILD 36 DWM calls
are kept as well (backdrop NONE + blur-behind, empty region).
If the .NET access fails for any reason, the code falls back to
the DWM-only behaviour and never raises — transparency is
best-effort, the character must never fail to start over it.

2. ARMS ALL-WHITE. The original character's arms are WHITE, but
both arm parts still carried black pixels from the BLACK SHIRT:
the BUILD 38 re-cut (option B) kept a black strip exactly
hand-width above the white hand, plus the hand's black outline
and the grey pixelised edge cells. That black shirt piece sat
behind the white arm and moved WITH it when the arm moved.
Fix: BOTH arm parts now contain ONLY white pixels — every
visible pixel with mean RGB <= 180 (strip, outline, grey edge
cells: 4,752 px in armL, 4,240 px in armR) was removed from the
arm and alpha-over composited back into dextor-part-body.png at
the same coordinates. The rest-pose composite is pixel-identical
(verified: 0 differing pixels). Pre-cut PNGs are saved as
tests/fixtures/build41-old-armL.png, build41-old-armR.png and
build41-old-body.png. The idle fix from BUILD 38 (whole-
character sway, arms breathe with the body) is unchanged.

Pure-logic module: no imports with side effects, no windows.
The .NET objects are injectable for tests.

3. SETTINGS SAVE (BUILD 41 addition, Faizan 2026-12-05). He
changed the main brain (provider / base URL / model / API key)
in Settings, restarted, and the OLD settings came back — and
there were no per-brain lines for multiple brains. Two real
bugs were found by a save -> restart round-trip repro:
(a) native_get_settings BLANKS every rotation key (keys are
never shown back), and native_save_settings then parsed the
blanked textarea straight into config["rotation_models"] — so
merely opening Settings and saving WIPED every saved rotation
key, and that brain then failed, which looked like "settings
did not save". Fix: merge_rotation_keys() below — when a saved
line's key is blank and a previously saved brain matches on
(provider, base_url, model), the saved key is kept; a typed key
always wins. Same blank = keep rule the main/fallback keys
already had. (b) The main-brain save/load path itself
round-trips correctly (verified: Faizan's exact OpenRouter
values survive save + load_config; the load migration does not
touch them), so a main-brain "revert" on his PC means the save
never reached Python or a second, older DEXTOR.exe process
later rewrote config.json from its stale in-memory config.
The save now echoes the saved model + brain count in its
message, and the HUD shows that message for ~1.5 s before
closing, so he can SEE the save took.
"""

import sys
import time

try:
    import jarvis_build36 as b36
except Exception:  # noqa: BLE001 — b36 is always present in the zip
    b36 = None

BUILD41_MARKER = ("BUILD 41 — CAT WINDOW TRULY TRANSPARENT (Form "
                  "BackColor Transparent) + ARMS ALL-WHITE (no black "
                  "shirt piece moves with the arm)")

# The cat window's title, as created in _run_mini.
CAT_WINDOW_TITLE = "Dextor"

# How long the background thread keeps looking for the cat
# window's native Form (60 tries x 0.5s = 30s — the Form exists
# once webview.start() creates it, usually within a second).
TRANSPARENCY_ATTEMPTS = 60
TRANSPARENCY_RETRY_DELAY_SECONDS = 0.5

# Part-image size (all six parts are full-size planes).
PART_W = 576
PART_H = 736

# Arm re-cut (BUILD 41): a visible arm pixel (alpha > 10) is
# "white" only when its mean RGB is above this. Everything at or
# below it (black strip, black hand outline, grey edge cells) was
# moved from the arm parts into the body part. ArmL lost 4,752
# px, armR 4,240 px; the kept white hand is 3,584 px (armL) and
# 3,136 px (armR).
WHITE_MEAN = 180


def _transparent_color(color=None):
    """System.Drawing.Color.Transparent, or the injected `color`.

    The pythonnet import is lazy: the CLR is only loaded once
    webview.start() runs on Windows. Returns None when the colour
    cannot be obtained (non-Windows, no CLR, no pythonnet) — the
    caller then skips the BackColor step and keeps the DWM-only
    behaviour. Never raises.
    """
    if color is not None:
        return color
    try:
        import clr  # noqa: F401  (pythonnet; loaded by pywebview)
        clr.AddReference("System.Drawing")
        from System.Drawing import Color
        return Color.Transparent
    except Exception:  # noqa: BLE001 — no CLR here, DWM-only fallback
        return None


def _set_backcolor_on_ui_thread(form, color, action_type=None):
    """Set form.BackColor = color, on the UI thread when needed.

    When form.InvokeRequired is true, the set is marshalled with
    form.Invoke (a System.Action delegate when `action_type` is
    given, else a plain callable — pythonnet converts it); when
    false (no handle yet, or already on the UI thread) it is set
    directly. Returns True on success, False on any failure.
    Never raises.
    """
    try:
        if getattr(form, "InvokeRequired", False):
            setter = lambda: setattr(form, "BackColor", color)  # noqa: E731
            if action_type is not None:
                form.Invoke(action_type(setter))
            else:
                try:
                    from System import Action
                    form.Invoke(Action(setter))
                except Exception:  # noqa: BLE001 — fall back to auto-convert
                    form.Invoke(setter)
        else:
            form.BackColor = color
        return True
    except Exception:  # noqa: BLE001 — transparency is best-effort
        return False


def set_form_backcolor_transparent(form, color=None, action_type=None):
    """Set a WinForms Form's BackColor to Transparent.

    `form` is the pywebview Window's native object (window.native).
    `color` / `action_type` are injectable for tests; without them
    the real System.Drawing.Color.Transparent and System.Action
    are used (Windows + CLR only). Returns True when the BackColor
    was set, False when the form is missing or the .NET access
    failed. Never raises.
    """
    if form is None:
        return False
    transparent = _transparent_color(color)
    if transparent is None:
        return False
    return _set_backcolor_on_ui_thread(form, transparent,
                                       action_type=action_type)


def force_cat_window_transparency(window=None, title=CAT_WINDOW_TITLE,
                                  find_window=None,
                                  dwmapi=None, gdi32=None,
                                  attempts=TRANSPARENCY_ATTEMPTS,
                                  delay=TRANSPARENCY_RETRY_DELAY_SECONDS,
                                  sleep=None, color=None, action_type=None,
                                  get_native=None):
    """Make the cat window truly transparent: Form BackColor +
    the BUILD 36 DWM calls.

    `window` is the pywebview Window object for the cat (the `cat`
    from _run_mini). The thread polls window.native until the
    WinForms BrowserForm appears, sets its BackColor to
    Transparent, then applies the BUILD 36 DWM transparency
    (backdrop NONE + blur-behind with an empty region, found by
    window title). When `window` is None (or its native Form
    never appears), only the DWM step runs — the BUILD 36
    behaviour. When the .NET access fails, the DWM step still
    runs. Returns True when the BackColor was set and/or DWM was
    applied, False when neither happened. Never raises.
    `find_window`, `dwmapi`, `gdi32`, `color`, `action_type` and
    `get_native` are injectable for tests; `sleep` defaults to
    time.sleep.
    """
    sleeper = sleep if sleep is not None else time.sleep
    form = None
    if window is not None:
        for _ in range(max(0, int(attempts))):
            try:
                if get_native is not None:
                    form = get_native(window)
                else:
                    form = getattr(window, "native", None)
            except Exception:  # noqa: BLE001 — a failed lookup retries
                form = None
            if form is not None:
                break
            try:
                sleeper(delay)
            except Exception:  # noqa: BLE001 — sleeping is best-effort
                pass
    backcolor_ok = False
    if form is not None:
        backcolor_ok = set_form_backcolor_transparent(
            form, color=color, action_type=action_type)
    dwm_ok = False
    if b36 is not None:
        dwm_ok = b36.force_cat_window_transparency(
            title=title, find_window=find_window, dwmapi=dwmapi,
            gdi32=gdi32, attempts=attempts, delay=delay, sleep=sleep)
    return bool(backcolor_ok or dwm_ok)


def _rotation_key(spec):
    """Identify a rotation brain: (provider, base_url, model) —
    provider lower-cased, all three stripped. Same rule as
    jarvis_build31.spec_key, re-implemented here so this module
    stays importable without b31. A blank provider counts as
    "openai" (the OpenAI-compatible default)."""
    spec = spec or {}
    provider = str(spec.get("provider") or "openai").strip().lower() or "openai"
    return (provider,
            str(spec.get("base_url") or "").strip(),
            str(spec.get("model") or "").strip())


def merge_rotation_keys(new_specs, saved_specs):
    """Merge saved rotation keys back into freshly parsed specs.

    The Settings panel never shows keys back (blanked to ""), so
    a save after merely opening Settings would otherwise wipe
    every saved rotation key. For each new spec whose api_key is
    blank, if a previously saved spec matches on (provider,
    base_url, model), the saved key is kept. A typed (non-blank)
    key always wins, and a new brain with no saved match keeps
    its blank key. Order is preserved; specs are normalised
    (stripped strings, blank provider -> "openai") the same way
    jarvis_build31 does. Never raises; bad input gives [].
    """
    try:
        saved = {}
        for spec in saved_specs or []:
            if not isinstance(spec, dict):
                continue
            key = _rotation_key(spec)
            if key not in saved:
                saved[key] = str(spec.get("api_key") or "").strip()
        out = []
        for spec in new_specs or []:
            if not isinstance(spec, dict):
                continue
            norm = {"provider": str(spec.get("provider") or "openai").strip() or "openai",
                    "base_url": str(spec.get("base_url") or "").strip(),
                    "model": str(spec.get("model") or "").strip(),
                    "api_key": str(spec.get("api_key") or "").strip()}
            if not norm["api_key"]:
                norm["api_key"] = saved.get(_rotation_key(norm), "")
            out.append(norm)
        return out
    except Exception:  # noqa: BLE001 — a bad merge never breaks save
        return []
