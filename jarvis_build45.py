"""BUILD 45 — WHITE BACKGROUND: DWM GLASS + OPAQUE BLACK BackColor.

Faizan (2026-12-07) confirmed he IS running BUILD 44 (title says
BUILD 44), yet the white background is STILL there ("same thing
again"). But the BUILD 44 jarvis.log is COMPLETE this time — the
handler did NOT hang — and it PROVES both values are Transparent:

    before re-set: BackColor reads back ARGB=(0,255,255,255)
    before re-set: DefaultBackgroundColor reads back ARGB=(0,255,255,255)
    after re-set:  BackColor reads back ARGB=(0,255,255,255)
    after re-set:  DefaultBackgroundColor reads back ARGB=(0,255,255,255)

ARGB=(0,255,255,255) means A=0 = Transparent. So the Form's
BackColor IS Transparent AND the WebView2's DefaultBackgroundColor
IS Transparent — before AND after the re-set — yet the window still
renders white. That CLOSES the BUILD 41–44 line of work: setting
BackColor / DefaultBackgroundColor to Transparent can NEVER fix
this, because a top-level WinForms Form does NOT become see-through
from BackColor=Transparent — Microsoft's own docs say setting
BackColor to Transparent "actually passes the background painting
to the parent control", and a top-level Form has no parent, so it
paints opaque white. The WebView2's transparent pixels then show
the Form's opaque white surface (Microsoft's DefaultBackgroundColor
doc: transparent "will result in showing hosting app content").
The property values were correct and irrelevant; the problem is in
the rendering/compositing path BELOW them. Do NOT set either
property to Transparent again as a fix.

Fix (this module, wired in _run_mini) — DWM glass, the
Microsoft-documented canonical mechanism, and the same mechanism
Tauri/Electron use for transparent WebView2 windows (see
BUILD45-PLAN.md §6.1/§6.4 for the full evidence and the
head-to-head with the TransparencyKey backup):

1. Form BackColor = opaque BLACK, ARGB=(255,0,0,0) — NOT
   Transparent. This is the glass recipe's "paint black" half:
   GDI black has the bit pattern 0x00000000, identical to 100%
   transparent ARGB, so the Form's surface gets alpha 0. The
   character's own black parts (sunglasses, shirt) are opaque
   black ARGB=(255,0,0,0) — a different bit pattern — and stay
   fully visible; DWM reads the ALPHA channel, not the colour.
2. DwmExtendFrameIntoClientArea(hwnd, margins{-1,-1,-1,-1}) —
   the "sheet of glass" effect — so DWM treats the whole client
   area as glass and honours the rendered content's per-pixel
   alpha. Re-applied in the loaded handler (composition-toggle
   cover). The b36 empty-region DwmEnableBlurBehindWindow thread
   is KEPT (it is complementary: it makes DWM honour the window's
   alpha — and now the alpha will actually be 0).
3. DefaultBackgroundColor stays Transparent (b42/b44 already do
   this); the WebView2 keeps working as an ordinary child HWND —
   no layered window, so none of WebView2's known layered-window
   fragility applies.

Why the b42 handler is REPLACED (not kept alongside): it sets
BackColor to Transparent — the OPPOSITE of what BUILD 45 needs.
Two before_show handlers setting opposite colours would race.
The b45 handler does everything the b42 handler did (BackColor +
WebView2 background + ARGB logging) with Black instead of
Transparent, plus the glass call. And the b41 fallback thread is
NOT started for the cat window in BUILD 45 either — it also sets
BackColor to Transparent, which would overwrite the black. Their
modules stay in the repo; only the registrations are skipped.
The b44 loaded handler IS kept (it re-sets the colours on the UI
thread and never hangs); the b45 loaded handler runs alongside it
and re-applies the glass call.

One cosmetic caveat (tell Faizan, do not hide it): a glass area
shows the desktop slightly BLURRED behind the 180x180 window —
that is what Aero glass is. If he dislikes the blur, the backup
is TransparencyKey (BUILD45-PLAN-TRANSPARENCYKEY.md) — a crisp
cutout, but unproven for WebView2's DirectComposition path.

Pure-logic module: no imports with side effects, no windows.
The .NET objects, the DWM API and the log callable are injectable
for tests. This module NEVER imports jarvis.py (jarvis.py passes
a log callable in); logging must never crash the app.
"""

import ctypes

try:
    import jarvis_build43 as b43
except Exception:  # noqa: BLE001 — b43 is always present in the zip
    b43 = None

BUILD45_MARKER = ("BUILD 45 — WHITE BACKGROUND: DWM glass "
                  "(DwmExtendFrameIntoClientArea margins -1) + Form "
                  "BackColor = opaque Black; TransparencyKey is the "
                  "backup if glass is proven not to work")

# The exact strings the UI must show (marker).
MINI_TITLE_BUILD_TAG = "BUILD 45"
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


class MARGINS(ctypes.Structure):
    """Win32 MARGINS struct (DwmExtendFrameIntoClientArea).

    Four c_int fields, exactly as Microsoft documents them:
    cxLeftWidth, cxRightWidth, cyTopHeight, cyBottomHeight.
    All -1 means "extend the frame over the entire window"
    (the sheet-of-glass effect).
    """
    _fields_ = [("cxLeftWidth", ctypes.c_int),
                ("cxRightWidth", ctypes.c_int),
                ("cyTopHeight", ctypes.c_int),
                ("cyBottomHeight", ctypes.c_int)]


# The glass margins: extend the frame over the WHOLE window.
GLASS_MARGINS = (-1, -1, -1, -1)


def _safe_log(log, line):
    """Call the injected log callable; never raises."""
    if log is None:
        return
    try:
        log(line)
    except Exception:  # noqa: BLE001 — logging must never crash
        pass


def format_hresult(hr):
    """'0x00000000 (S_OK)' for 0, '0x80070057' for a failure
    HRESULT, 'unavailable' for None. Never raises."""
    if hr is None:
        return "unavailable"
    try:
        value = int(hr) & 0xFFFFFFFF
    except Exception:  # noqa: BLE001 — malformed input
        return "unavailable"
    if value == 0:
        return "0x00000000 (S_OK)"
    return "0x%08X" % value


def _load_dwmapi():
    """ctypes.windll.dwmapi on Windows, None anywhere else.
    Never raises."""
    try:
        import ctypes as _ctypes
        return _ctypes.windll.dwmapi
    except Exception:  # noqa: BLE001 — not Windows, no dwmapi
        return None


def extend_frame_glass(hwnd, dwmapi=None):
    """DwmExtendFrameIntoClientArea(hwnd, margins{-1,-1,-1,-1}).

    Returns the HRESULT as an int (0 = S_OK), or None when the
    DWM API is unavailable (not Windows) or the call raised.
    `dwmapi` is injectable for tests (a fake with a
    DwmExtendFrameIntoClientArea(hwnd, margins) method); without
    it, ctypes.windll.dwmapi is loaded. The MARGINS struct is
    passed by reference (ctypes does that automatically for
    Structure instances). argtypes/restype are set defensively
    (a fake object has no such attributes — that failure is
    ignored). Never raises.
    """
    api = dwmapi if dwmapi is not None else _load_dwmapi()
    if api is None:
        return None
    try:
        try:
            api.DwmExtendFrameIntoClientArea.argtypes = [
                ctypes.c_void_p, ctypes.POINTER(MARGINS)]
            api.DwmExtendFrameIntoClientArea.restype = ctypes.c_long
        except Exception:  # noqa: BLE001 — fake has no argtypes
            pass
        margins = MARGINS(*GLASS_MARGINS)
        hr = api.DwmExtendFrameIntoClientArea(hwnd, margins)
        return int(hr)
    except Exception:  # noqa: BLE001 — call failed, log + return None
        return None


def dwm_composition_enabled(dwmapi=None):
    """DwmIsCompositionEnabled — True/False, or None when the DWM
    API is unavailable or the call raised. Never raises.

    BOOL is a 4-byte int, so the out-parameter is a c_int (not a
    c_bool — a 1-byte bool would be overwritten past its end by
    the 4-byte BOOL write).
    """
    api = dwmapi if dwmapi is not None else _load_dwmapi()
    if api is None:
        return None
    try:
        try:
            api.DwmIsCompositionEnabled.argtypes = [
                ctypes.POINTER(ctypes.c_int)]
            api.DwmIsCompositionEnabled.restype = ctypes.c_long
        except Exception:  # noqa: BLE001 — fake has no argtypes
            pass
        enabled = ctypes.c_int(0)
        hr = api.DwmIsCompositionEnabled(ctypes.byref(enabled))
        if int(hr) != 0:
            return None
        return bool(enabled.value)
    except Exception:  # noqa: BLE001 — call failed, return None
        return None


def _black_color(color=None):
    """System.Drawing.Color.Black (opaque, ARGB=(255,0,0,0)),
    or the injected `color`.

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
        return Color.Black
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


def _log_backcolor_readback(log, prefix, native):
    """Log '<prefix>: BackColor reads back ARGB=(...)' for the
    Form's BackColor (reuses b43.color_argb/format_argb — no
    third copy of the ARGB logic). Never raises."""
    try:
        if b43 is None:
            _safe_log(log, "%s: BackColor reads back ARGB=unreadable"
                      % prefix)
            return
        argb = b43.color_argb(getattr(native, "BackColor", None))
        _safe_log(log, "%s: BackColor reads back %s"
                  % (prefix, b43.format_argb(argb)))
    except Exception as e:  # noqa: BLE001 — log + continue
        _safe_log(log, "%s: BackColor read FAILED: %r" % (prefix, e))


def _log_webview_readback(log, prefix, native):
    """Log '<prefix>: DefaultBackgroundColor reads back ARGB=(...)'
    for native.webview (reuses b43.color_argb/format_argb).
    Never raises."""
    try:
        wv = getattr(native, "webview", None)
        if wv is None:
            _safe_log(log, "%s: native.webview not reachable "
                           "(no webview attribute)" % prefix)
            return
        if b43 is None:
            _safe_log(log, "%s: DefaultBackgroundColor reads back "
                           "ARGB=unreadable" % prefix)
            return
        argb = b43.color_argb(
            getattr(wv, "DefaultBackgroundColor", None))
        _safe_log(log, "%s: DefaultBackgroundColor reads back %s"
                  % (prefix, b43.format_argb(argb)))
    except Exception as e:  # noqa: BLE001 — log + continue
        _safe_log(log, "%s: DefaultBackgroundColor read FAILED: %r"
                  % (prefix, e))


def make_before_show_handler(window, log=None, dwmapi=None,
                             color=None, transparent=None):
    """Return a `before_show`-event handler for the given pywebview
    Window.

    Runs synchronously on the STA UI thread (before_show's Event
    has should_lock=True), AFTER BrowserForm(...) returns (so
    window.native is set and the handle exists) and BEFORE the
    first Show. It does, in order, DIRECTLY (no form.Invoke, no
    delegate — same as b42):

    1. Log whether DWM composition is enabled.
    2. Set native.BackColor = opaque BLACK (ARGB=(255,0,0,0)) —
       the glass recipe's "paint black" half — and log the
       ARGB read-back.
    3. Set native.webview.DefaultBackgroundColor = Transparent
       (kept from b42/b44) and log the ARGB read-back.
    4. Call DwmExtendFrameIntoClientArea(hwnd, margins -1) — the
       glass extension — and log the HRESULT.

    `color` is the injected opaque-Black colour object (None ->
    lazy Color.Black from the CLR); `transparent` is the injected
    Transparent colour object (None -> b43._transparent_color).
    Two colours are needed here, unlike b42–b44 which needed one
    — hence the extra `transparent` keyword. `dwmapi` is the
    injectable DWM API (None -> ctypes.windll.dwmapi).
    Defensive: native None / missing webview / a raising setter /
    a failing DWM call are all logged, never raised, and never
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
        # 0. DWM composition — the glass call needs it on.
        enabled = dwm_composition_enabled(dwmapi)
        _safe_log(log, "before_show: DWM composition enabled: %s"
                  % (enabled,))
        # 1. BackColor = opaque BLACK (not Transparent — that was
        # the BUILD 41–44 approach and it cannot make a top-level
        # Form see-through; black is the glass recipe's paint).
        black = _black_color(color)
        if black is None:
            _safe_log(log, "before_show: Color.Black unavailable "
                           "(no CLR / pythonnet)")
        else:
            try:
                native.BackColor = black
                _safe_log(log, "before_show: BackColor set to Black")
            except Exception as e:  # noqa: BLE001 — log + continue
                _safe_log(log, "before_show: BackColor set FAILED: %r"
                          % (e,))
        _log_backcolor_readback(log, "before_show", native)
        # 2. DefaultBackgroundColor stays Transparent (kept).
        transp = _transparent_color(transparent)
        if transp is None:
            _safe_log(log, "before_show: Color.Transparent unavailable "
                           "(no CLR / pythonnet)")
        else:
            try:
                wv = getattr(native, "webview", None)
                if wv is None:
                    _safe_log(log, "before_show: native.webview not "
                                   "reachable (no webview attribute)")
                else:
                    wv.DefaultBackgroundColor = transp
                    _safe_log(log, "before_show: DefaultBackgroundColor "
                                   "set to Transparent")
            except Exception as e:  # noqa: BLE001 — log + continue
                _safe_log(log, "before_show: DefaultBackgroundColor set "
                               "FAILED: %r" % (e,))
        _log_webview_readback(log, "before_show", native)
        # 3. Glass: extend the frame over the whole window.
        hwnd = _hwnd_of(native)
        if hwnd is None:
            _safe_log(log, "before_show: no HWND (cannot extend "
                           "frame into client area)")
        else:
            hr = extend_frame_glass(hwnd, dwmapi=dwmapi)
            _safe_log(log, "before_show: ExtendFrameIntoClientArea "
                           "HRESULT=%s" % format_hresult(hr))
    return handler


def register_before_show(window, log=None, dwmapi=None,
                         color=None, transparent=None):
    """Register the before_show handler on window.events.before_show.

    Returns the handler on success, None when the window has no
    before_show event or registration raised. Logs the outcome.
    Never raises.
    """
    handler = make_before_show_handler(window, log=log, dwmapi=dwmapi,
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


def make_loaded_handler(window, log=None, dwmapi=None):
    """Return a `loaded`-event handler for the given pywebview Window.

    Runs AFTER the page has loaded (the `loaded` event fires on
    NavigationCompleted). It re-applies the glass extension
    (Microsoft documents that DwmExtendFrameIntoClientArea "must be
    called whenever DWM composition is toggled", so re-applying
    after page load covers a composition toggle and any too-early
    first call) and logs the HRESULT + both ARGB read-backs.

    The loaded event runs its handlers on a BACKGROUND thread
    (should_lock=False), so — the BUILD 44 lesson — the handler
    itself, running on the background thread, ONLY reads
    `window.native` (a plain Python attribute — proven safe by the
    BUILD 43 log reaching "native found") and then marshals the
    ENTIRE operation to the UI thread in ONE Invoke via
    b43._run_on_ui_thread. It NEVER touches `native.webview`,
    `native.Handle` or `DefaultBackgroundColor` on the background
    thread — that is exactly what hung the BUILD 43 handler.
    Defensive: native None / b43 missing / missing webview / a
    failing DWM call are all logged, never raised, and never block
    the window. Returns the handler (a no-arg callable).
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
                           "(cannot re-apply glass)")
            return

        def _work():
            # Runs ON THE UI THREAD (via _run_on_ui_thread). ALL
            # WinForms / HWND access happens here — the HWND read,
            # the glass re-application, both ARGB read-backs.
            # Nothing in here runs on the background thread.
            try:
                hwnd = _hwnd_of(native)
                if hwnd is None:
                    _safe_log(log, "loaded: no HWND (cannot re-apply "
                                   "glass)")
                else:
                    hr = extend_frame_glass(hwnd, dwmapi=dwmapi)
                    _safe_log(log, "loaded: ExtendFrameIntoClientArea "
                                   "re-applied HRESULT=%s"
                              % format_hresult(hr))
                # ARGB read-backs — did the black BackColor and the
                # transparent WebView2 background stick?
                b43.log_color_state(log, "loaded", native)
            except Exception as e:  # noqa: BLE001 — _work never raises
                _safe_log(log, "loaded: work FAILED: %r" % (e,))

        b43._run_on_ui_thread(native, _work, log=log)
    return handler


def register_loaded(window, log=None, dwmapi=None):
    """Register the loaded handler on window.events.loaded.

    Returns the handler on success, None when the window has no
    loaded event or registration raised. Logs the outcome.
    Never raises.
    """
    handler = make_loaded_handler(window, log=log, dwmapi=dwmapi)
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
