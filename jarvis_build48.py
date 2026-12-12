"""BUILD 48 — REVERT candidate (a) + glow removal + immediate load.

Faizan tested BUILD 47 (candidate (a): transparent=True removed +
WS_EX_COMPOSITED) on his PC on 2026-12-11 and it FAILED WORSE:
the character still did not load properly, now the HANDS vanish
too, there is a glowing effect around the character, the tail
leaves an outline trail behind it when it moves, and the
character must load immediately. BUILD 48 fixes all of it
together:

1. WINDOW CONFIG REVERT (jarvis.py): the b47 before_show
   registration is REMOVED (WS_EX_COMPOSITED double-buffered
   painting fights the WebView2 DirectComposition child —
   vacated regions are not repainted promptly, which is the
   tail outline trail and the vanishing hands) and
   transparent=True is RESTORED on the cat window — the exact
   BUILD 46 window config (the known-best state: white
   background gone, chat + Settings back). The b46
   TransparencyKey handlers are untouched. jarvis_build47.py
   stays in the repo and stays bundled; it is simply no longer
   wired.

2. GLOW REMOVAL (dextor-cat.src.html): the canvas carried a CSS
   drop-shadow filter (cyan + gold aura, mood-coloured variants)
   — the visible "glowing effect around it" Faizan asked about —
   REMOVED. Plus the edge fringe: antialias:false,
   alphaTest:0.5 on the part materials, NearestFilter on the
   part textures, so no partial-alpha edge pixel can blend with
   the magenta form into a pinkish halo the colour key cannot
   remove (the key removes only exact #FF00FF). Hard pixel
   edges are the intended look — the character is Faizan's
   pixel-art image, used exactly as he made it.

3. IMMEDIATE LOAD (this module + the cat page): the cat window
   is created hidden; the page preloads ALL 7 part textures,
   renders one full frame, starts the animation loop, then
   signals readiness through the pywebview api
   (native_cat_ready). Only then does Python show the window —
   the character appears complete, instantly, no pop-in (the
   shirt-loading delay reported since BUILD 42). A safety
   fallback timer (5 seconds) shows the window regardless, so
   the cat can NEVER stay invisible if the signal fails (page
   error, old page, api bridge broken).

Honest note: BUILD 48 does NOT claim the flicker is eliminated.
The flicker's root is the TransparencyKey + DirectComposition
combination (BUILD47-PLAN.md §1); removing WS_EX_COMPOSITED
returns to the BUILD 46 flicker level at worst, and the hard
edges + no CSS filter may reduce its visibility — but only
Faizan's video on his PC proves what changed. No BackColor =
Transparent setters (BUILD 44 exhausted), no DWM glass (BUILD
45 exhausted), no key-colour switch, no animation throttling,
no animation/character/camera change.

Pure-logic module: no imports with side effects, no windows.
The show callable, the log callable and the timer factory are
injectable for tests. This module NEVER imports jarvis.py
(jarvis.py passes callables in); logging must never crash the
app, and the gate must never raise — a broken gate must never
leave the cat invisible or crash mini mode.
"""

import threading

BUILD48_MARKER = ("BUILD 48 — REVERT candidate (a) (Faizan tested "
                  "BUILD 47 on his PC 2026-12-11: hands vanishing, "
                  "tail outline trail, glow around the character, "
                  "slow loading) + glow removed (CSS drop-shadow "
                  "aura deleted, antialias off, alphaTest, "
                  "NearestFilter) + immediate load (cat window "
                  "hidden until all part textures loaded and "
                  "first frame rendered, 5s fallback) — flicker "
                  "elimination NOT claimed, only Faizan's video "
                  "proves it")

# The exact strings the UI must show (marker).
MINI_TITLE_BUILD_TAG = "BUILD 48"
SETTINGS_BUILD48_LINE = "BUILD 48"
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

# Safety fallback: if the page's ready signal never arrives
# (page error, broken api bridge), the cat window is shown
# anyway after this many seconds — the cat must NEVER stay
# invisible.
FALLBACK_SECONDS = 5.0


def _safe_log(log, line):
    """Call the injected log callable; never raises."""
    if log is None:
        return
    try:
        log(line)
    except Exception:  # noqa: BLE001 — logging must never crash
        pass


class ReadyGate:
    """Show-once gate for the cat window's first appearance.

    The window is created hidden. arm() starts the fallback
    timer; signal_ready() (called from the page through the
    pywebview api once every part texture has loaded and one
    full frame has rendered) shows the window immediately;
    if no signal arrives within `timeout` seconds the fallback
    shows it anyway. Whichever path fires first wins; the
    window is shown EXACTLY ONCE — a duplicate signal or a
    late fallback is logged and ignored. Every method is
    thread-safe (the signal arrives on a pywebview api thread,
    the fallback on a timer thread) and NEVER raises: a broken
    gate must never leave the cat invisible or crash mini mode.

    `show` is the window's show callable (window.show),
    `log` an optional log callable (area BUILD48 in jarvis.py),
    `timer_factory` an optional callable(seconds, fn) -> timer
    with start()/cancel() (threading.Timer by default; fakes
    in tests).
    """

    def __init__(self, show, log=None, timeout=FALLBACK_SECONDS,
                 timer_factory=None):
        self._show = show
        self._log = log
        self._timeout = float(timeout)
        self._timer_factory = timer_factory
        self._lock = threading.Lock()
        self._shown = False
        self._armed = False
        self._timer = None

    @property
    def shown(self):
        """True once the window has been shown (either path)."""
        with self._lock:
            return self._shown

    def arm(self):
        """Register the gate and start the fallback timer.

        Logs the registration (area BUILD48 via the injected
        log). Arming twice is a no-op (logged). Never raises.
        Returns True when armed (or already armed)."""
        with self._lock:
            if self._armed:
                _safe_log(self._log,
                          "ready-gate: already armed (ignored)")
                return True
            self._armed = True
        _safe_log(self._log,
                  "ready-gate: handler registered (cat window "
                  "hidden until page ready, fallback %.1fs)"
                  % self._timeout)
        try:
            factory = self._timer_factory or threading.Timer
            timer = factory(self._timeout, self._fallback)
            try:
                timer.daemon = True
            except Exception:  # noqa: BLE001 — fake timers
                pass
            with self._lock:
                self._timer = timer
            timer.start()
        except Exception as e:  # noqa: BLE001 — never raise
            # No fallback timer: show NOW rather than risk an
            # invisible cat. The ready signal can still arrive
            # later and will be logged as a duplicate.
            _safe_log(self._log,
                      "ready-gate: fallback timer FAILED: %r — "
                      "showing window immediately" % (e,))
            self._show_once("timer-failure")
        return True

    def signal_ready(self):
        """The page signalled: all part textures loaded, first
        frame rendered. Show the window now (exactly once).
        Returns True when this call showed the window, False
        when it was already shown. Never raises."""
        _safe_log(self._log, "ready-gate: ready signal received")
        return self._show_once("ready signal")

    def _fallback(self):
        """Fallback timer fired: no ready signal arrived in
        time. Show the window anyway. Never raises."""
        _safe_log(self._log,
                  "ready-gate: fallback fired (no ready signal "
                  "in %.1fs)" % self._timeout)
        self._show_once("fallback")

    def _show_once(self, reason):
        """Show the window exactly once, whichever path wins.
        The shown flag is set under the lock BEFORE show() is
        invoked, so racing signal/fallback threads can never
        show twice. A show() failure is logged, never raised.
        Returns True when this call performed the show."""
        with self._lock:
            if self._shown:
                _safe_log(self._log,
                          "ready-gate: already shown (%s ignored)"
                          % reason)
                return False
            self._shown = True
            timer = self._timer
            self._timer = None
        if timer is not None and reason != "fallback":
            try:
                timer.cancel()
            except Exception:  # noqa: BLE001 — best effort
                pass
        try:
            self._show()
        except Exception as e:  # noqa: BLE001 — never raise
            _safe_log(self._log,
                      "ready-gate: window show FAILED (%s): %r"
                      % (reason, e))
            return True
        _safe_log(self._log,
                  "ready-gate: window shown (%s)" % reason)
        return True


def register_ready_gate(window, log=None,
                        timeout=FALLBACK_SECONDS,
                        timer_factory=None):
    """Create + arm a ReadyGate for the given pywebview Window
    (created hidden=True by jarvis.py) and return it.

    The gate's show callable is window.show. Returns the armed
    gate, or None when the window has no callable show (logged;
    jarvis.py then shows the window itself so the cat is never
    left invisible). Never raises."""
    show = getattr(window, "show", None)
    if not callable(show):
        _safe_log(log, "ready-gate: registration FAILED: window "
                       "has no show()")
        return None
    gate = ReadyGate(show, log=log, timeout=timeout,
                     timer_factory=timer_factory)
    gate.arm()
    return gate
