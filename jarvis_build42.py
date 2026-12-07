"""BUILD 42 — CAT WINDOW TRANSPARENT VIA before_show (UI thread) +
FULL ARM (shoulder-to-hand) + jarvis.log transparency trace.

Faizan (2026-12-07) confirmed the mini title says BUILD 41, so he
IS running the BUILD 41 exe — the fixes are in the exe but do not
work on his PC. Investigation (BUILD42-PLAN.md) ruled out old exe /
missing files / stale cache / page background and found the real
causes:

1. WHITE BACKGROUND — BUILD 41's BackColor set silently fails.
   It runs on a BACKGROUND thread and depends on form.Invoke with
   a pythonnet Action delegate wrapping a Python lambda. If Invoke
   or the delegate creation throws, the code catches it and returns
   False — with NO log, NO visible trace — and falls back to the
   BUILD 36 DWM-only path, which cannot fix an opaque Form. The
   fix: set BackColor on the STA UI thread via pywebview's
   `before_show` event. pywebview 6.2.1 (window.py line 166):
   `before_show = Event(self, True)` — should_lock=True, so its
   handlers run SYNCHRONOUSLY on the calling thread; and
   winforms.py create_window() calls before_show.set() AFTER
   BrowserForm(...) returns (so window.native is set and the
   handle exists) and BEFORE the first Show — and create() runs
   on the STA UI thread. So a before_show handler sets, DIRECTLY
   (NO form.Invoke, NO delegate):
     window.native.BackColor = System.Drawing.Color.Transparent
     window.native.webview.DefaultBackgroundColor =
         System.Drawing.Color.Transparent
   (native.webview IS the real WebView2 control: winforms.py sets
   self.webview = self.browser.webview, and EdgeChrome sets
   self.webview = WebView2().) The BUILD 41 background thread is
   KEPT as a fallback. Every step is LOGGED to jarvis.log, so if
   BUILD 42 still shows white, the log tells us why instead of
   another blind guess.

2. ARMS — the arm part was only a hand/forearm blob whose narrow
   24 px neck sat just below the shoulder pivot, so when it
   rotated it swung as a detached diagonal bar. The re-cut adds a
   rotation-invariant white shoulder cap (a disc centred on the
   shoulder pivot) merged with the hand blob, so the arm reads as
   ONE connected limb in rest / talking / wave / portal. The cap
   is the arm's own fur white; the arm stays ALL WHITE (0
   non-white px); the hand's pixels are unchanged; the body part
   is untouched. See recut_arms.py and render_arms.py.

Pure-logic module: no imports with side effects, no windows.
The .NET objects and the log callable are injectable for tests.
This module NEVER imports jarvis.py (jarvis.py passes a log
callable in); logging must never crash the app.
"""

BUILD42_MARKER = ("BUILD 42 — CAT WINDOW TRANSPARENT VIA before_show "
                  "(UI thread, no Invoke) + FULL ARM (shoulder-to-hand) "
                  "+ jarvis.log transparency trace")

# The exact strings the UI must show (marker).
MINI_TITLE_BUILD_TAG = "BUILD 42"
SETTINGS_BUILD42_LINE = "BUILD 42"
SETTINGS_BUILD41_LINE = "BUILD 41"
SETTINGS_BUILD40_LINE = "BUILD 40"
SETTINGS_BUILD39_LINE = "BUILD 39"
SETTINGS_BUILD38_LINE = "BUILD 38"

# The cat window's title, as created in _run_mini.
CAT_WINDOW_TITLE = "Dextor"


def _transparent_color(color=None):
    """System.Drawing.Color.Transparent, or the injected `color`.

    The pythonnet import is lazy: the CLR is only loaded once
    webview.start() runs on Windows. Returns None when the colour
    cannot be obtained (non-Windows, no CLR, no pythonnet) — the
    caller then logs it and skips the set. Never raises.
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


def _safe_log(log, line):
    """Call the injected log callable; never raises."""
    if log is None:
        return
    try:
        log(line)
    except Exception:  # noqa: BLE001 — logging must never crash
        pass


def make_before_show_handler(window, log=None, color=None):
    """Return a before_show handler for the given pywebview Window.

    The handler runs synchronously on the STA UI thread (before_show
    has should_lock=True), with window.native already set, before
    the first Show. It sets DIRECTLY — NO form.Invoke, NO delegate:
      window.native.BackColor = Color.Transparent
      window.native.webview.DefaultBackgroundColor = Color.Transparent
    (the webview re-set is belt and braces in case the init-time
    set did not stick; the webview attribute chain is guarded with
    try/except since it may differ, and a failure is logged, not
    raised). Every step is logged via `log` (a callable taking a
    str; None means no logging). The handler is defensive: if
    native is None or the .NET access fails, it logs the failure
    and returns normally — it never raises and never blocks the
    window from showing. Returns the handler (a no-arg callable).
    """
    def handler():
        _safe_log(log, "before_show: handler ran")
        native = None
        try:
            native = getattr(window, "native", None)
        except Exception as e:  # noqa: BLE001 — log + return
            _safe_log(log, "before_show: native lookup FAILED: %r" % (e,))
            return
        if native is None:
            _safe_log(log, "before_show: native is None "
                           "(form not created yet)")
            return
        _safe_log(log, "before_show: native found: %s"
                  % type(native).__name__)
        # 1. Form BackColor — the layer BUILD 41 tried to fix.
        try:
            transparent = _transparent_color(color)
            if transparent is None:
                _safe_log(log, "before_show: Color.Transparent "
                               "unavailable (no CLR / pythonnet)")
            else:
                native.BackColor = transparent
                _safe_log(log, "before_show: BackColor set to "
                               "Transparent")
        except Exception as e:  # noqa: BLE001 — log + continue
            _safe_log(log, "before_show: BackColor set FAILED: %r"
                      % (e,))
        # 2. WebView2 DefaultBackgroundColor — re-set after init.
        try:
            wv = getattr(native, "webview", None)
            if wv is None:
                _safe_log(log, "before_show: native.webview not "
                               "reachable (no webview attribute)")
            else:
                _safe_log(log, "before_show: webview found: %s"
                          % type(wv).__name__)
                try:
                    transparent = _transparent_color(color)
                    if transparent is None:
                        _safe_log(log, "before_show: Color.Transparent "
                                       "unavailable for webview set")
                    else:
                        wv.DefaultBackgroundColor = transparent
                        _safe_log(log, "before_show: "
                                       "DefaultBackgroundColor set to "
                                       "Transparent")
                except Exception as e:  # noqa: BLE001
                    _safe_log(log, "before_show: DefaultBackgroundColor "
                                   "set FAILED: %r" % (e,))
                try:
                    val = getattr(wv, "DefaultBackgroundColor", None)
                    _safe_log(log, "before_show: DefaultBackgroundColor "
                                   "reads back as %r" % (val,))
                except Exception as e:  # noqa: BLE001
                    _safe_log(log, "before_show: DefaultBackgroundColor "
                                   "read FAILED: %r" % (e,))
        except Exception as e:  # noqa: BLE001 — log + return normally
            _safe_log(log, "before_show: webview chain FAILED: %r" % (e,))
    return handler


def register_before_show(window, log=None, color=None):
    """Register the before_show handler on window.events.before_show.

    Returns the handler on success, None when the window has no
    before_show event or registration raised. Logs the outcome.
    Never raises.
    """
    handler = make_before_show_handler(window, log=log, color=color)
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
