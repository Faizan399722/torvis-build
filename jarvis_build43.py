"""BUILD 43 — WHITE BACKGROUND: ARGB read-back logging + loaded-event
re-set after page load + pywebview version log.

Faizan (2026-12-07) confirmed he IS running BUILD 42 (title says
BUILD 42), yet the white background is STILL there (screenshot: a
white rectangle behind the character; the shirt IS black and DOES
load, just with a delay). The BUILD 42 jarvis.log proves the code
path works: the before_show handler ran, native BrowserForm was
found, BackColor was set to Transparent, webview WebView2 was
found, DefaultBackgroundColor was set to Transparent, the read-back
returned a Color object, and the b41 fallback thread returned True
— NO errors anywhere. And Faizan confirmed on his PC: WebView2
Runtime 158.0.4370.61 (recent — fully supports transparent
background), Windows "Transparency effects" already ON, DWM
composition True (PowerShell DwmIsCompositionEnabled). So the code
sets everything without error, the runtime supports it, Windows
transparency is on, DWM is on — yet the background is still white.

Two hypotheses remain, and BUILD 42's log cannot distinguish them:
(H1) The set operations succeed but the VALUES are not actually
Transparent — the log only shows the Color object repr (e.g.
"<System.Drawing.Color object at 0x...>"), never its ARGB, so a
value silently staying White (A=255) would look identical in the
log to Transparent (A=0). Fix: read both values back and log
their ARGB explicitly — "ARGB=(0,255,255,255)" is Transparent,
"ARGB=(255,255,255,255)" is opaque White. Unambiguous.
(H2) The set happens too early — before the WebView2 Core is fully
initialised / before the page loads — and the value is reset to
White afterwards. Fix: register a handler on the pywebview
Window's `loaded` event (fires after the page loads) that re-sets
BackColor + DefaultBackgroundColor to Transparent and logs their
ARGB before/after — the second attempt in case the before_show
set was too early.
Also log the pywebview version the exe actually uses
(requirements.txt pins >=6.2.1, but the Actions build may install
a newer one, whose transparent-window behaviour may differ).

The loaded event runs its handlers on a BACKGROUND thread
(should_lock=False), unlike before_show — so the re-set is
marshalled to the UI thread with form.Invoke when InvokeRequired
(same pattern as jarvis_build41), with a direct call as fallback.
The before_show path (jarvis_build42) stays Invoke-free; the
Invoke here is only in this module's loaded handler.

Pure-logic module: no imports with side effects, no windows.
The .NET objects and the log callable are injectable for tests.
This module NEVER imports jarvis.py (jarvis.py passes a log
callable in); logging must never crash the app.
"""

BUILD43_MARKER = ("BUILD 43 — WHITE BACKGROUND: ARGB read-back logging "
                  "(prove Transparent A=0 vs White A=255) + loaded-event "
                  "re-set after page load + pywebview version log")

# The exact strings the UI must show (marker).
MINI_TITLE_BUILD_TAG = "BUILD 43"
SETTINGS_BUILD43_LINE = "BUILD 43"
SETTINGS_BUILD42_LINE = "BUILD 42"
SETTINGS_BUILD41_LINE = "BUILD 41"
SETTINGS_BUILD40_LINE = "BUILD 40"
SETTINGS_BUILD39_LINE = "BUILD 39"
SETTINGS_BUILD38_LINE = "BUILD 38"

# The cat window's title, as created in _run_mini.
CAT_WINDOW_TITLE = "Dextor"


def _safe_log(log, line):
    """Call the injected log callable; never raises."""
    if log is None:
        return
    try:
        log(line)
    except Exception:  # noqa: BLE001 — logging must never crash
        pass


def color_argb(color):
    """(A, R, G, B) of a .NET Color (or a fake with A/R/G/B attrs),
    or None when unreadable. Never raises.

    System.Drawing.Color.Transparent is (0, 255, 255, 255) and
    opaque White is (255, 255, 255, 255) — the alpha byte is the
    whole difference, which is why BUILD 42's object-repr log
    could not tell them apart.
    """
    if color is None:
        return None
    try:
        return (int(color.A), int(color.R), int(color.G), int(color.B))
    except Exception:  # noqa: BLE001 — not a colour, unreadable
        return None


def format_argb(argb):
    """'ARGB=(0,255,255,255)' for a tuple, 'ARGB=unreadable' for None."""
    if argb is None:
        return "ARGB=unreadable"
    try:
        return "ARGB=(%d,%d,%d,%d)" % tuple(argb)
    except Exception:  # noqa: BLE001 — malformed input
        return "ARGB=unreadable"


def is_transparent(argb):
    """True only when the ARGB tuple is Transparent (alpha 0)."""
    try:
        return argb is not None and int(argb[0]) == 0
    except Exception:  # noqa: BLE001 — malformed input
        return False


def _transparent_color(color=None):
    """System.Drawing.Color.Transparent, or the injected `color`.

    Same lazy pythonnet import as jarvis_build42 (the CLR is only
    loaded once webview.start() runs on Windows). Returns None
    when the colour cannot be obtained — the caller then logs it
    and skips the set. Never raises.
    """
    if color is not None:
        return color
    try:
        import clr  # noqa: F401  (pythonnet; loaded by pywebview)
        clr.AddReference("System.Drawing")
        from System.Drawing import Color
        return Color.Transparent
    except Exception:  # noqa: BLE001 — no CLR here, log + skip
        return None


def log_color_state(log, prefix, native):
    """Read back + log the ARGB of BackColor and (if reachable)
    DefaultBackgroundColor, each on its own line:

      <prefix>: BackColor reads back ARGB=(0,255,255,255)
      <prefix>: DefaultBackgroundColor reads back ARGB=(...)

    Unreadable values log as ARGB=unreadable; a missing webview
    logs as "native.webview not reachable"; a raising getter logs
    as "... read FAILED". Returns a dict with the two ARGB tuples
    (or None each). Never raises.
    """
    out = {"BackColor": None, "DefaultBackgroundColor": None}
    # 1. Form BackColor.
    try:
        out["BackColor"] = color_argb(getattr(native, "BackColor", None))
        _safe_log(log, "%s: BackColor reads back %s"
                  % (prefix, format_argb(out["BackColor"])))
    except Exception as e:  # noqa: BLE001 — log + continue
        _safe_log(log, "%s: BackColor read FAILED: %r" % (prefix, e))
    # 2. WebView2 DefaultBackgroundColor.
    try:
        wv = getattr(native, "webview", None)
        if wv is None:
            _safe_log(log, "%s: native.webview not reachable "
                           "(no webview attribute)" % prefix)
        else:
            out["DefaultBackgroundColor"] = color_argb(
                getattr(wv, "DefaultBackgroundColor", None))
            _safe_log(log, "%s: DefaultBackgroundColor reads back %s"
                      % (prefix,
                         format_argb(out["DefaultBackgroundColor"])))
    except Exception as e:  # noqa: BLE001 — log + continue
        _safe_log(log, "%s: DefaultBackgroundColor read FAILED: %r"
                  % (prefix, e))
    return out


def _run_on_ui_thread(form, fn, log=None, action_type=None):
    """Run fn on the UI thread; True when fn ran, False otherwise.

    The `loaded` event runs on a background thread, so when
    form.InvokeRequired is true the call is marshalled with
    form.Invoke (a System.Action delegate when `action_type` is
    given, else a plain callable — pythonnet converts it); when
    false it is called directly. If Invoke itself fails, fn is
    called directly as a last resort (fn is defensive and never
    raises). Never raises.
    """
    try:
        if getattr(form, "InvokeRequired", False):
            try:
                if action_type is not None:
                    form.Invoke(action_type(fn))
                else:
                    try:
                        from System import Action
                        form.Invoke(Action(fn))
                    except Exception:  # noqa: BLE001 — auto-convert
                        form.Invoke(fn)
            except Exception as e:  # noqa: BLE001 — last resort
                _safe_log(log, "loaded: Invoke FAILED (%r), trying "
                               "direct call" % (e,))
                try:
                    fn()
                except Exception:  # noqa: BLE001 — fn is defensive
                    return False
            return True
        fn()
        return True
    except Exception:  # noqa: BLE001 — never raises
        return False


def make_loaded_handler(window, log=None, color=None):
    """Return a `loaded`-event handler for the given pywebview Window.

    The handler runs AFTER the page has loaded (the `loaded`
    event fires on NavigationCompleted). It re-sets, on the UI
    thread, window.native.BackColor and
    window.native.webview.DefaultBackgroundColor to Transparent —
    the second attempt in case the before_show set (BUILD 42) was
    too early and the values were reset to White afterwards (H2).
    It logs the ARGB of both values BEFORE the re-set (the key H1
    diagnostic: what did before_show actually leave behind once
    the page has loaded?) and AFTER it, via log_color_state.
    Defensive: native None / webview missing / a raising setter
    are all logged, never raised, and never block the window.
    Returns the handler (a no-arg callable).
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
        # ARGB BEFORE the re-set — what before_show left behind.
        log_color_state(log, "loaded: before re-set", native)

        def _apply():
            transparent = _transparent_color(color)
            if transparent is None:
                _safe_log(log, "loaded: Color.Transparent unavailable "
                               "(no CLR / pythonnet)")
                return
            try:
                native.BackColor = transparent
                _safe_log(log, "loaded: BackColor set to Transparent")
            except Exception as e:  # noqa: BLE001 — log + continue
                _safe_log(log, "loaded: BackColor set FAILED: %r" % (e,))
            try:
                wv = getattr(native, "webview", None)
                if wv is None:
                    _safe_log(log, "loaded: native.webview not "
                                   "reachable (no webview attribute)")
                else:
                    wv.DefaultBackgroundColor = transparent
                    _safe_log(log, "loaded: DefaultBackgroundColor set "
                                   "to Transparent")
            except Exception as e:  # noqa: BLE001 — log + continue
                _safe_log(log, "loaded: DefaultBackgroundColor set "
                               "FAILED: %r" % (e,))

        _run_on_ui_thread(native, _apply, log=log)
        # ARGB AFTER the re-set — did the second attempt stick?
        log_color_state(log, "loaded: after re-set", native)
    return handler


def register_loaded(window, log=None, color=None):
    """Register the loaded handler on window.events.loaded.

    Returns the handler on success, None when the window has no
    loaded event or registration raised. Logs the outcome.
    Never raises.
    """
    handler = make_loaded_handler(window, log=log, color=color)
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


def log_pywebview_version(log, webview_module=None):
    """Log the pywebview version the exe actually uses.

    `webview_module` is injectable for tests; without it, webview
    is imported. Logs "pywebview version: 6.2.1" (or whatever
    __version__ says) or "pywebview version: unknown" when the
    module or its version cannot be read. Returns the version
    string. Never raises.
    """
    version = "unknown"
    try:
        mod = webview_module
        if mod is None:
            import webview as mod
        version = str(getattr(mod, "__version__", None) or "unknown")
    except Exception:  # noqa: BLE001 — version is best-effort
        version = "unknown"
    _safe_log(log, "pywebview version: %s" % version)
    return version
