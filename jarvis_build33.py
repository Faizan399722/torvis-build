"""BUILD 33 — DEXTOR: three startup/run fixes Faizan reported 2026-12-03.

1. Settings window loads again. The standalone Settings window
   opened on a "File not found" page (ERR_FILE_NOT_FOUND): its URL
   was jarvis-hud.html?settings=1, and a file:// URL with a query
   fails to load on Faizan's PC. The flag now rides as a hash
   fragment ("#settings=1") — see jarvis_build32.settings_window_url
   and the IS_SETTINGS_WINDOW check in jarvis-hud.html, which reads
   location.hash (the old query form is still accepted).
2. Tray Quit works in mini mode. _run_mini never set app._on_quit,
   so tray "Quit DEXTOR" only set the stop event and nothing
   destroyed the windows — webview.start() never returned and the
   process stayed alive, so old Dextor copies kept running (and
   their white-box cat stayed on screen). _run_mini now sets
   app._on_quit to _quit_mini: shutdown() first (sets _really_quit
   so the Settings window's close veto lets the destroy through),
   then destroy the cat, text and Settings windows.
3. No connection-status announcements at startup. The startup
   briefing no longer says "Gmail not connected yet", "connected",
   "Calendar not connected yet" or anything like them — when Gmail
   or the calendar is not connected, that section is simply silent.
   Only real tasks, reminders, meetings and emails are spoken
   (jarvis_build21.gmail_briefing_line returns "" unless there is
   actual mail; startup_briefing only mentions meetings when the
   calendar fetch succeeded). An explicit status check still
   reports connection state plainly.

Pure-logic module: no imports, no side effects on import.
"""

BUILD33_MARKER = ("BUILD 33 — SETTINGS WINDOW LOADS (hash flag, no "
                  "file:// query), TRAY QUIT WORKS IN MINI MODE, "
                  "NO CONNECTION-STATUS ANNOUNCEMENTS AT STARTUP")

# Windows _quit_mini destroys, in order. Documents the contract
# the mini-mode quit path in jarvis.py implements; the test pins
# the same order against the source.
MINI_QUIT_WINDOWS = ("cat", "text", "settings")
