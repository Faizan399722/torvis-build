"""BUILD 27 pure logic — the cat, fixed the way Faizan asked.

Faizan, 2026-11-30, in his own words:
- The drawn SVG cat was ugly — replaced with a proper white-cat
  picture (dextor-cat.png: white cat, gold collar, cyan/gold glow).
- The cat moved every 8-15 seconds and glided smoothly — wrong.
  It must move at RANDOM times: sometimes after a few seconds,
  sometimes after 2 minutes, sometimes after 3 minutes — and it
  must TELEPORT to the new spot, never glide/slide across.
- The voice was bad — the mini text box spoke with whatever voice
  the browser picked by default. Now it picks a calm male natural
  voice (Guy / Christopher / Ryan Online first), slower and lower,
  the closest match to the calm voice in the videos. An exact copy
  of that voice is not possible — no voice clone — this is the
  closest matching voice, slowed and lowered to sound like it.

Positions reuse jarvis_build25 (never on the text box, always
inside the screen). Only the TIMING and the MOVEMENT changed:
random 5-180 seconds, instant teleport.
"""

import random

BUILD27_MARKER = ("BUILD 27 — CAT FIXED: PROPER WHITE-CAT PICTURE, MOVES "
                  "AT RANDOM TIMES (SECONDS TO 3 MINUTES) AND TELEPORTS, "
                  "NEVER GLIDES, VOICE IS A CALM MALE NATURAL VOICE, "
                  "SLOWER AND LOWER, NO GROQ, NO OLLAMA, MISTRAL MAIN, "
                  "GEMINI LITE FALLBACK")

CAT_IMAGE = "dextor-cat.png"
CAT_TELEPORTS = True
CAT_GLIDES = False

# Random wait before the next move: sometimes a few seconds,
# sometimes 2 minutes, sometimes 3 minutes. Never a fixed beat.
ROAM_MIN_SECONDS = 5
ROAM_MAX_SECONDS = 180

# Voice: calm male natural voice, slower + lower than normal,
# the closest match to the voice in the videos.
VOICE_PREFS = ("Microsoft Guy Online (Natural)",
               "Microsoft Christopher Online (Natural)",
               "Microsoft Ryan Online (Natural)",
               "Microsoft Guy Online",
               "Microsoft Christopher Online",
               "Microsoft Ryan Online",
               "Google UK English Male",
               "Microsoft David")
SPEECH_RATE = 0.9
SPEECH_PITCH = 0.9


def roam_interval_seconds(rng=None):
    """Random time until the cat's next teleport: 5s to 3 minutes."""
    rng = rng or random
    return rng.randint(ROAM_MIN_SECONDS, ROAM_MAX_SECONDS)
