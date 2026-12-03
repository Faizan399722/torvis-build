"""BUILD 32 pure logic — Settings in its own window, opened on startup.

Faizan, 2026-12-02: "jab bhi dextor ko open kru to woh sath hi
settings ki window ko open kre or settings back krne pr bnd ho jae
or jab bhi mai dextor se settings open kro apni to woh apni sattings
wali window ko open kr de" — whenever he opens Dextor, the Settings
window should open alongside it; going back from Settings should
close it; and opening Settings from Dextor should open that same
Settings window.

Why a new window at all: Settings today is only a panel
(#settingsPanel) inside the full HUD (jarvis-hud.html, gear button).
Mini mode — the default since BUILD 26, a plain double-click opens
only the floating cat + text box, never the full HUD — has no
Settings button at all, and typing "settings" in the mini text box
opens Windows Settings, not Dextor's. So there was no way for the
default Dextor to show its own Settings. BUILD 32 gives Settings
its own pywebview window that reuses the exact same panel, fields
and save path — nothing is duplicated, no field is re-implemented.

How it works:
- The Settings window loads jarvis-hud.html with "#settings=1".
  The page auto-opens the Settings panel on load in that mode, and
  Back / Cancel / Escape / clicking the backdrop / Save / the window
  X all close just the Settings window — Dextor keeps running (the
  cat + text box stay, the tray icon stays). Closing Settings never
  quits Dextor and never closes the cat or text windows.
- On startup (mini AND full), the Settings window is created hidden
  alongside the other windows, then shown if the config flag
  settings_auto_open is on. New installs get it ON, because that is
  what Faizan asked for; the Settings panel itself has a checkbox
  ("Open Settings window when Dextor starts") to turn it off, and
  the flag is saved like any other setting.
- There is only ever ONE Settings window: opening Settings again
  while it is already open just brings the same window forward.
- The full HUD gear button opens the same separate window instead
  of the in-HUD panel; if the separate window cannot be made (for
  example the browser demo, where there is no native window at
  all), the gear falls back to the in-HUD panel as before.

What BUILD 32 does NOT do:
- It does NOT open the full HUD on startup. Mini stays the default:
  a plain double-click still opens only the cat + text box, plus
  the Settings window. The full HUD only appears with
  DEXTOR.exe full, as before.
- It does NOT change what typing "settings" does in the mini text
  box (that still opens Windows Settings through the backend's
  open_app allow-list). Whether that word should open Dextor's own
  Settings instead is a separate question for Faizan.
- It does NOT change any setting's meaning or default, and it does
  NOT touch the arm re-cut or the BUILD 31 rotation brains.

Stdlib only — no audio, no network — unit-testable.
"""

BUILD32_MARKER = ("BUILD 32 — SETTINGS IN ITS OWN WINDOW: OPENS WITH "
                  "DEXTOR ON STARTUP, BACK CLOSES ONLY THE SETTINGS "
                  "WINDOW, DEXTOR KEEPS RUNNING, ONE SETTINGS WINDOW "
                  "ONLY, MINI STAYS THE DEFAULT, NO FULL HUD ON STARTUP")

# The flag the Settings window's page URL carries, so the page
# knows to auto-open the panel and to close the window on Back.
# It rides as a HASH fragment ("#settings=1"), NOT a query
# ("?settings=1"): a file:// URL with a query fails to load on
# Faizan's PC (WebView2 shows ERR_FILE_NOT_FOUND for
# jarvis-hud.html?settings=1, 2026-12-03), while the same file
# without a query loads fine. A fragment is never part of the file
# lookup, so the page always loads, and JS reads location.hash.
SETTINGS_URL_FLAG = "settings=1"

# Settings window size: the panel is min(520px, 92vw) wide, so the
# window is a little wider/taller than the panel, centred by pywebview.
SETTINGS_WINDOW_WIDTH = 620
SETTINGS_WINDOW_HEIGHT = 840


def settings_window_url(base_uri):
    """Append the settings flag to a jarvis-hud.html file URI.

    "jarvis-hud.html" -> "jarvis-hud.html#settings=1". A base URI
    that already carries the flag is returned unchanged. The flag
    is a hash fragment, not a query — see SETTINGS_URL_FLAG.
    """
    base = str(base_uri or "")
    if not base:
        return ""
    if "settings=1" in base:
        return base
    return base + "#" + SETTINGS_URL_FLAG


def is_settings_window_url(url):
    """True when a page URL is the Settings window's URL."""
    text = str(url or "")
    if not text:
        return False
    # Hash fragment first (the current form), then the old query
    # form for backward compatibility — a "settings=1" inside a
    # file path is not a flag either way.
    frag = text.split("#", 1)[1] if "#" in text else ""
    if any(part.strip() == SETTINGS_URL_FLAG
           for part in frag.split("&")):
        return True
    query = text.split("?", 1)[1] if "?" in text else ""
    query = query.split("#", 1)[0]
    return any(part.strip() == SETTINGS_URL_FLAG
               for part in query.split("&"))


def coerce_settings_auto_open(value, default=True):
    """The settings_auto_open flag as a bool.

    Missing / None -> the default (True: Faizan asked for the window
    on startup). Strings "true"/"false"/"1"/"0" are honoured so a
    hand-edited config.json cannot wedge the flag.
    """
    if value is None:
        return bool(default)
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in ("true", "1", "yes", "on"):
            return True
        if lowered in ("false", "0", "no", "off"):
            return False
        return bool(default)
    return bool(value)


def should_auto_open_settings(config, default=True):
    """True when Dextor should show the Settings window on startup.

    Reads settings_auto_open from a config dict; a missing key means
    the default. Any non-dict config means the default too.
    """
    if not isinstance(config, dict):
        return bool(default)
    return coerce_settings_auto_open(
        config.get("settings_auto_open", default), default=default)


def open_settings_decision(settings_window_open):
    """What opening Settings should do: "focus" the one window that
    already exists, or "create" it when there is none. Never "quit",
    never a second window."""
    return "focus" if settings_window_open else "create"


def settings_close_action(in_settings_window):
    """What Back / Cancel / Escape / Save does in the Settings UI.

    In the Settings window it closes just that window
    ("close_window"); in the full HUD panel it only closes the panel
    ("close_panel"). Either way Dextor itself keeps running — the
    close never quits the app and never closes the cat/text windows.
    """
    return "close_window" if in_settings_window else "close_panel"


def settings_window_size():
    """(width, height) of the standalone Settings window."""
    return (SETTINGS_WINDOW_WIDTH, SETTINGS_WINDOW_HEIGHT)
