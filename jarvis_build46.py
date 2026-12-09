"""BUILD 46 — WHITE BACKGROUND: TransparencyKey (magenta #FF00FF)
+ the WEBVIEW2_DEFAULT_BACKGROUND_COLOR env var REMOVED.

Faizan (2026-12-08) ran BUILD 45 (title confirmed) and sent the
`findstr "BUILD45"` output from `%APPDATA%\\NovaAgent\\jarvis.log`
(2026-12-08 10:16:29-10:16:36):

    pywebview version: 6.2.1
    before_show: handler registered
    loaded: handler registered
    before_show: handler ran
    before_show: native found: BrowserForm
    before_show: DWM composition enabled: True
    before_show: BackColor set to Black
    before_show: BackColor reads back ARGB=(255,0,0,0)
    before_show: DefaultBackgroundColor set to Transparent
    before_show: DefaultBackgroundColor reads back ARGB=(0,255,255,255)
    before_show: ExtendFrameIntoClientArea HRESULT=0x00000000 (S_OK)
    loaded: handler ran
    loaded: native found: BrowserForm
    loaded: ExtendFrameIntoClientArea re-applied HRESULT=0x00000000 (S_OK)
    loaded: BackColor reads back ARGB=(255,0,0,0)
    loaded: DefaultBackgroundColor reads back ARGB=(0,255,255,255)

And Faizan reported: the white background is STILL there, AND
the Settings page and the chat box (text window) are GONE
completely. The cat IS visible.

That log CLOSES the DWM-glass line of work, the same way the
BUILD 44 log closed the BackColor=Transparent line:

- The glass call SUCCEEDED — HRESULT 0x00000000 (S_OK), twice
  (before_show + loaded re-apply) — DWM composition is on, the
  Form's BackColor IS opaque Black ARGB=(255,0,0,0), the
  WebView2's DefaultBackgroundColor IS Transparent, yet the
  window still renders white. So glass, like Transparent before
  it, changes properties that read back correctly while the
  render stays white. The white is painted BELOW those
  properties — most likely by WebView2's own DirectComposition
  surface, which neither the Form's BackColor nor a glass frame
  extension reaches. Do NOT repeat glass, and do NOT set
  BackColor=Transparent again as a fix.
- The missing text/Settings windows' prime suspect is the
  WEBVIEW2_DEFAULT_BACKGROUND_COLOR=0 env var — the ONLY BUILD
  45 change affecting ALL WebView2 windows (cat, text, Settings)
  — so BUILD 46 REMOVES it entirely. With it gone, the text and
  Settings windows go back to exactly how BUILD 44 created them.

Fix (this module, wired in _run_mini) — WinForms
TransparencyKey, the Microsoft/Telerik-documented mechanism for
a top-level Form (see BUILD45-PLAN-TRANSPARENCYKEY.md for the
full evidence): every pixel painted in EXACTLY the key colour
becomes fully transparent (desktop shows through); all other
pixels stay fully opaque. Key colour: magenta #FF00FF (the
classic WinForms example colour).

- Magenta safety, verified 2026-12-07 (plan §3, re-run as a
  test here): all 6 part PNGs scanned (visible pixels,
  alpha > 10) — head 125,880 px, body 68,066, armL 5,111,
  armR 4,691, legs 20,416, tail 7,680 — 0 magenta-ish pixels
  (R>200, G<100, B>200) in any of them; dextor-cat.src.html has
  no #FF00FF / 0xFF00FF (nearest: portal purples, gold, lavender
  — none is an exact match, and the key removes only the EXACT
  colour). Black is NOT usable as the key: the sunglasses, shirt
  and 'dox' text are black — black key pixels would punch holes
  through the character.
- Known cosmetic caveat: at antialiased edges (e.g. the portal
  disc rim) the page blends purple with the magenta behind it,
  so a thin pinkish fringe may show around the disc during the
  portal animation only. Acceptable, and only while the portal
  is on screen.
- Known behaviour change: pixels removed by the key are
  click-through (clicks pass to the window below). The cat needs
  no clicks — the click hook was removed in BUILD 36 and the cat
  roams on its own — so this is fine. The separate text-box
  window is untouched.

What BUILD 46 changes (all in `before_show`, UI thread, same
pattern as BUILD 42/45):

1. `cat.events.before_show += handler` — runs synchronously on
   the STA UI thread, `native` already set, before the first
   Show. Handler sets, DIRECTLY (no Invoke, no delegate):
   - `cat.native.BackColor = Color.FromArgb(255, 0, 255)`
     (magenta #FF00FF)
   - `cat.native.TransparencyKey = Color.FromArgb(255, 0, 255)`
     (same magenta — the key MUST equal BackColor)
   - `cat.native.webview.DefaultBackgroundColor =
     Color.Transparent` (kept — belt and braces)
2. The loaded handler re-applies the key after the page loads
   (the b44 single-Invoke pattern — the loaded event runs on a
   background thread, so the whole re-application is marshalled
   to the UI thread in ONE Invoke).
3. CRITICAL — the old setters are NOT registered for the cat
   window: the glass handlers (they set BackColor to Black —
   the opposite of the magenta key), the BUILD 44 loaded handler
   (it sets BackColor to Transparent — overwrites the magenta),
   the BUILD 42 before_show handler (same reason), the BUILD 41
   fallback thread (same reason), and the BUILD 36 DWM
   blur-behind thread (one variable at a time — TransparencyKey
   alone; it has run since BUILD 36 with no effect on this
   window). Their modules stay in the repo; only the
   registrations are skipped.
4. Logging (non-negotiable): the handler logs to
   `%APPDATA%\\NovaAgent\\jarvis.log` (area `BUILD46`, existing
   `LOG_FILE` helper): handler ran; BackColor ARGB read-back;
   TransparencyKey ARGB read-back; DefaultBackgroundColor ARGB
   read-back; and whether the Form is a layered window
   (GetWindowLong(hwnd, GWL_EXSTYLE) & WS_EX_LAYERED != 0 —
   TransparencyKey must set this; if it is 0 the key did not
   take). If BUILD 46 still shows white, Faizan sends the log
   and it tells us whether the key was applied.
5. `transparent=True` + `background_color="#000000"` stay as
   they are. Nothing else in `_run_mini` changes — the text
   window and the Settings window are created exactly as in
   BUILD 44.

Pure-logic module: no imports with side effects, no windows.
The .NET objects, the Win32 API handles and the log callable
are injectable for tests. This module NEVER imports jarvis.py
(jarvis.py passes a log callable in); logging must never crash
the app.
"""

import ctypes

try:
    import jarvis_build43 as b43
except Exception:  # noqa: BLE001 — b43 is always present in the zip
    b43 = None

BUILD46_MARKER = ("BUILD 46 — WHITE BACKGROUND: TransparencyKey "
                  "(magenta #FF00FF) = BackColor, WEBVIEW2_DEFAULT_"
                  "BACKGROUND_COLOR env var REMOVED (it broke the "
                  "text/Settings windows in BUILD 45); DWM glass is "
                  "exhausted (BUILD45 log: S_OK + black BackColor, "
                  "white still there)")

# The exact strings the UI must show (marker).
MINI_TITLE_BUILD_TAG = "BUILD 46"
SETTINGS_BUILD46_LINE = "BUILD 46"
SETTINGS_BUILD45_LINE = "BUILD 45"
SETTINGS_BUILD44_LINE = "BUILD 44"
SETTINGS_BUILD43_LINE = "BUILD 43"
SETTINGS_BUILD42_LINE = "BUILD 42"
SETTINGS_BUILD41_LINE = "BUILD 41"
SETTINGS_BUILD40_LINE = "BUILD 40"
SETTINGS_BUILD39_LINE = "BUILD 39"
SETTINGS_BUILD38_LINE = "BUILD 38"

# The cat window's title, as created in _run_mini.
CAT_WINDOW_TITLE = "Dextor"

# The TransparencyKey colour: magenta #FF00FF, opaque.
MAGENTA_ARGB = (255, 0, 255)

# Win32 extended-window-style query (user32.GetWindowLongW).
# GWL_EXSTYLE = -20; WS_EX_LAYERED = 0x00080000 — a Form with a
# TransparencyKey set must have this bit (WinForms makes the
# Form a layered window when the key is applied).
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000


def _safe_log(log, line):
    """Call the injected log callable; never raises."""
    if log is None:
        return
    try:
        log(line)
    except Exception:  # noqa: BLE001 — logging must never crash
        pass


def _magenta_color(color=None):
    """System.Drawing.Color.FromArgb(255, 0, 255) (magenta
    #FF00FF, opaque), or the injected `color`.

    Same lazy pythonnet import as b43._transparent_color (the CLR
    is only loaded once webview.start() runs on Windows). Returns
    None when the colour cannot be obtained — the caller then logs
    it and skips the set. Never raises.
    """
    if color is not None:
        return color
    try:
        import clr  # noqa: F401  (pythonnet; loaded by pywebview)
        clr.AddReference("System.Drawing")
        from System.Drawing import Color
        return Color.FromArgb(255, 0, 255)
    except Exception:  # noqa: BLE001 — no CLR here, log + skip
        return None


def _transparent_color(transparent=None):
    """System.Drawing.Color.Transparent, via b43's helper (or the
    injected `transparent`). Returns None when unavailable.
    Never raises."""
    if b43 is None:
        return transparent
    try:
        return b43._transparent_color(transparent)
    except Exception:  # noqa: BLE001 — log + skip
        return None


def _hwnd_of(native):
    """The Form's HWND as an int (native.Handle.ToInt32()), or
    None when it cannot be read. Never raises."""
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
    Never raises."""
    try:
        import ctypes as _ctypes
        return _ctypes.windll.user32
    except Exception:  # noqa: BLE001 — not Windows, no user32
        return None


def is_layered_window(hwnd, user32=None):
    """True when the window's extended style has WS_EX_LAYERED
    set, False when it does not, None when the check is
    unavailable (not Windows) or the call raised. Never raises.

    A Form with a TransparencyKey set must be a layered window —
    WinForms applies WS_EX_LAYERED when the key is applied — so
    False here means the key did not take. `user32` is injectable
    for tests (a fake with a GetWindowLongW(hwnd, index) method);
    without it, ctypes.windll.user32 is loaded. Note: on 64-bit
    Windows the strict API is GetWindowLongPtrW, but
    GetWindowLongW returns the low 32 bits and WS_EX_LAYERED
    (0x00080000, bit 19) lives inside them, so the check is
    valid either way.
    """
    api = user32 if user32 is not None else _load_user32()
    if api is None:
        return None
    try:
        try:
            api.GetWindowLongW.argtypes = [ctypes.c_void_p,
                                           ctypes.c_int]
            api.GetWindowLongW.restype = ctypes.c_long
        except Exception:  # noqa: BLE001 — fake has no argtypes
            pass
        exstyle = api.GetWindowLongW(hwnd, GWL_EXSTYLE)
        return bool(int(exstyle) & WS_EX_LAYERED)
    except Exception:  # noqa: BLE001 — call failed, unavailable
        return None


def log_key_state(log, prefix, native, user32=None):
    """Read back + log the ARGB of BackColor, TransparencyKey and
    (if reachable) DefaultBackgroundColor, plus whether the Form
    is a layered window — each on its own line:

      <prefix>: BackColor reads back ARGB=(255,0,255)
      <prefix>: TransparencyKey reads back ARGB=(255,0,255)
      <prefix>: DefaultBackgroundColor reads back ARGB=(0,255,255,255)
      <prefix>: layered window (WS_EX_LAYERED): True

    Unreadable values log as ARGB=unreadable; a missing webview
    logs as "native.webview not reachable"; a raising getter logs
    as "... read FAILED"; an unavailable layered check logs as
    "layered window (WS_EX_LAYERED): unavailable" (and no HWND
    logs as "layered window check unavailable (no HWND)").
    Returns a dict with the three ARGB tuples (or None each) and
    the layered flag (True/False/None). Never raises.
    """
    out = {"BackColor": None, "TransparencyKey": None,
           "DefaultBackgroundColor": None, "layered": None}
    # 1. Form BackColor.
    try:
        out["BackColor"] = (b43.color_argb(
            getattr(native, "BackColor", None)) if b43 is not None
            else None)
        _safe_log(log, "%s: BackColor reads back %s"
                  % (prefix, b43.format_argb(out["BackColor"])
                     if b43 is not None else "ARGB=unreadable"))
    except Exception as e:  # noqa: BLE001 — log + continue
        _safe_log(log, "%s: BackColor read FAILED: %r" % (prefix, e))
    # 2. Form TransparencyKey.
    try:
        out["TransparencyKey"] = (b43.color_argb(
            getattr(native, "TransparencyKey", None))
            if b43 is not None else None)
        _safe_log(log, "%s: TransparencyKey reads back %s"
                  % (prefix, b43.format_argb(out["TransparencyKey"])
                     if b43 is not None else "ARGB=unreadable"))
    except Exception as e:  # noqa: BLE001 — log + continue
        _safe_log(log, "%s: TransparencyKey read FAILED: %r"
                  % (prefix, e))
    # 3. WebView2 DefaultBackgroundColor.
    try:
        wv = getattr(native, "webview", None)
        if wv is None:
            _safe_log(log, "%s: native.webview not reachable "
                           "(no webview attribute)" % prefix)
        else:
            out["DefaultBackgroundColor"] = (b43.color_argb(
                getattr(wv, "DefaultBackgroundColor", None))
                if b43 is not None else None)
            _safe_log(log, "%s: DefaultBackgroundColor reads back %s"
                      % (prefix,
                         b43.format_argb(out["DefaultBackgroundColor"])
                         if b43 is not None else "ARGB=unreadable"))
    except Exception as e:  # noqa: BLE001 — log + continue
        _safe_log(log, "%s: DefaultBackgroundColor read FAILED: %r"
                  % (prefix, e))
    # 4. Layered window? (the key must set WS_EX_LAYERED.)
    try:
        hwnd = _hwnd_of(native)
        if hwnd is None:
            _safe_log(log, "%s: layered window check unavailable "
                           "(no HWND)" % prefix)
        else:
            out["layered"] = is_layered_window(hwnd, user32=user32)
            if out["layered"] is None:
                _safe_log(log, "%s: layered window (WS_EX_LAYERED): "
                               "unavailable" % prefix)
            else:
                _safe_log(log, "%s: layered window (WS_EX_LAYERED): %s"
                          % (prefix, out["layered"]))
    except Exception as e:  # noqa: BLE001 — log + continue
        _safe_log(log, "%s: layered window check FAILED: %r"
                  % (prefix, e))
    return out


def _set_key_colours(log, prefix, native, magenta, transparent):
    """Set BackColor + TransparencyKey to magenta and
    DefaultBackgroundColor to Transparent, logging each set.
    Runs on the UI thread (called directly from before_show, or
    inside the single Invoke from the loaded handler). Defensive:
    a missing webview / raising setter is logged, never raised.
    Never raises."""
    if magenta is None:
        _safe_log(log, "%s: Color.Magenta unavailable "
                       "(no CLR / pythonnet)" % prefix)
    else:
        try:
            native.BackColor = magenta
            _safe_log(log, "%s: BackColor set to Magenta" % prefix)
        except Exception as e:  # noqa: BLE001 — log + continue
            _safe_log(log, "%s: BackColor set FAILED: %r" % (prefix, e))
        try:
            native.TransparencyKey = magenta
            _safe_log(log, "%s: TransparencyKey set to Magenta"
                      % prefix)
        except Exception as e:  # noqa: BLE001 — log + continue
            _safe_log(log, "%s: TransparencyKey set FAILED: %r"
                      % (prefix, e))
    if transparent is None:
        _safe_log(log, "%s: Color.Transparent unavailable "
                       "(no CLR / pythonnet)" % prefix)
    else:
        try:
            wv = getattr(native, "webview", None)
            if wv is None:
                _safe_log(log, "%s: native.webview not reachable "
                               "(no webview attribute)" % prefix)
            else:
                wv.DefaultBackgroundColor = transparent
                _safe_log(log, "%s: DefaultBackgroundColor set to "
                               "Transparent" % prefix)
        except Exception as e:  # noqa: BLE001 — log + continue
            _safe_log(log, "%s: DefaultBackgroundColor set FAILED: %r"
                      % (prefix, e))


def make_before_show_handler(window, log=None, user32=None,
                             color=None, transparent=None):
    """Return a `before_show`-event handler for the given pywebview
    Window.

    Runs synchronously on the STA UI thread (before_show's Event
    has should_lock=True), AFTER BrowserForm(...) returns (so
    window.native is set and the handle exists) and BEFORE the
    first Show. It does, in order, DIRECTLY (no form.Invoke, no
    delegate — same as b42/b45):

    1. Set native.BackColor = magenta #FF00FF (opaque,
       ARGB=(255,0,255)).
    2. Set native.TransparencyKey = the same magenta (the key
       MUST equal BackColor — otherwise it matches nothing).
    3. Set native.webview.DefaultBackgroundColor = Transparent
       (kept from b42/b44/b45).
    4. Log all three ARGB read-backs + whether the Form is a
       layered window (WS_EX_LAYERED — the key must set it).

    `color` is the injected magenta colour object (None -> lazy
    Color.FromArgb(255, 0, 255) from the CLR); `transparent` is
    the injected Transparent colour object (None ->
    b43._transparent_color). `user32` is the injectable Win32
    user32 handle (None -> ctypes.windll.user32).
    Defensive: native None / missing webview / a raising setter /
    a failing Win32 call are all logged, never raised, and never
    block the window. Returns the handler (a no-arg callable).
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
        magenta = _magenta_color(color)
        transp = _transparent_color(transparent)
        _set_key_colours(log, "before_show", native, magenta, transp)
        log_key_state(log, "before_show", native, user32=user32)
    return handler


def register_before_show(window, log=None, user32=None,
                         color=None, transparent=None):
    """Register the before_show handler on window.events.before_show.

    Returns the handler on success, None when the window has no
    before_show event or registration raised. Logs the outcome.
    Never raises.
    """
    handler = make_before_show_handler(window, log=log, user32=user32,
                                       color=color,
                                       transparent=transparent)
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


def make_loaded_handler(window, log=None, user32=None,
                        color=None, transparent=None):
    """Return a `loaded`-event handler for the given pywebview Window.

    Runs AFTER the page has loaded (the `loaded` event fires on
    NavigationCompleted). It re-applies the TransparencyKey
    (BackColor + TransparencyKey = magenta, DefaultBackgroundColor
    = Transparent) in case the handle was recreated after
    `before_show`, and logs all three ARGB read-backs + the
    layered-window check.

    The loaded event runs its handlers on a BACKGROUND thread
    (should_lock=False), so — the BUILD 44 lesson — the handler
    itself, running on the background thread, ONLY reads
    `window.native` (a plain Python attribute — proven safe by the
    BUILD 43 log reaching "native found") and then marshals the
    ENTIRE operation to the UI thread in ONE Invoke via
    b43._run_on_ui_thread. It NEVER touches `native.webview`,
    `native.Handle`, `native.TransparencyKey` or
    `DefaultBackgroundColor` on the background thread — that is
    exactly what hung the BUILD 43 handler.
    Defensive: native None / b43 missing / missing webview / a
    failing Win32 call are all logged, never raised, and never
    block the window. Returns the handler (a no-arg callable).
    """
    def handler():
        _safe_log(log, "loaded: handler ran")
        native = None
        try:
            native = getattr(window, "native", None)
        except Exception as e:  # noqa: BLE001 — log + return
            _safe_log(log, "loaded: native lookup FAILED: %r" % (e,))
            return
        if native is None:
            _safe_log(log, "loaded: native is None "
                           "(form not created yet)")
            return
        _safe_log(log, "loaded: native found: %s"
                  % type(native).__name__)
        if b43 is None:
            _safe_log(log, "loaded: jarvis_build43 unavailable "
                           "(cannot re-apply the key)")
            return

        def _work():
            # Runs ON THE UI THREAD (via _run_on_ui_thread). ALL
            # WinForms / HWND access happens here — the three sets,
            # the three ARGB read-backs and the layered check.
            # Nothing in here runs on the background thread.
            try:
                magenta = _magenta_color(color)
                transp = _transparent_color(transparent)
                _set_key_colours(log, "loaded", native, magenta, transp)
                log_key_state(log, "loaded", native, user32=user32)
            except Exception as e:  # noqa: BLE001 — _work never raises
                _safe_log(log, "loaded: work FAILED: %r" % (e,))

        b43._run_on_ui_thread(native, _work, log=log)
    return handler


def register_loaded(window, log=None, user32=None,
                    color=None, transparent=None):
    """Register the loaded handler on window.events.loaded.

    Returns the handler on success, None when the window has no
    loaded event or registration raised. Logs the outcome.
    Never raises.
    """
    handler = make_loaded_handler(window, log=log, user32=user32,
                                  color=color, transparent=transparent)
    try:
        events = getattr(window, "events", None)
        if events is None:
            _safe_log(log, "loaded: registration FAILED: window "
                           "has no events")
            return None
        loaded = getattr(events, "loaded", None)
        if loaded is None:
            _safe_log(log, "loaded: registration FAILED: no "
                           "loaded event")
            return None
        loaded += handler
        _safe_log(log, "loaded: handler registered")
        return handler
    except Exception as e:  # noqa: BLE001 — log + return None
        _safe_log(log, "loaded: registration FAILED: %r" % (e,))
        return None


def log_pywebview_version(log, importlib_metadata=None,
                          webview_module=None):
    """Log the pywebview version the exe actually uses.

    pywebview 6.2.1 has NO `__version__` attribute (that is why
    the BUILD 43 log said "pywebview version: unknown"), so the
    version is read via importlib.metadata.version("pywebview")
    first, with webview.__version__ as the fallback and "unknown"
    when neither works. `importlib_metadata` / `webview_module`
    are injectable for tests. Returns the version string.
    Never raises.
    """
    version = "unknown"
    try:
        md = importlib_metadata
        if md is None:
            import importlib.metadata as md
        version = str(md.version("pywebview"))
    except Exception:  # noqa: BLE001 — try the old way next
        try:
            mod = webview_module
            if mod is None:
                import webview as mod
            version = str(getattr(mod, "__version__", None)
                          or "unknown")
        except Exception:  # noqa: BLE001 — version is best-effort
            version = "unknown"
    _safe_log(log, "pywebview version: %s" % version)
    return version
