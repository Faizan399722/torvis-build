"""BUILD 37 — ARRIVAL ANIMATIONS: SUPERMAN LANDING / RONALDO SUIII.

Faizan (2026-12-04) asked what happens when Dextor arrives at a
new spot while teleporting. BUILD 36 had removed the pop() arrival
(he did not want the portal above his head with both arms raised),
so he just appeared standing normally. Faizan then asked for an
arrival animation instead — "superman ki tarah landing" AND the
"suiii wala animation jaise Ronaldo krta tha" — and picked BOTH:
"Dono — kabhi Superman, kabhi Suiii".

So on every teleport arrival, one of the two is picked at random
(50/50) and played in the cat page:

* "supermanLand" — he comes DOWN from above fast and lands like a
  superhero: crouched low, one knee bent, one fist (right hand)
  touching the ground, then he rises to normal standing. ~1.1s.
  No glow, no beam, no ground shake, no dust — just the landing
  pose and the rise.
* "suiii" — Ronaldo's celebration: he JUMPS up high, spins 180
  degrees in the air, LANDS with legs apart and BOTH ARMS SPREAD
  WIDE, holds that pose briefly (~0.5s), then turns back to face
  forward and settles to normal standing. ~1.6s. No shouting
  audio, no text — just the jump, spin and wide-arm landing pose.

The actual animation poses live in dextor-cat.src.html
(applyAnim "superman-land" / "suiii", exposed as window
supermanLand / window.suiii). This module only holds the pick:
which of the two plays on a given arrival. The pick takes an
explicit rng so tests can force each choice (pass a fake rng
whose choice() returns what you want, or a random.Random with a
fixed seed). The _teleport loop in jarvis.py calls this after
cat.move(); if the JS call fails for any reason he just stands
normally at the new spot — never a crash, never a vanish.
"""

BUILD37_MARKER = "BUILD 37 — ARRIVAL ANIMATIONS: SUPERMAN LANDING / RONALDO SUIII"

# The two arrival animations, in the order they are offered.
# The JS function names are the window.* names in dextor-cat.src.html.
ARRIVAL_ANIMATIONS = ("supermanLand", "suiii")

# Durations in milliseconds, matching the _runAnim calls in the cat page.
SUPERMAN_LAND_MS = 1100
SUIII_MS = 1600


def pick_arrival_animation(rng=None):
    """Pick one arrival animation at random (50/50).

    rng is any object with a .choice(seq) method — the random
    module by default, a random.Random or a fake in tests.
    Returns "supermanLand" or "suiii".
    """
    import random as _random
    if rng is None:
        rng = _random
    return rng.choice(ARRIVAL_ANIMATIONS)
