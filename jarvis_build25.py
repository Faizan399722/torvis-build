"""BUILD 25 pure logic — DEXTOR mini mode: a floating cat + a floating
text box, no full window.

Faizan, 2026-11-30: he does not want the whole HUD window. He wants
the animated cat floating on his screen all the time, able to go
anywhere on the PC instead of standing still in one place, and a
text box always floating in the right-bottom corner.

- Run it with:  DEXTOR.exe mini
- Cat window: small, frameless, always on top, transparent. It roams:
  every ROAM_MIN..ROAM_MAX seconds it glides to a new random spot on
  the screen (never off-screen, never landing on the text box).
- Text window: small, frameless, always on top, bottom-right, with
  the text box ALWAYS visible — type, Enter/SEND, Dextor answers.
- The cat is an ORIGINAL white cat drawn in SVG/CSS in dextor-cat.html.
  It is NOT Dexter's exact mascot: no copied image, no "dex" shirt, no
  Dexter branding. Same idea (a white cat floating around), our own
  drawing. The full HUD still exists — run DEXTOR.exe with no argument
  for it, or open it from the tray in mini mode.

Stdlib only — no audio, no network in this module — unit-testable.
"""

import random

BUILD25_MARKER = ("BUILD 25 — DEXTOR MINI: FLOATING CAT ROAMS THE SCREEN, "
                  "TEXT BOX ALWAYS FLOATING BOTTOM-RIGHT, NO FULL WINDOW, "
                  "NO GROQ, NO OLLAMA, MISTRAL MAIN, GEMINI LITE FALLBACK")

MINI_ARGS = ("mini", "float", "mini-mode")

CAT_WINDOW = {"width": 180, "height": 180, "frameless": True, "on_top": True}
TEXT_WINDOW = {"width": 340, "height": 150, "frameless": True, "on_top": True}

ROAM_MIN_SECONDS = 8
ROAM_MAX_SECONDS = 15
ROAM_MARGIN = 16          # keep the cat this far inside the screen edges
ROAM_MIN_JUMP = 200       # a roam must move at least this far, or it is not a roam
TEXT_BOX_MARGIN = 16      # text window sits this far from the right/bottom edges


def is_mini_arg(argv):
    """True when the user ran the exe with mini/float (DEXTOR.exe mini)."""
    return any(str(a).strip().lower() in MINI_ARGS for a in (argv or []))


def text_window_position(screen_w, screen_h):
    """Bottom-right corner, inside the screen, with a small margin."""
    x = max(0, screen_w - TEXT_WINDOW["width"] - TEXT_BOX_MARGIN)
    y = max(0, screen_h - TEXT_WINDOW["height"] - TEXT_BOX_MARGIN)
    return (x, y)


def next_roam_position(screen_w, screen_h, current, rng=None):
    """A new random spot for the cat: inside the screen, at least
    ROAM_MIN_JUMP away from where it is now, and never on top of the
    bottom-right text box. Pure — pass a seeded random for tests."""
    rng = rng or random
    cat_w, cat_h = CAT_WINDOW["width"], CAT_WINDOW["height"]
    max_x = max(0, screen_w - cat_w - ROAM_MARGIN)
    max_y = max(0, screen_h - cat_h - ROAM_MARGIN)
    text_x, text_y = text_window_position(screen_w, screen_h)
    for _ in range(50):
        x = rng.randint(ROAM_MARGIN, max(ROAM_MARGIN, max_x))
        y = rng.randint(ROAM_MARGIN, max(ROAM_MARGIN, max_y))
        dx, dy = x - current[0], y - current[1]
        if dx * dx + dy * dy < ROAM_MIN_JUMP * ROAM_MIN_JUMP:
            continue
        # Never land on the text box.
        if (x < text_x + TEXT_WINDOW["width"] and x + cat_w > text_x
                and y < text_y + TEXT_WINDOW["height"] and y + cat_h > text_y):
            continue
        return (x, y)
    return (ROAM_MARGIN, ROAM_MARGIN)


def roam_interval_seconds(rng=None):
    """How long the cat rests in one spot before roaming again."""
    rng = rng or random
    return rng.randint(ROAM_MIN_SECONDS, ROAM_MAX_SECONDS)


def glide_steps(start, end, step_px=12):
    """Straight-line steps from start to end, ~step_px apart, for a
    smooth glide instead of a teleport. Includes the end point."""
    sx, sy = start
    ex, ey = end
    dist = max(abs(ex - sx), abs(ey - sy))
    n = max(1, int(dist / step_px))
    return [(round(sx + (ex - sx) * i / n), round(sy + (ey - sy) * i / n))
            for i in range(1, n + 1)]
