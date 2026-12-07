"""BUILD 44 — WHITE BACKGROUND: UI-THREAD-ONLY WebView2 ACCESS.

Faizan (2026-12-07) confirmed he IS running BUILD 43 (title says
BUILD 43), yet the white background is STILL there. But the BUILD 43
jarvis.log revealed the EXACT failure point. The log has ONLY five
BUILD43 lines:

    pywebview version: unknown
    loaded: handler registered
    loaded: handler ran
    loaded: native found: BrowserForm
    loaded: before re-set: BackColor reads back ARGB=(0,255,255,255)

and then NOTHING — no DefaultBackgroundColor line, no re-set lines,
no after re-set lines. So the BUILD 43 loaded handler STOPPED
(hung) right after reading BackColor, when it tried to access
`native.webview` / `wv.DefaultBackgroundColor` from the BACKGROUND
thread. WinForms controls are NOT thread-safe: touching them from
a non-UI thread can hang/deadlock (the before_show handler works
because it runs synchronously on the STA UI thread, while the
`loaded` event runs its handlers on a background thread). The
BackColor read-back PROVES BackColor IS Transparent (A=0) — the
Form is fine. The WebView2's DefaultBackgroundColor is still
UNKNOWN (the read never finished) and the re-set NEVER RAN (the
handler hung first). That is why the background is still white:
the WebView2 is (almost certainly) still opaque white.
Also note: pywebview version logged as "unknown"
(webview.__version__ not readable in the exe) — kept logging it,
but it is not the cause.

Fix (this module, wired in _run_mini): the loaded handler
marshals the ENTIRE operation to the UI thread in ONE Invoke —
read BackColor ARGB, read DefaultBackgroundColor ARGB (before),
set both to Transparent, read both ARGB back (after) — all inside
a single function passed to the UI thread. The handler itself
(running on the background thread) ONLY reads `window.native`
(a plain Python attribute on the pywebview Window object — proven
safe by the BUILD 43 log, which reached "native found") and then
calls the single UI-thread function. It NEVER does
`getattr(native, "webview", None)` or
`getattr(wv, "DefaultBackgroundColor", None)` on the background
thread. The ARGB / UI-thread helpers are reused from
jarvis_build43 (color_argb, format_argb, log_color_state,
_transparent_color, _run_on_ui_thread) — NOT duplicated a third
time.

Why the BUILD 43 registration is REMOVED (not kept alongside):
pywebview 6.2.1 `webview/event.py` — `Event.set()` with
should_lock=False starts ONE background thread running
`execute()`, which loops over ALL handlers SEQUENTIALLY in that
single thread. The BUILD 43 handler HANGS (never returns, never
raises), so any handler registered AFTER it in the same
`loaded._items` list would NEVER run. Keeping b43's registration
would therefore silently block this module's handler — the exact
opposite of harmless. So jarvis.py registers ONLY b44's loaded
handler now; b43's module stays (helpers + version log), but
`b43.register_loaded` is no longer called. See
tests/test_build44.py::TestHandlerOrdering for the proof.

Pure-logic module: no imports with side effects, no windows.
The .NET objects and the log callable are injectable for tests.
This module NEVER imports jarvis.py (jarvis.py passes a log
callable in); logging must never crash the app.
"""

try:
    import jarvis_build43 as b43
except Exception:  # noqa: BLE001 — b43 is always present in the zip
    b43 = None

BUILD44_MARKER = ("BUILD 44 — WHITE BACKGROUND: UI-thread-only "
                  "WebView2 access (single Invoke) + ARGB read-back "
                  "logging")

# The exact strings the UI must show (marker).
MINI_TITLE_BUILD_TAG = "BUILD 44"
SETTINGS_BUILD44_LINE = "BUILD 44"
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


def make_loaded_handler(window, log=None, color=None):
    """Return a `loaded`-event handler for the given pywebview Window.

    The handler runs AFTER the page has loaded (the `loaded`
    event fires on NavigationCompleted). It marshals the ENTIRE
    operation to the UI thread in ONE Invoke: read both ARGBs
    (before), re-set BackColor + DefaultBackgroundColor to
    Transparent, read both ARGBs back (after). The handler itself,
    running on the background thread, ONLY reads `window.native`
    (a plain Python attribute — safe off the UI thread, proven by
    the BUILD 43 log reaching "native found") and then calls the
    single UI-thread function. It NEVER touches `native.webview`
    or `DefaultBackgroundColor` on the background thread — that
    is exactly what hung the BUILD 43 handler.
    Defensive: native None / b43 missing / webview missing / a
    raising setter are all logged, never raised, and never block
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
                           "(cannot read/set colours)")
            return

        def _work():
            # Runs ON THE UI THREAD (via _run_on_ui_thread). ALL
            # WinForms property access happens here — BackColor
            # reads, webview reads, both sets, both read-backs.
            # Nothing in here runs on the background thread.
            try:
                # ARGB BEFORE the re-set — what before_show left
                # behind once the page has loaded (the H1 proof).
                b43.log_color_state(log, "loaded: before re-set", native)
                # Re-set both to Transparent.
                transparent = b43._transparent_color(color)
                if transparent is None:
                    _safe_log(log, "loaded: Color.Transparent "
                                   "unavailable (no CLR / pythonnet)")
                else:
                    try:
                        native.BackColor = transparent
                        _safe_log(log, "loaded: BackColor set to "
                                       "Transparent")
                    except Exception as e:  # noqa: BLE001 — log + continue
                        _safe_log(log, "loaded: BackColor set FAILED: %r"
                                  % (e,))
                    try:
                        wv = getattr(native, "webview", None)
                        if wv is None:
                            _safe_log(log, "loaded: native.webview not "
                                           "reachable (no webview "
                                           "attribute)")
                        else:
                            wv.DefaultBackgroundColor = transparent
                            _safe_log(log, "loaded: DefaultBackgroundColor "
                                           "set to Transparent")
                    except Exception as e:  # noqa: BLE001 — log + continue
                        _safe_log(log, "loaded: DefaultBackgroundColor set "
                                       "FAILED: %r" % (e,))
                # ARGB AFTER the re-set — did the second attempt stick?
                b43.log_color_state(log, "loaded: after re-set", native)
            except Exception as e:  # noqa: BLE001 — _work never raises
                _safe_log(log, "loaded: work FAILED: %r" % (e,))

        b43._run_on_ui_thread(native, _work, log=log)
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
