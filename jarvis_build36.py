"""BUILD 36 — THE CAT WINDOW IS TRULY TRANSPARENT, NO POP ON
ARRIVAL, FULLY AUTONOMOUS MOVEMENT.

Faizan ran the BUILD 35 exe (2026-12-04) and reported three
things.

1. WHITE BACKGROUND + CHARACTER "NOT LOADING". The cat window
(180x180) opened as a WHITE box. The character IS rendering —
the screenshot shows the head, black sunglasses, black shirt /
sleeve and a paw — but it is WHITE-ON-WHITE, so it looks like
it is not loading. Faizan has said many times he wants NO
background: the cat must float on the desktop.

Root cause: pywebview's transparent window relies on DWM. When
transparent=True, pywebview sets the Form's BackColor to Black
and calls enable_window_transparency(hwnd): DWMWA_SYSTEMBACKDROP_
TYPE = NONE, then DwmEnableBlurBehindWindow with an EMPTY region
(CreateRectRgn(0, 0, -1, -1), DWM_BB_ENABLE | DWM_BB_BLURREGION),
which makes DWM compose the window with per-pixel alpha — the
WebView2 page is transparent except for the character, so the
desktop shows through. But on Faizan's PC the window shows
WHITE: either the installed pywebview version does not set the
Form's BackColor to Black, or its enable_window_transparency
does not take effect, or the window's background_color (white
by default in create_window) wins. requirements.txt pinned only
pywebview>=4.4, so the build takes whatever is latest.

Fix (this module + a thread in _run_mini): force the same DWM
transparency from our own code, version-independently. After
the cat window is created, a background thread finds its HWND
by title (FindWindowW(None, "Dextor")) and calls
DwmSetWindowAttribute(DWMWA_SYSTEMBACKDROP_TYPE, DWMSBT_NONE)
plus DwmEnableBlurBehindWindow with an empty region, retrying
until the window appears. The cat window is also created with
background_color="#000000" (black is the DWM transparent key;
never white), so even if DWM ever fails the cat is at least
visible on black instead of invisible on white.

This does NOT make the character's own black parts transparent:
DWM composes with the WebView2 page's per-pixel ALPHA, not its
colour. The page background is transparent (alpha 0) and the
character's pixels — including the black sunglasses and shirt —
are opaque (alpha 255), so they stay fully visible. Only the
window background goes transparent.

2. NO POP ON ARRIVAL. When the character teleports to a new
spot, Python called pop() — the portal-arrival animation
(portal above his head, BOTH ARMS RAISED, portal shrinks and
fades, 800 ms). Faizan (2026-12-04): "it says pop when it goes
from one place to another i dont want that." The pop() call is
removed from the _teleport loop: he just appears at the new
spot, standing normally. portalOut() (the sink / departure) is
unchanged. The pop() function stays in dextor-cat.src.html for
other callers; it is just not called on teleport. NOTE: this
OVERRIDES the video-verified portal arrival (video 7f showed
arms-up arrival) because Faizan explicitly said he does not
want it.

3. FULLY AUTONOMOUS MOVEMENT. A low-level mouse hook
(WH_MOUSE_LL) watched every left-click; when Faizan clicked a
real window's minimize / maximize / close button, or the
taskbar, Dextor jumped onto that button — so his clicks DROVE
Dextor to the taskbar. Faizan (2026-12-04): "when i click
something it just goes on task bar not anywhere else i told
you i want it fully depending on itself not like i told him to
go somewhere he can go anywhere on the screen if he wants to."
The click hook is removed entirely: no click moves him, and
click-to-wake goes away too (he wakes by typing "wake up").
_react_to_button and _auto_climb_button are KEPT — the
autonomous _teleport roam loop still climbs onto buttons ON
HIS OWN WILL (1-in-3 per roam cycle, per his Dec 1 request),
and the roam loop still teleports him to random spots anywhere
on screen. That is the movement he asked for.

Pure-logic module: no imports with side effects, no windows.
The DWM calls use ctypes (stdlib) and are guarded to win32;
on any other platform the helpers return False. The ctypes
objects are injectable for tests.
"""

import ctypes
import sys
import time

BUILD36_MARKER = ("BUILD 36 — TRULY TRANSPARENT CAT WINDOW (DWM "
                  "forced), NO POP ON TELEPORT ARRIVAL, FULLY "
                  "AUTONOMOUS MOVEMENT (no click hook)")

# The cat window's title, as created in _run_mini.
CAT_WINDOW_TITLE = "Dextor"

# DWM window attributes (dwmapi.h).
DWMWA_SYSTEMBACKDROP_TYPE = 38
# DWM_SYSTEMBACKDROP_TYPE: DWMSBT_NONE = 1 — DWM draws no
# backdrop behind the window.
DWMSBT_NONE = 1

# DWM_BLURBEHIND dwFlags (dwmapi.h).
DWM_BB_ENABLE = 0x00000001
DWM_BB_BLURREGION = 0x00000002

# How long the background thread keeps looking for the cat
# window (60 tries x 0.5s = 30s — the window appears when
# webview.start() runs, usually within a second or two).
TRANSPARENCY_ATTEMPTS = 60
TRANSPARENCY_RETRY_DELAY_SECONDS = 0.5


class _DWMBlurBehind(ctypes.Structure):
    """DWM_BLURBEHIND (dwmapi.h): which blur to apply."""
    _fields_ = [("dwFlags", ctypes.c_uint),
                ("fEnable", ctypes.c_bool),
                ("hRgnBlur", ctypes.c_void_p),
                ("fTransitionOnMaximized", ctypes.c_bool)]


def _load_win32(dwmapi=None, gdi32=None):
    """The dwmapi + gdi32 handles, or (None, None) off Windows.
    `dwmapi` / `gdi32` are injectable for tests."""
    if dwmapi is None:
        if sys.platform != "win32":
            return None, None
        try:
            dwmapi = ctypes.windll.dwmapi
        except Exception:  # noqa: BLE001
            return None, None
    if gdi32 is None:
        if sys.platform != "win32":
            return None, None
        try:
            gdi32 = ctypes.windll.gdi32
        except Exception:  # noqa: BLE001
            return None, None
    return dwmapi, gdi32


def force_window_transparency(hwnd, dwmapi=None, gdi32=None):
    """Force DWM per-pixel-alpha transparency on one HWND.

    The same two calls pywebview's enable_window_transparency
    makes: DWMWA_SYSTEMBACKDROP_TYPE = NONE (DWM draws no
    backdrop), then DwmEnableBlurBehindWindow with an EMPTY
    region (CreateRectRgn(0, 0, -1, -1)) and
    DWM_BB_ENABLE | DWM_BB_BLURREGION. With no backdrop and an
    empty blur region, DWM composes the window with its alpha
    channel: the WebView2 page's transparent background (alpha
    0) shows the desktop, and the character's opaque pixels
    (alpha 255 — including its black sunglasses and shirt) stay
    fully visible. Only the window background goes transparent.

    Returns True when both calls ran, False on any failure.
    Never raises. `dwmapi` / `gdi32` are injectable for tests;
    without them the real windll handles are used (win32 only).
    """
    if not hwnd:
        return False
    dwmapi, gdi32 = _load_win32(dwmapi, gdi32)
    if dwmapi is None or gdi32 is None:
        return False
    try:
        dwmapi.DwmSetWindowAttribute(
            hwnd, DWMWA_SYSTEMBACKDROP_TYPE,
            ctypes.byref(ctypes.c_int(DWMSBT_NONE)),
            ctypes.sizeof(ctypes.c_int))
        region = gdi32.CreateRectRgn(0, 0, -1, -1)
        bb = _DWMBlurBehind()
        bb.dwFlags = DWM_BB_ENABLE | DWM_BB_BLURREGION
        bb.fEnable = True
        bb.hRgnBlur = region
        bb.fTransitionOnMaximized = False
        dwmapi.DwmEnableBlurBehindWindow(hwnd, ctypes.byref(bb))
        return True
    except Exception:  # noqa: BLE001 — transparency is best-effort
        return False


def force_cat_window_transparency(title=CAT_WINDOW_TITLE,
                                  find_window=None,
                                  dwmapi=None, gdi32=None,
                                  attempts=TRANSPARENCY_ATTEMPTS,
                                  delay=TRANSPARENCY_RETRY_DELAY_SECONDS,
                                  sleep=None):
    """Find the cat window by title and force DWM transparency
    on it, retrying until the window appears.

    The window only exists once webview.start() runs, so the
    caller starts this on a background thread before that and
    it polls FindWindowW(None, title) every `delay` seconds for
    up to `attempts` tries, then applies
    force_window_transparency to the HWND it finds. Returns
    True when transparency was applied, False when the window
    never appeared or DWM failed. Never raises. `find_window`
    (called as find_window(None, title)), `dwmapi`, `gdi32`
    and `sleep` are injectable for tests.
    """
    sleeper = sleep if sleep is not None else time.sleep
    for _ in range(max(0, int(attempts))):
        hwnd = None
        try:
            if find_window is None:
                if sys.platform != "win32":
                    return False
                hwnd = ctypes.windll.user32.FindWindowW(None, title)
            else:
                hwnd = find_window(None, title)
        except Exception:  # noqa: BLE001 — a failed lookup retries
            hwnd = None
        if hwnd:
            return force_window_transparency(hwnd, dwmapi=dwmapi,
                                             gdi32=gdi32)
        try:
            sleeper(delay)
        except Exception:  # noqa: BLE001 — sleeping is best-effort
            pass
    return False
