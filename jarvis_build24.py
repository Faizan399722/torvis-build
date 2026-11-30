"""BUILD 24 pure logic — DEXTOR, renamed from TORVIS.

Faizan asked 2026-11-30: rename the assistant to Dextor (spelled with
an 'o', as he wrote it) and build the exe. This module is the rename:
the primary name, wordmark, wake words and legacy aliases, nothing else.
All BUILD 23 streamer-copilot features, all BUILD 21/22 fixes, the
gold + cyan HUD, and the two-step confirm gates are unchanged.

- Primary name: Dextor. Wordmark: D.E.X.T.O.R.
- Wake words: "dextor" / "hey dextor" first. "Torvis" and "Jarvis"
  still work as legacy aliases, so nothing the user already learned
  suddenly stops being heard.
- Config folder stays %APPDATA%\\NovaAgent\\config.json — renaming the
  assistant does not move or lose the saved API keys.
- Exe name is DEXTOR.exe (appveyor.yml, build.bat, GitHub workflow).

This is NOT Dexter (@dexter.copilot): no Dexter code, branding, white
cat mascot, or voice clone is copied. Dextor is Faizan's own name for
his own assistant, spelled differently, with TORVIS's own gold + cyan
HUD. The look and voice are therefore NOT exactly Dexter's in the
videos — see the README BUILD 24 section for the honest difference.

Stdlib only — no audio, no network in this module — unit-testable.
"""

BUILD24_MARKER = ("BUILD 24 — DEXTOR: RENAMED FROM TORVIS, WAKE WORD "
                  "DEXTOR, TORVIS + JARVIS AS LEGACY ALIASES, BUILD 23 "
                  "STREAMER COPILOT KEPT, NO GROQ, NO OLLAMA, MISTRAL "
                  "MAIN, GEMINI LITE FALLBACK")

PRIMARY_NAME = "Dextor"
WORDMARK = "D.E.X.T.O.R."
PREVIOUS_NAME = "Torvis"
LEGACY_ALIASES = ("Torvis", "Jarvis")

WAKE_WORDS = ("hey dextor", "dextor", "hey torvis", "torvis",
              "hey jarvis", "jarvis", "hey nova", "nova")


def is_dextor_wake(text):
    """True when the phrase starts with the Dextor wake word."""
    t = (text or "").strip().lower()
    return t.startswith("hey dextor") or t.startswith("dextor")


def is_legacy_wake(text):
    """True when the phrase uses a legacy alias (Torvis / Jarvis / Nova)."""
    t = (text or "").strip().lower()
    return (t.startswith("hey torvis") or t.startswith("torvis")
            or t.startswith("hey jarvis") or t.startswith("jarvis")
            or t.startswith("hey nova") or t.startswith("nova"))


def strip_wake(text):
    """Remove a Dextor or legacy wake word from the front of a phrase."""
    t = (text or "").strip()
    low = t.lower()
    for w in ("hey dextor", "dextor", "hey torvis", "torvis",
              "hey jarvis", "jarvis", "hey nova", "nova"):
        if low.startswith(w):
            return t[len(w):].strip(" ,")
    return t


def identity_answer():
    """Plain answer when asked who it is — never claims to be human."""
    return "No, Sir — I'm Dextor, your AI assistant on your own PC."
