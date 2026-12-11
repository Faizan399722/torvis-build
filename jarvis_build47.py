"""BUILD 47 (candidate (a)) — FLICKER: remove transparent=True for
the cat window + add WS_EX_COMPOSITED in the before_show handler,
keeping the b46 TransparencyKey.

Why candidate (a), and why it is a hypothesis test, not a fix:
BUILD 46 removed the white background (TransparencyKey magenta
#FF00FF — Faizan confirmed 2026-12-09: "good now the background
is gone", chat + Settings back) but the character FLICKERS heavily
— parts load, then flicker, then some vanish again, at PIXEL
level (sometimes the tail and half of the head vanish).
BUILD47-PLAN.md §1 attributes this to DWM compositing the Form's
colour-keyed layered bitmap and the WebView2 DirectComposition
visual on different schedules — a child HWND cannot participate
in its parent's TransparencyKey.

The plan's primary fix was Option B (DirectComposition visual
hosting), gated on a mandatory Windows SPIKE (spike_composition.py,
NOT bundled). The spike ran on the GitHub Actions Windows runner
2026-12-10 (run 48504289074) and returned NO-GO — all six steps
FAILED: Step 1 (WinRT Compositor) could not be created — the
`winrt` package is missing (ModuleNotFoundError, its pip install
failed silently), the `webview2` package exposes no compositor
factory, and ctypes RoActivateInstance failed with HRESULT
0x80070005 (E_ACCESSDENIED, compositor class not activatable).
Steps 2-6 were all blocked on step 1. WebView2 runtime
158.0.4370.61 WAS present (Step 0). Per BUILD47-PLAN.md §3/§6,
Option B does NOT proceed — BUILD 47 falls back to candidate (a).

Candidate (a) (BUILD47-PLAN.md §2a + §2e, §3 fallback):
1. Remove `transparent=True` from the cat window's
   `create_window` call (keep `background_color="#000000"`,
   `frameless=True`, `on_top=True`, `shadow=False`). The b46
   handler keeps setting `DefaultBackgroundColor = Transparent`
   directly on `native.webview`, so the end state is the same
   (magenta key, transparent WebView2 background) — but reached
   without `SupportsTransparentBackColor` and without pywebview's
   Show()/Hide() hack (which only runs for transparent windows).
2. Add `WS_EX_COMPOSITED` (0x02000000) to the cat window in the
   `before_show` handler (UI thread) — Microsoft documents it as
   double-buffered bottom-to-top paint, "flicker-free", for GDI
   child painting. The WebView2 visual bypasses GDI, so this is a
   belt-and-braces adjunct, not a fix by itself.

Honest estimate (plan §2a/§2e): ~10-15% chance of fixing the
flicker. Candidate (a) changes how the Form's OWN background is
painted (which sits BEHIND the WebView2 and is keyed out anyway)
— it does NOT change the layered-window + DirectComposition-visual
combination that the plan blames for the flicker. It is a
hypothesis test. Do NOT claim the flicker is fixed — the only
proof is Faizan's video on his PC.

What BUILD 47 does NOT change:
- The b46 TransparencyKey stays EXACTLY as BUILD 46 set it
  (BackColor = TransparencyKey = magenta #FF00FF,
  DefaultBackgroundColor = Transparent). The b46 before_show +
  loaded handlers are still registered; this module's handler
  runs ALONGSIDE them and touches NO colour property.
- No BackColor = Transparent / DefaultBackgroundColor =
  Transparent as a fix (BUILD 44 proved both already read back
  Transparent while the window stayed white; BUILD 46 proved
  the key, not Transparent, removed the white).
- No DWM glass (BUILD 45 exhausted it: S_OK + black BackColor,
  white still there). No key-colour switch (magenta stays — the
  flicker is not caused by the colour value). No animation
  throttling (Faizan verifies motion against his videos).
- No arms, no dextor-cat.html, no Settings/brain code, no other
  feature — flicker only.

Pure-logic module: no imports with side effects, no windows.
The .NET objects, the Win32 API handles and the log callable
are injectable for tests. This module NEVER imports jarvis.py
(jarvis.py passes a log callable in); logging must never crash
the app. It needs no jarvis_build43 helper (it does no colour
work and runs on the UI thread, so no ARGB formatting and no
Invoke) — `_hwnd_of` / `_load_user32` mirror b46's local
definitions.
"""

import ctypes

BUILD47_MARKER = ("BUILD 47 — FLICKER (candidate (a)): transparent=True "
                  "REMOVED from the cat window + WS_EX_COMPOSITED set "
                  "in the before_show handler, b46 TransparencyKey "
                  "kept; the BUILD 47 spike (DirectComposition Option "
                  "B) returned NO-GO on the Windows runner (WinRT "
                  "Compositor not activatable: winrt missing, "
                  "RoActivateInstance 0x80070005), so candidate (a) "
                  "is a hypothesis test, ~10-15% estimated chance — "
                  "NOT a proven fix")

# The exact strings the UI must show (marker).
MINI_TITLE_BUILD_TAG = "BUILD 47"
SETTINGS_BUILD47_LINE = "BUILD 47"
SETTINGS_BUILD46_LINE = "BUILD 46"
SETTINGS_BUILD45_LINE = "BUILD 45"
SETTINGS_BUILD44_LINE = "BUILD 44"
SETTINGS_BUILD43_LINE = "BUILD 43"
SETTINGS_BUILD42_LINE = "BUILD 42"
SETTINGS_BUILD41_LINE = "BUILD 41"
SETTINGS_BUILD40_LINE = "BUILD 40"
SETTINGS_BUILD39_LINE = "BUILD 39"
SETTINGS_BUILD38_LINE = "BUILD 38"

# Win32 extended-window-style query/set (user32.GetWindowLongW /
# SetWindowLongW). GWL_EXSTYLE = -20; WS_EX_COMPOSITED =
# 0x02000000 — double-buffered bottom-to-top paint, documented
# by Microsoft as "flicker-free" for GDI child painting. (On
# 64-bit Windows the strict API is GetWindowLongPtrW /
# SetWindowLongPtrW, but the long forms return/set the low 32
# bits and WS_EX_COMPOSITED (bit 25) lives inside them, so the
# flag set + read-back is valid either way — same reasoning as
# b46's WS_EX_LAYERED check.)
GWL_EXSTYLE = -20
WS_EX_COMPOSITED = 0x02000000


def _safe_log(log, line):
    """Call the injected log callable; never raises."""
    if log is None:
        return
    try:
        log(line)
    except Exception:  # noqa: BLE001 — logging must never crash
        pass


def _hwnd_of(native):
    """The Form's HWND as an int (native.Handle.ToInt32()), or
    None when it cannot be read. Never raises. (Mirrors
    b46._hwnd_of — same logic, local copy so this module needs
    no b46 import.)"""
    try:
        handle = getattr(native, "Handle", None)
        if handle is None:
            return None
        to_int32 = getattr(handle, "ToInt32", None)
        if callable(to_int32):
            return int(to_int32())
        return int(handle)
    except Exception:  # noqa: BLE001 — no HWND, log + skip
        return None


def _load_user32():
    """ctypes.windll.user32 on Windows, None anywhere else.
    Never raises. (Mirrors b46._load_user32.)"""
    try:
        import ctypes as _ctypes
        return _ctypes.windll.user32
    except Exception:  # noqa: BLE001 — not Windows, no user32
        return None


def set_window_composited(hwnd, user32=None, log=None,
                          prefix="before_show"):
    """OR WS_EX_COMPOSITED (0x02000000) into the window's extended
    style, via GetWindowLongW / SetWindowLongW, then read it back.

    Returns (ok, exstyle_before, exstyle_after):
      ok True  — the flag IS set in the read-back
                 (after & WS_EX_COMPOSITED != 0).
      ok False — hwnd None, user32 unavailable, or any Win32 call
                 raised.
    exstyle_before / exstyle_after are ints, or None when
    unreadable. Logs one line (area BUILD47, via the injected
    log callable):

      <prefix>: exstyle before=0x<8 hex> after=0x<8 hex>
                WS_EX_COMPOSITED set: True

    `user32` is injectable for tests (a fake with GetWindowLongW
    / SetWindowLongW methods); without it, ctypes.windll.user32
    is loaded. Never raises.
    """
    if hwnd is None:
        _safe_log(log, "%s: no HWND (cannot set WS_EX_COMPOSITED)"
                  % prefix)
        return (False, None, None)
    api = user32 if user32 is not None else _load_user32()
    if api is None:
        _safe_log(log, "%s: user32 unavailable (not Windows)" % prefix)
        return (False, None, None)
    try:
        try:
            api.GetWindowLongW.argtypes = [ctypes.c_void_p,
                                           ctypes.c_int]
            api.GetWindowLongW.restype = ctypes.c_long
        except Exception:  # noqa: BLE001 — fake has no argtypes
            pass
        try:
            api.SetWindowLongW.argtypes = [ctypes.c_void_p,
                                           ctypes.c_int,
                                           ctypes.c_long]
            api.SetWindowLongW.restype = ctypes.c_long
        except Exception:  # noqa: BLE001 — fake has no argtypes
            pass
        before = int(api.GetWindowLongW(hwnd, GWL_EXSTYLE))
        api.SetWindowLongW(hwnd, GWL_EXSTYLE,
                           before | WS_EX_COMPOSITED)
        after = int(api.GetWindowLongW(hwnd, GWL_EXSTYLE))
        ok = bool(after & WS_EX_COMPOSITED)
        _safe_log(log, "%s: exstyle before=0x%08X after=0x%08X "
                       "WS_EX_COMPOSITED set: %s"
                  % (prefix, before & 0xFFFFFFFF,
                     after & 0xFFFFFFFF, ok))
        return (ok, before, after)
    except Exception as e:  # noqa: BLE001 — log + return failure
        _safe_log(log, "%s: set FAILED: %r" % (prefix, e))
        return (False, None, None)


def make_before_show_handler(window, log=None, user32=None):
    """Return a `before_show`-event handler for the given pywebview
    Window.

    Runs synchronously on the STA UI thread (before_show's Event
    has should_lock=True), AFTER BrowserForm(...) returns (so
    window.native is set and the handle exists) and BEFORE the
    first Show. It does, in order, DIRECTLY (no form.Invoke, no
    delegate — same as b42/b46):

    1. Find the HWND from window.native.Handle (ToInt32 if
       needed, as b42-b46 do).
    2. OR WS_EX_COMPOSITED into the window's exstyle via
       set_window_composited, logging the exstyle before/after.

    It touches NO colour property — the b46 handler (registered
    separately, on the same window, BEFORE this one) owns
    BackColor / TransparencyKey / DefaultBackgroundColor, and
    this handler must not disturb the key.
    Defensive: native None / no HWND / a failing Win32 call are
    all logged, never raised, and never block the window.
    Returns the handler (a no-arg callable).
    """
    def handler():
        _safe_log(log, "before_show: handler ran")
        native = None
        try:
            native = getattr(window, "native", None)
        except Exception as e:  # noqa: BLE001 — log + return
            _safe_log(log, "before_show: native lookup FAILED: %r"
                      % (e,))
            return
        if native is None:
            _safe_log(log, "before_show: native is None "
                           "(form not created yet)")
            return
        _safe_log(log, "before_show: native found: %s"
                  % type(native).__name__)
        hwnd = _hwnd_of(native)
        if hwnd is None:
            _safe_log(log, "before_show: HWND unavailable (no Handle)")
            return
        _safe_log(log, "before_show: HWND=0x%X" % hwnd)
        set_window_composited(hwnd, user32=user32, log=log,
                              prefix="before_show")
    return handler


def register_before_show(window, log=None, user32=None):
    """Register the before_show handler on window.events.before_show.

    Returns the handler on success, None when the window has no
    before_show event or registration raised. Logs the outcome.
    Never raises.
    """
    handler = make_before_show_handler(window, log=log, user32=user32)
    try:
        events = getattr(window, "events", None)
        if events is None:
            _safe_log(log, "before_show: registration FAILED: window "
                           "has no events")
            return None
        before_show = getattr(events, "before_show", None)
        if before_show is None:
            _safe_log(log, "before_show: registration FAILED: no "
                           "before_show event")
            return None
        before_show += handler
        _safe_log(log, "before_show: handler registered")
        return handler
    except Exception as e:  # noqa: BLE001 — log + return None
        _safe_log(log, "before_show: registration FAILED: %r" % (e,))
        return None
