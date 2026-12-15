"""BUILD 49 — Dextor does what Faizan tells him + hands blend +
tail border trail root-cause fix + black silhouette outline.

Faizan tested BUILD 48 on his PC (2026-12-15) and reported:
1. Told to open his own settings page, or to go to the top
   right corner, Dextor said "I can't, I am stuck in this chat
   box". Root cause: native_chat had NO deterministic handler
   for either command and no tool exists for them, so the free
   model improvised a refusal. BUILD 49 parses both commands
   in Python BEFORE the LLM (this module) and actually does
   them (native_open_settings / cat window move), and the
   brain prompts now state plainly that Dextor has a body on
   the desktop and can do these things — never "stuck".
2. Hands looked broken/detached: the BUILD 42 WHITE shoulder
   cap disc sits on the black shirt as a white ball, separate
   from the sleeve. BUILD 49 re-cuts the arms with a BLACK
   sleeve disc centred on the shoulder pivot (rotation-
   invariant, merges into the black shirt exactly like the
   sleeve in Faizan's drawing); the white forearm/hand below
   it is unchanged and swings out of the sleeve as one limb.
3. "The tail border line stays behind when the tail is in
   motion" — root cause found in the part PNGs: dextor-part-
   body.png contained stray disconnected border-line pixels
   belonging to the TAIL (a tail-outline loop at x>463), both
   ARMS (outline loops at the sides) and the head/cheeks.
   Those pixels are in the BODY part, so when the tail/arm
   moves, its border copy in the body stays behind — exactly
   what Faizan saw. BUILD 49 cleans the body part to its one
   main shirt component (strays removed; the new black
   outline replaces the lost border). Secondary hardening
   tried: opaque exact-magenta clear in the exe — it caused
   a solid magenta box on Faizan's PC (canvas pixels are not
   TransparencyKey-keyed) and was REVERTED in BUILD 50.
   Trail elimination on his PC is NOT claimed until his
   video proves it.
4. Black outline around the character hugging the silhouette
   (explicitly NOT a box): a per-part outline shader in the
   cat page dilates each part's alpha and paints hard-edged
   black just outside it, behind all parts so internal seams
   never show. Character size/proportions/camera unchanged;
   the outline grows outward only.
5. Size unchanged: CHAR_H/CHAR_W/camera/pivots untouched.

Pure-logic module: command parsing + screen positions +
prompt text + marker. No windows, no I/O, never raises on
odd input (returns None).
"""

import re

BUILD49_MARKER = ("BUILD 49 — DEXTOR DOES IT (settings kholo / "
                  "open settings opens his own Settings window; "
                  "top right corner / upar right mein jao moves "
                  "him there — parsed in Python before the brain, "
                  "never 'stuck in this chat box') + HANDS BLEND "
                  "(black sleeve disc on the shoulder pivot, "
                  "white forearm unchanged, one limb) + TAIL "
                  "BORDER TRAIL ROOT CAUSE (stray tail/arm border "
                  "pixels removed from the body part — they stayed "
                  "behind when the tail moved) + opaque magenta "
                  "key-colour clear in the exe (caused the "
                  "magenta box, reverted in BUILD 50) + BLACK "
                  "OUTLINE "
                  "hugging the silhouette (not a box), size "
                  "unchanged — trail elimination NOT claimed, "
                  "only Faizan's video proves it")

MINI_TITLE_BUILD_TAG = "BUILD 49"
SETTINGS_BUILD49_LINE = "BUILD 49"
SETTINGS_BUILD48_LINE = "BUILD 48"

# What the brain must know about its own body. Appended to the
# full system prompt AND the fast-chat prompt (backend.py), so
# even a free model that never sees a tool list cannot claim
# it is stuck in a chat box.
BODY_PROMPT = (
    "BUILD 49: you have a BODY — you are the cat character "
    "floating on Faizan's desktop, next to the text box, not "
    "a voice trapped inside it. You CAN open your own Settings "
    "window when he says 'settings kholo' / 'open settings', "
    "and you CAN move yourself around the screen when he says "
    "e.g. 'top right corner mein jao' / 'go to the bottom left' "
    "/ 'center mein ao' — Dextor's own code does these the "
    "moment he asks. NEVER say you are stuck in a chat box, "
    "never say you cannot move or cannot open your settings. "
    "If he asks where you can go, name the corners/centre "
    "proudly, like a best friend showing off his spot."
)
FAST_BODY_PROMPT = (
    " You are the cat on his desktop: you can open your "
    "Settings and move to any corner/centre — never say you "
    "are stuck in a chat box."
)

_TARGETS = ("top_left", "top_center", "top_right",
            "center_left", "center", "center_right",
            "bottom_left", "bottom_center", "bottom_right")

_TARGET_LABEL_EN = {
    "top_left": "top left corner", "top_center": "top centre",
    "top_right": "top right corner",
    "center_left": "left side, middle height",
    "center": "centre of the screen",
    "center_right": "right side, middle height",
    "bottom_left": "bottom left corner",
    "bottom_center": "bottom centre",
    "bottom_right": "bottom right corner",
}
_TARGET_LABEL_UR = {
    "top_left": "upar left corner", "top_center": "upar beech",
    "top_right": "upar right corner",
    "center_left": "left side beech mein",
    "center": "screen ke beech mein",
    "center_right": "right side beech mein",
    "bottom_left": "neeche left corner",
    "bottom_center": "neeche beech",
    "bottom_right": "neeche right corner",
}

_URDU_MARKERS = {
    "kholo", "khol", "jao", "ao", "aao", "chalo", "mein",
    "upar", "neeche", "nichay", "beech", "apni", "apna", "karo",
    "betho", "baitho", "dikhao", "wali", "wala", "taraf",
    "yaar", "idhar", "udhar", "yahan", "wahan",
}

_OPEN_WORDS = {"open", "kholo", "khol", "show", "dikhao", "launch",
               "start", "bring", "lao", "karo"}
_MOVE_WORDS = {"go", "move", "jao", "ja", "ao", "aao", "chalo",
               "betho", "baitho", "sit", "stand", "place", "put",
               "shift", "come", "idhar", "udhar", "wahan", "yahan"}
_QUESTION_WORDS = {"what", "why", "how", "when", "where", "which",
                   "kya", "kyun", "kyu", "kaise", "kahan", "kab",
                   "konsa", "konsi"}


def _norm(text):
    t = str(text or "").lower()
    t = t.replace("centre", "center")
    t = re.sub(r"[^a-z0-9 ]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def _words(text):
    return _norm(text).split()


def is_roman_urdu(text):
    """True when the message carries Roman Urdu markers, so the
    reply can match Faizan's language (his standing rule)."""
    return bool(set(_words(text)) & _URDU_MARKERS)


def _is_question(words):
    return bool(words and words[0] in _QUESTION_WORDS)


def parse_settings_command(text):
    """'settings kholo' / 'open your settings' / bare 'settings'
    -> True. Windows' own settings and questions ABOUT settings
    are NOT Dextor's settings command."""
    words = _words(text)
    if not words or _is_question(words):
        return False
    if "windows" in words or "microsoft" in words:
        return False
    if not ({"setting", "settings"} & set(words)):
        return False
    if len(words) <= 2:
        return True
    return bool(set(words) & _OPEN_WORDS)


def parse_move_command(text):
    """Movement to a screen spot -> target name or None.

    English + Roman Urdu: 'go to the top right corner',
    'upar right corner mein jao', 'neeche left mein betho',
    'center mein ao', 'bottom left'. A bare spot phrase counts
    ('top right corner'); a question about a spot does not."""
    words = _words(text)
    if not words or _is_question(words):
        return None
    w = set(words)
    # Vertical / horizontal axes, both languages.
    vert = None
    if w & {"top", "upar", "upper"}:
        vert = "top"
    elif w & {"bottom", "neeche", "nichay", "lower"}:
        vert = "bottom"
    horiz = None
    if w & {"left", "bayein", "baayein"}:
        horiz = "left"
    elif w & {"right", "dayein", "daayein"}:
        horiz = "right"
    center = bool(w & {"center", "beech", "middle", "darmiyan"})
    if vert and horiz:
        target = "%s_%s" % (vert, horiz)
    elif vert and center:
        target = "%s_center" % vert
    elif vert:
        target = "%s_center" % vert
    elif horiz and center:
        target = "center_%s" % horiz
    elif horiz:
        target = "center_%s" % horiz
    elif center:
        target = "center"
    else:
        return None
    # Require a move verb, a corner/spot word, or a short bare
    # phrase — so ordinary chat mentioning e.g. "right" or
    # "center" in passing never teleports him.
    spot = bool(w & {"corner", "kona", "side", "taraf", "screen",
                     "window", "desktop"})
    bare = (vert and horiz) or center or spot
    if set(words) & _MOVE_WORDS or bare:
        return target
    return None


def parse_command(text):
    """One entry point for native_chat. Returns
    {"action": "open_settings"} / {"action": "move",
    "target": ...} or None (ordinary chat -> the brain)."""
    try:
        if parse_settings_command(text):
            return {"action": "open_settings"}
        target = parse_move_command(text)
        if target:
            return {"action": "move", "target": target}
    except Exception:  # noqa: BLE001 — parsing never breaks chat
        return None
    return None


def position_for(target, screen_w, screen_h, win_w=180, win_h=180,
                 margin=16):
    """Top-left (x, y) for the cat window at `target`, clamped
    fully on screen. Pure arithmetic; odd sizes clamp to 0."""
    try:
        sw, sh = int(screen_w), int(screen_h)
        ww, wh = int(win_w), int(win_h)
        m = max(0, int(margin))
    except Exception:  # noqa: BLE001
        sw, sh, ww, wh, m = 1920, 1080, 180, 180, 16
    xs = {"left": m, "center": (sw - ww) // 2,
          "right": sw - ww - m}
    ys = {"top": m, "center": (sh - wh) // 2,
          "bottom": sh - wh - m}
    if target == "center":
        vx = vy = "center"
    else:
        parts = str(target or "").split("_")
        vy = parts[0] if parts and parts[0] in ys else "center"
        vx = parts[1] if len(parts) > 1 and parts[1] in xs else "center"
    x = min(max(0, xs[vx]), max(0, sw - ww))
    y = min(max(0, ys[vy]), max(0, sh - wh))
    return (int(x), int(y))


def settings_reply(text, ok=True):
    if not ok:
        return ("Sir, Settings window nahi khul saki — jarvis.log "
                "mein likh diya hai, ek dafa phir bolo to try "
                "karta hoon." if is_roman_urdu(text) else
                "Sir, the Settings window would not open — it is "
                "in jarvis.log, ask me once more and I will retry.")
    if is_roman_urdu(text):
        return "Ho gaya Sir, apni Settings khol di hain — jo change karna hai kar lo, main yahin hoon."
    return "Done, Sir — your Settings window is open. Change whatever you like, I am right here."


def move_reply(text, target):
    if is_roman_urdu(text):
        return ("Aa gaya Sir, %s — yahan se sab nazar aata hai."
                % _TARGET_LABEL_UR.get(target, "wahan"))
    return ("Here I am, Sir — %s. Best seat in the house."
            % _TARGET_LABEL_EN.get(target, "there"))
