"""BUILD 30 pure logic — Dextor sleeps, wakes up, and does things
while he waits, like a human.

Faizan, 2026-11-30, after watching more of the Dexter TikTok account
(@dexter.copilot). He asked for more animations in the next build,
then refined the spec in a voice call, and said Muse should pick
the best animation set by its own judgment:

1. Sleeping on open: when Dextor opens, he is ASLEEP on a small
   bed with a blanket over him (eyes closed, "Zzz"). He stays
   asleep until Faizan tells him to wake up — "wake up" or "utho".
2. Wake-up animation: on the wake command he THROWS the blanket
   off, gets out of bed, stretches, opens his eyes — and only then
   starts working.
3. Idle coffee: when he has been standing still in one place for a
   while, he drinks coffee — holds a small coffee cup, sips, puts
   it down.
4. More idle animations in the same style: looking around, yawning,
   stretching, sitting down, cleaning his paw, blinking while idle
   — plus the always-on life: breathing, head bob. (NO TAIL:
   Faizan, 2026-12-01 — Dexter's character has no tail, so Dextor
   has none either; the tail wag is gone from the model, the idle
   pool and the always-on life.)
5. Lip-sync: his mouth opens and closes in sync with the voice
   while he speaks (the text window tells the cat window when
   speech starts and stops).
6. NEVER overlapping: one animation must fully finish before the
   next one starts. The cat page queues them; Python also waits
   WAKE_SETTLE_SECONDS after waking before any idle animation.
   Example: while he is still stretching up from sleep, a coffee
   cup must NOT appear in his hand — coffee comes only after the
   wake-up animation is completely done, as its own separate step.
7. The cat stays SMALL on screen (about a quarter of screen
   height). He is now a real 3D character built live with Three.js
   (the 2D SVG version is superseded) — same identity (white cat,
   round black sunglasses, black shirt saying "dox", pink inner
   ears), no pictures, no background.
8. Friendly speaking: the brain talks like a FRIEND, not just a
   formal assistant — warm, casual, encouraging, a bit playful,
   jokes lightly when it fits, celebrates his wins, comforts when
   something fails. Still "Sir", still 1–3 short sentences, still
   the same language he used (English / Roman Urdu / Urdu).
9. Best friend (refined, voice call 2026-11-30): he does NOT want
   polite AI words — he wants Dextor to ACT like a real best
   friend. Casual, warm, jokes, light playful teasing / leg-pulling
   like friends roast each other a little, celebrates his wins,
   cheers him up when he is down, nags him fondly about pending
   tasks ("yaar, woh kaam abhi tak nahi kiya?"), remembers his
   likes/dislikes and brings them up naturally, asks how his day
   was, greets him when he opens Dextor. And friendly things on
   his own: a small encouragement when he finishes a task, a funny
   one-liner when he is idle, a "missed you" line if he was away
   long, playful mood reactions. HARD LIMITS: teasing stays light
   and playful only — never mean, never insulting, never about
   anything sensitive, never actually sends anything to anyone,
   never harmful or embarrassing. The moment he says stop, sounds
   upset, or says sorry, Dextor stops the joke at once and
   apologises sincerely. "Serious mode" switches to plain
   professional replies until he says "friendly mode" again.
10. Window buttons (voice call 2026-11-30): when Faizan clicks a
    real window's buttons — minimize, maximize, close, or the
    taskbar — Dextor JUMPS onto that button and reacts on top of
    it (wave goodbye for minimize, a happy stretch for maximize,
    sad for close, a pop for the taskbar), with a short line. When
    nothing is clicked he stays in one place doing idle animations.
    If he was asleep, the click wakes him first — the wake-up
    animation still finishes before the reaction, one at a time.

Everything is built live as a 3D character with Three.js
(Faizan's own character — white cat, black sunglasses, black
shirt saying "dox", no background). No picture files anywhere;
the animations are per-part moves on that one 3D model, and this
module only decides WHEN each one plays.

Rules:
- Dextor opens ASLEEP. While asleep he does not teleport, does not
  do idle animations, and does not answer the brain — he only
  answers "Zzz... say 'wake up', Sir" until the wake command comes.
- The wake command ("wake up", "utho", "uth jao", "jaag jao",
  "good morning"...) wakes him: he drops down from the sky,
  back-to-camera, lands, turns to face forward, then he works.
- "Go to sleep" / "so jao" / "good night" puts him back to sleep:
  he sinks straight down, head upright, until only his head shows
  above the bottom edge of the window (exactly as much as in the
  video), lavender "Zzz" upper-right.
- Idle animations only play while AWAKE, after he has stood still
  in one spot for a while (no user message AND no teleport for at
  least IDLE_COOLDOWN_SECONDS). Coffee needs longer stillness
  (COFFEE_AFTER_SECONDS) — it is the special one. The random pool
  is only the things the video cat actually does: coffee, sit,
  clean-paw, work, wave (look/yawn/stretch/blink appear in no
  video frame, so they are not in the pool).

Stdlib only — no audio, no network — unit-testable.
"""

import random
import re

BUILD30_MARKER = ("BUILD 30 — DEXTOR SLEEPS, WAKES AND WAITS LIKE A "
                  "HUMAN: ASLEEP ON OPEN, SUNK DOWN WITH ONLY HIS HEAD "
                  "SHOWING (LAVENDER ZZZ UPPER-RIGHT) UNTIL 'WAKE UP' / "
                  "'UTHO', WAKE-UP DROPS HIM FROM THE SKY BACK-TO-CAMERA "
                  "THEN TURNS TO FACE FORWARD, IDLE COFFEE AFTER "
                  "STANDING STILL, PLUS SIT / CLEAN PAW / WORK / WAVE, "
                  "LIP-SYNC MOUTH WHILE SPEAKING, BEST FRIEND "
                  "(WARM, CASUAL, PLAYFUL TEASING, CELEBRATES WINS, "
                  "COMFORTS FAILURES, NAGS FONDLY, GREETS + MISSED-YOU, "
                  "SERIOUS MODE, STILL 'SIR', STILL SHORT), WINDOW "
                  "BUTTONS (JUMPS ONTO MINIMIZE / MAXIMIZE / CLOSE / "
                  "TASKBAR AND REACTS ON TOP OF IT), ONE ANIMATION "
                  "AT A TIME NEVER OVERLAPPING, CAT STAYS SMALL, ALL "
                  "BUILT LIVE IN 3D WITH THREE.JS, NO PICTURES, "
                  "NO GROQ, NO OLLAMA, MISTRAL MAIN, GEMINI LITE FALLBACK")

# --- wake / sleep phrases -------------------------------------------
# Faizan mixes English and Roman Urdu, so both are here. Matching is
# word-boundary based so "wake up the stream" still wakes him (he
# said "wake up", that is the command) while "awake" inside another
# word does not.
_WAKE_PHRASES = (
    "wake up", "wake", "utho", "uth jao", "uth ja", "jaag jao",
    "jaag", "good morning", "rise and shine", "utho dextor",
    "wake up dextor",
)
_SLEEP_PHRASES = (
    "go to sleep", "sleep", "so jao", "soja", "so jao dextor",
    "good night", "take a nap", "go sleep",
)

# What he says when woken, when put to sleep, and while asleep.
WAKE_LINES = (
    "Yawn... okay, I'm up, Sir. Stretching... what do you need?",
    "I'm awake, Sir! Eyes open — what's first?",
)
SLEEP_LINES = (
    "Good night, Sir... Zzz...",
    "Okay, Sir — sleeping now. Wake me up when you need me.",
)
SLEEPY_REPLIES = (
    "Zzz... say 'wake up', Sir...",
    "Zzz... I'm sleeping, Sir. Wake me up when you need me.",
    "Zzz... five more minutes, Sir... say 'wake up' when it's time.",
)

# --- idle animations --------------------------------------------------
# Names must match the playIdle(name) classes in dextor-cat.html.
# The random idle pool (Faizan, 2026-12-01 — from his videos,
# verified in 3 frames each): only the things the video cat actually
# does — coffee, sit, clean-paw, work, wave. Look/yawn/stretch/blink
# appear in NO video frame, so they are NOT in the pool.
IDLE_ANIMATIONS = ("coffee", "sit", "clean", "work", "wave")

# How long each idle animation plays, in seconds (JS removes the
# class after this long).
IDLE_DURATIONS = {
    "coffee": 2, "sit": 8, "clean": 1, "work": 8, "wave": 1.3,
}

# How long he must stand still (no message, no teleport) before an
# idle animation plays at all. Coffee is the special one: it needs
# longer stillness. Blink is the cheap one — it is in the random
# pool with the rest.
IDLE_COOLDOWN_SECONDS = 45
COFFEE_AFTER_SECONDS = 90

# Only coffee talks. The rest are silent movement, so the text box
# does not keep interrupting Faizan while he works.
IDLE_LINES = {
    "coffee": "Mmm... coffee, Sir. I needed that.",
}

# Wake-up stretch animation length, in seconds (JS timing).
WAKE_ANIMATION_SECONDS = 3

# After waking, Python waits this long before any idle animation,
# so the wake-up stretch always fully finishes first. (The cat
# page queues animations too — this is the second lock on the
# same rule: one animation at a time, never overlapping.)
WAKE_SETTLE_SECONDS = 5


def _norm(text):
    return " " + re.sub(r"[^a-z ]", " ", (text or "").lower()) + " "


def is_wake_command(text):
    """True when Faizan tells Dextor to wake up."""
    t = _norm(text)
    return any(" " + p + " " in t or t.strip() == p
               for p in _WAKE_PHRASES)


def is_sleep_command(text):
    """True when Faizan tells Dextor to go to sleep."""
    t = _norm(text)
    return any(" " + p + " " in t or t.strip() == p
               for p in _SLEEP_PHRASES)


def strip_wake_command(text):
    """Remove the wake phrase (and a bare 'dextor' name) from a
    message, returning what is left — "" when the message was only
    the wake command. So 'wake up and open the stream' wakes him
    AND leaves 'open the stream' to do right away."""
    out = text or ""
    for p in sorted(_WAKE_PHRASES, key=len, reverse=True):
        out = re.sub(r"(?i)\b" + re.escape(p) + r"\b", " ", out)
    out = re.sub(r"(?i)\bdextor\b", " ", out)
    out = re.sub(r"\s+", " ", out).strip(" ,.!?")
    # A connector left over from "wake up and do X" — drop it so the
    # task reads cleanly ("open the stream", not "and open the stream").
    out = re.sub(r"(?i)^(and|then|so|please)\s+", "", out)
    return out


def pick_idle_animation(idle_seconds, rng=None):
    """Pick the idle animation for a cat that has stood still for
    idle_seconds. Returns None when he has not waited long enough.
    Coffee only after COFFEE_AFTER_SECONDS; blink is the cheap
    fallback; the rest are picked at random. Pass a seeded
    random.Random for deterministic tests."""
    import random as _random
    rng = rng or _random
    if idle_seconds < IDLE_COOLDOWN_SECONDS:
        return None
    if idle_seconds >= COFFEE_AFTER_SECONDS and rng.random() < 0.25:
        return "coffee"
    rest = [a for a in IDLE_ANIMATIONS if a != "coffee"]
    return rng.choice(rest)


class SleepState:
    """Asleep on open, awake on the wake command, back asleep on the
    sleep command. The 'waking' stretch is a JS visual (3 seconds);
    Python only tracks asleep vs awake."""

    def __init__(self):
        self.asleep = True
        self._sleepy_replies = 0

    def is_asleep(self):
        return self.asleep

    def is_awake(self):
        return not self.asleep

    def wake(self):
        """Wake command received. Returns the wake line to say."""
        self.asleep = False
        self._sleepy_replies = 0
        return WAKE_LINES[0]

    def sleep(self):
        """Sleep command received. Returns the sleep line to say."""
        self.asleep = True
        self._sleepy_replies = 0
        return SLEEP_LINES[0]

    def sleepy_reply(self):
        """What he mumbles while asleep and Faizan types something
        that is not a wake command. Rotates through the lines."""
        line = SLEEPY_REPLIES[
            self._sleepy_replies % len(SLEEPY_REPLIES)]
        self._sleepy_replies += 1
        return line


# --- best friend ------------------------------------------------------
# BUILD 30 refined (voice call 2026-11-30): Faizan does not want
# polite AI words — he wants Dextor to ACT like a real best
# friend. These lines are the ones Python says on its own (greeting
# on open, a funny line when idle, "missed you" after a long
# absence, encouragement when he finishes something, a fond nag
# about pending tasks). The brain's everyday replies get the same
# friendliness from the system prompt — these are the proactive
# ones, said without being asked.
FRIENDLY_GREETINGS = {
    "morning": (
        "Good morning, Sir — how's your day going so far?",
        "Morning, Sir! How did you sleep — what's first today?",
    ),
    "afternoon": (
        "Good afternoon, Sir — how's your day going?",
        "Afternoon, Sir! How's the day treating you?",
    ),
    "evening": (
        "Good evening, Sir — how was your day?",
        "Evening, Sir! How did your day go?",
    ),
    "night": (
        "Up late, Sir? How was your day?",
        "Burning the midnight oil, Sir — how was your day?",
    ),
}

FRIENDLY_IDLE_LINES = (
    "Psst, Sir — I'm still here. Just saying.",
    "It's very quiet, Sir. Shall I do a little dance? No — I'll just wait here.",
    "Sir, I've been standing here so long my paws fell asleep. Kidding — I'm a cat, I don't mind.",
    "It's so quiet, Sir — say something, I'm getting bored here.",
)

FRIENDLY_MISSED_YOU_LINES = (
    "Missed you, Sir! It's been a while — how have you been?",
    "There you are, Sir! I was wondering when you'd be back. How was your day?",
    "Sir! You're back — I missed you. What did I miss?",
)

FRIENDLY_ENCOURAGEMENT_LINES = (
    "That's my Sir! Brilliant — you smashed it.",
    "Yes! Knew you could do it, Sir. What's next?",
    "Look at you go, Sir — proud of you, honestly.",
    "Done and dusted, Sir! You're on fire today.",
)

# Fond nagging about open tasks. {tasks} becomes "1 task" / "3 tasks".
FRIENDLY_NAG_LINES = (
    "Yaar, woh kaam abhi tak nahi kiya, Sir? {tasks} still waiting — shall we knock one out today?",
    "Sir, {tasks} are still sitting there looking at me. Shall we finish one together?",
    "Psst, Sir — {tasks} pending. No pressure... okay, a little pressure. Let's do one?",
)

# Hours away before the greeting becomes a "missed you".
MISSED_YOU_AFTER_HOURS = 8

# What he says when the mode switches, and when a joke must stop.
SERIOUS_MODE_LINES = (
    "Understood, Sir — serious mode on. Plain and professional from here, no jokes, until you say 'friendly mode'.",
)
FRIENDLY_MODE_LINES = (
    "Friendly mode back on, Sir — the fun returns. What are we doing?",
)
APOLOGY_LINES = (
    "Sorry, Sir — you're right, that joke went too far. I won't do it again.",
    "I'm sorry, Sir. I'll stop the jokes — tell me what you need.",
    "Sorry, Sir, truly. No more jokes from me — I'm here to help.",
)


def greeting_for_hour(hour, rng=None):
    """A friendly greeting for the hour of day (0-23), asking how
    his day was. Pass a seeded random.Random for deterministic
    tests."""
    import random as _random
    rng = rng or _random
    if 5 <= hour < 12:
        bucket = "morning"
    elif 12 <= hour < 17:
        bucket = "afternoon"
    elif 17 <= hour < 22:
        bucket = "evening"
    else:
        bucket = "night"
    return rng.choice(FRIENDLY_GREETINGS[bucket])


def friendly_idle_line(rng=None):
    """A funny one-liner for when he has been idle a while."""
    import random as _random
    rng = rng or _random
    return rng.choice(FRIENDLY_IDLE_LINES)


def friendly_encouragement(rng=None):
    """A small celebration for when he finishes something."""
    import random as _random
    rng = rng or _random
    return rng.choice(FRIENDLY_ENCOURAGEMENT_LINES)


def missed_you_line(rng=None):
    """A 'missed you' line for when he was away a long time."""
    import random as _random
    rng = rng or _random
    return rng.choice(FRIENDLY_MISSED_YOU_LINES)


def nag_line(task_count, rng=None):
    """A fond nag about open tasks. task_count is how many are open."""
    import random as _random
    rng = rng or _random
    n = max(1, int(task_count or 1))
    tasks = "1 task" if n == 1 else "%d tasks" % n
    return rng.choice(FRIENDLY_NAG_LINES).format(tasks=tasks)


def last_turn_gap_hours(turns, now=None):
    """Hours since the last chat turn, or None when there are no
    turns or no usable timestamp. Turns carry an ISO 'at' field."""
    from datetime import datetime as _dt
    if not turns:
        return None
    last = turns[-1] if isinstance(turns, (list, tuple)) else None
    if not last:
        return None
    try:
        when = _dt.fromisoformat(str(last.get("at") or ""))
    except ValueError:
        return None
    now = now or _dt.now()
    return max(0.0, (now - when).total_seconds() / 3600.0)


# --- friendly / serious mode ------------------------------------------
# A mode switch is a bare command ("serious mode"), not a task with
# the words inside it — so the words must be the whole message
# (after filler like "sir" / "please"), or the switch would fire
# on "be serious, open the file".
_FILLER_WORDS = ("sir", "dextor", "please", "yaar", "ok", "okay")
_SERIOUS_PHRASES = ("serious mode", "be serious", "serious ho jao")
_FRIENDLY_PHRASES = ("friendly mode", "be friendly", "friendly ho jao",
                     "normal mode")
_STOP_JOKE_PHRASES = (
    "stop", "stop it", "stop joking", "stop the joke", "bas",
    "bas karo", "mazak band karo", "don't joke", "dont joke",
    "not funny", "sorry", "i'm sorry", "im sorry", "i am upset",
    "i'm upset", "naraz", "naraz hoon", "naraz hun",
)


def _bare_words(text):
    """The message's words with filler removed, for bare commands."""
    return [w for w in _norm(text).split() if w not in _FILLER_WORDS]


def is_serious_mode_command(text):
    """True when Faizan says (only) 'serious mode' / 'be serious'."""
    words = _bare_words(text)
    return any(words == p.split() for p in _SERIOUS_PHRASES)


def is_friendly_mode_command(text):
    """True when Faizan says (only) 'friendly mode' / 'normal mode'."""
    words = _bare_words(text)
    return any(words == p.split() for p in _FRIENDLY_PHRASES)


def is_stop_joke_command(text):
    """True when Faizan says stop / sorry / sounds upset — and the
    message is ONLY that (a bare command). 'Sorry, open the file'
    is a task with an apology attached, not a stop — it must NOT
    fire here, or the task would never run."""
    t = (text or "").strip()
    if len(t) > 40:
        return False
    words = _bare_words(t)
    return any(words == p.split() for p in _STOP_JOKE_PHRASES)


# --- window buttons ---------------------------------------------------
# BUILD 30 (voice call 2026-11-30): when Faizan clicks a real
# window's buttons — minimize, maximize, close, or the taskbar —
# Dextor JUMPS onto that button and reacts on top of it, instead of
# just staying still in one place. When nothing is clicked he stays
# put and does idle animations (the normal behaviour above).
#
# How the exe knows a button was clicked: a low-level mouse hook
# (WH_MOUSE_LL, Windows only — see jarvis.py _button_watch) sees
# every left-click, finds the top-level window under the cursor,
# and hands its rect + class to classify_button_click() here.
# Everything in this section is pure and unit-testable — no Win32
# calls, no windows, just numbers.
#
# Caption buttons sit at the top-right of a normal window, each
# about 45 px wide and 32 px tall (Windows 10/11 at 100% DPI),
# in the order minimize, maximize, close from the left. The taskbar
# is its own window (Shell_TrayWnd, and Shell_SecondaryTrayWnd on
# a second monitor) — any click on it is a taskbar click.

# Size of one caption button, in screen pixels.
CAPTION_BUTTON_WIDTH = 45
CAPTION_HEIGHT = 32

# Window classes that mean "the taskbar".
TASKBAR_CLASSES = ("Shell_TrayWnd", "Shell_SecondaryTrayWnd")

# What Dextor does on each button. "anim" is a cat-page call:
# "wave" -> wave(), any idle name -> playIdle(name), None -> no
# move (the arrival pop is the move). "mood" is set with setMood
# (None keeps the current mood). "line" is said in the text box.
BUTTON_REACTIONS = {
    # The window is shrinking away — wave it goodbye.
    "minimize": {
        "anim": "wave", "mood": None,
        "line": "Bye, Sir — I'll keep it safe down there.",
    },
    # The window is getting big — happy, wave on top of it.
    "maximize": {
        "anim": "wave", "mood": "happy",
        "line": "Big window, Sir! I like it up here.",
    },
    # The window is gone — sad, it closed.
    "close": {
        "anim": None, "mood": "sad",
        "line": "Oh... it closed, Sir.",
    },
    # He jumped onto the taskbar — pop in with sparkles, happy.
    "taskbar": {
        "anim": None, "mood": "happy",
        "line": "Pop! I'm on the taskbar, Sir.",
    },
}


def classify_button_click(x, y, rect, window_class):
    """Which window button (if any) sits under the click at (x, y)?
    rect is the top-level window's (left, top, right, bottom) in
    screen pixels; window_class is its Win32 class name. Returns
    "minimize" / "maximize" / "close" / "taskbar", or None when the
    click was not on a button (client area, title bar text, empty
    space). A click on Dextor's own windows is filtered out by the
    caller (jarvis.py checks the window title), not here."""
    left, top, right, bottom = rect
    if window_class in TASKBAR_CLASSES:
        if left <= x < right and top <= y < bottom:
            return "taskbar"
        return None
    # Caption buttons: inside the title bar, top-right of the window.
    if not (left <= x < right and top <= y < top + CAPTION_HEIGHT):
        return None
    if x >= right - CAPTION_BUTTON_WIDTH:
        return "close"
    if x >= right - 2 * CAPTION_BUTTON_WIDTH:
        return "maximize"
    if x >= right - 3 * CAPTION_BUTTON_WIDTH:
        return "minimize"
    return None


def button_target_position(button, x, y, rect, cat_size,
                           screen_w=None, screen_h=None):
    """Where the cat window goes so Dextor is ON the button.
    A caption button on a maximised window sits at the very top
    of the screen, so a cat tall enough to see cannot stand on it
    with his feet on the button and stay on screen — so for
    minimize / maximize / close he appears directly BENEATH the
    button, touching it (window top = button bottom, centred on
    the button). For the taskbar there is room above it, so he
    stands ON it — his feet on the taskbar's top edge (8 px of
    overlap so he really looks planted). rect is the top-level
    window's (left, top, right, bottom); (x, y) is the click point
    (only used for the taskbar). cat_size is the cat window's side
    in pixels (180 in the exe). Returns (win_x, win_y), clamped to
    >= 0 and, when screen_w/screen_h are given, inside the
    screen. Returns None for an unknown button name."""
    left, top, right, bottom = rect
    if button == "taskbar":
        win_x = x - cat_size // 2
        win_y = top - cat_size + 8
    elif button in ("minimize", "maximize", "close"):
        n = {"minimize": 3, "maximize": 2, "close": 1}[button]
        bx0 = right - n * CAPTION_BUTTON_WIDTH
        bx1 = right - (n - 1) * CAPTION_BUTTON_WIDTH
        cx = (bx0 + bx1) // 2
        win_x = cx - cat_size // 2
        win_y = top + CAPTION_HEIGHT
    else:
        return None
    win_x = max(0, win_x)
    win_y = max(0, win_y)
    if screen_w is not None:
        win_x = min(win_x, max(0, screen_w - cat_size))
    if screen_h is not None:
        win_y = min(win_y, max(0, screen_h - cat_size))
    return (win_x, win_y)


def pick_random_button_target(rects, rng=None):
    """Pick a random window button for Dextor to climb onto ON HIS
    OWN (Faizan, 2026-12-01 — autonomous/random motions: "agr use
    ksi button pr chadna ho to apni marzi se chade"). rects is a
    list of top-level window (left, top, right, bottom) rects (the
    caller already filtered out Dextor's own windows). Returns
    (button, x, y, rect) — the button name, the button's centre
    point, and the window rect — or None when there is no usable
    window. Only the caption buttons (minimize / maximize / close);
    the taskbar is never climbed on his own. Pure — pass a seeded
    random for tests."""
    rng = rng or random
    usable = [r for r in rects
              if r is not None and len(r) == 4
              and r[2] - r[0] >= 3 * CAPTION_BUTTON_WIDTH
              and r[3] - r[1] >= CAPTION_HEIGHT]
    if not usable:
        return None
    rect = usable[rng.randrange(len(usable))]
    button = rng.choice(["minimize", "maximize", "close"])
    n = {"minimize": 3, "maximize": 2, "close": 1}[button]
    left, top, right, bottom = rect
    cx = right - (n - 1) * CAPTION_BUTTON_WIDTH - CAPTION_BUTTON_WIDTH // 2
    cy = top + CAPTION_HEIGHT // 2
    return (button, cx, cy, rect)


def button_reaction(button):
    """What Dextor does on a button: a copy of its BUTTON_REACTIONS
    entry (anim / mood / line), or None for an unknown button."""
    entry = BUTTON_REACTIONS.get(button)
    if entry is None:
        return None
    return dict(entry)
