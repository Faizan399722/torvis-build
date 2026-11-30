"""BUILD 26 pure logic — DEXTOR opens in mini mode by default.

Faizan, 2026-11-30: he ran DEXTOR.exe (plain double-click) and got
the full HUD window. He does NOT want that interface any more — he
wants only the animated cat + the text box floating on his PC.

So from BUILD 26 the DEFAULT is mini:
- DEXTOR.exe            -> floating cat + text box, no full window
- DEXTOR.exe mini       -> same (explicit)
- DEXTOR.exe full       -> the full HUD window, only if he asks for it

Stdlib only — no audio, no network — unit-testable.
"""

BUILD26_MARKER = ("BUILD 26 — DEXTOR OPENS IN MINI BY DEFAULT: DOUBLE-CLICK "
                  "GIVES THE FLOATING CAT + TEXT BOX ONLY, FULL HUD ONLY "
                  "WITH 'full', NO GROQ, NO OLLAMA, MISTRAL MAIN, "
                  "GEMINI LITE FALLBACK")

FULL_ARGS = ("full", "hud", "window")
MINI_ARGS = ("mini", "float", "mini-mode")


def is_full_arg(argv):
    """True when the user explicitly asked for the full HUD window."""
    return any(str(a).strip().lower() in FULL_ARGS for a in (argv or []))


def is_mini_arg(argv):
    """True when the user explicitly asked for mini mode."""
    return any(str(a).strip().lower() in MINI_ARGS for a in (argv or []))


def launch_mode(argv):
    """'mini' unless the user asked for the full window. No argument
    at all means mini — a plain double-click must never open the
    full HUD any more."""
    return "full" if is_full_arg(argv) else "mini"
