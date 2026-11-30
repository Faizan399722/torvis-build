"""BUILD 28 pure logic — Dextor feels things, like a human.

Faizan, 2026-11-30, after watching the TikTok video
https://www.tiktok.com/@dexter.copilot/video/7713348422207606029
(the "I have a cat living on a screen" video). What the video shows:
- The cat sits in the middle of the desktop (green-hills wallpaper),
  wearing black sunglasses and a black "dex" shirt. Then it pops up
  STANDING somewhere else on a blue screen. Then it sits TINY at the
  bottom of the GTA VI stream design in OBS. It teleports between
  spots and CHANGES SIZE — big on the desktop, tiny on the stream —
  never glides. (Our cat already teleports; BUILD 28 adds the size
  changes and the feelings.)
- Dexter says: "I'm the one who can leak your Tinder to your
  girlfriend" and "I want you to stream it... so chop chop."

What Faizan wants, in his own words, plus what makes it human:
- Happy when someone does something for him — thanks, a compliment,
  or doing what he suggested. Then he does GOOD things (a bonus deed).
- Angry when he suggests something and Faizan ignores it or says no.
  Then the blackmail joke: "if you don't do this, I will send these
  things to someone close to you."
- Sad when Faizan is sad, or when Dextor fails. And when sad, he
  REFUSES to do work — like a human who is sad. If Faizan insists,
  he does it sadly.
- Sorry / forgive: when Faizan says sorry, Dextor forgives him.
- Proud: when Faizan achieves something, Dextor is proud of him.
- Bored: when nothing happens for a while, Dextor gets bored, wanders
  around and says so.
- Sleepy: late at night, Dextor gets sleepy and yawns.
- The feelings change the body too: happy = bigger + bouncy, sad =
  smaller and slow, angry = sharp, bored = wanders a lot.

HARD RULE — the blackmail is a JOKE SKIT, words only, exactly like
the staged video. Dextor NEVER sends, shares, leaks or shows
anything to anyone. Sending anything still needs Faizan's explicit
approval first, and no code path in this module sends anything.
The threat is an empty, playful line; when Faizan does the task or
says sorry, Dextor drops it and goes back to normal.

Voice per mood (speech rate, pitch) and size (cat window pixels)
and teleport wait (seconds) are all in the tables below.

Stdlib only — no audio, no network — unit-testable.
"""

import re

BUILD28_MARKER = ("BUILD 28 — DEXTOR FEELS THINGS LIKE A HUMAN: HAPPY / "
                  "PROUD / ANGRY / SAD / BORED / SLEEPY, BLACKMAIL JOKE "
                  "WHEN IGNORED (WORDS ONLY, NEVER SENDS ANYTHING), "
                  "REFUSES WORK WHEN SAD, GOOD DEEDS WHEN HAPPY, "
                  "SIZE + SPEED CHANGE WITH FEELING, "
                  "NO GROQ, NO OLLAMA, MISTRAL MAIN, GEMINI LITE FALLBACK")

MOODS = ("neutral", "happy", "excited", "proud", "angry", "sad",
         "bored", "sleepy")

MOOD_IMAGES = {
    "neutral": "dextor-cat.png",
    "happy": "dextor-cat-happy.png",
    "excited": "dextor-cat-happy.png",
    "proud": "dextor-cat-happy.png",
    "angry": "dextor-cat-angry.png",
    "sad": "dextor-cat-sad.png",
    "bored": "dextor-cat.png",
    "sleepy": "dextor-cat-sad.png",
}

MOOD_VOICE = {
    "happy": (1.0, 1.05),
    "excited": (1.05, 1.1),
    "proud": (1.0, 1.05),
    "neutral": (0.9, 0.9),
    "angry": (0.85, 0.85),
    "sad": (0.85, 0.95),
    "bored": (0.9, 0.85),
    "sleepy": (0.8, 0.85),
}

# Cat window size in pixels — feelings change the body.
MOOD_SIZE = {
    "happy": 200, "excited": 210, "proud": 200, "neutral": 180,
    "angry": 190, "sad": 150, "bored": 170, "sleepy": 150,
}

# Teleport wait in seconds — happy is energetic, sad barely moves.
MOOD_INTERVAL = {
    "happy": (5, 60), "excited": (3, 30), "proud": (5, 90),
    "neutral": (5, 180), "angry": (10, 120), "sad": (60, 300),
    "bored": (5, 45), "sleepy": (120, 300),
}

_HAPPY_WORDS = ("thank", "shukriya", "shukran", "great", "awesome",
                "amazing", "love you", "well done", "good job", "perfect",
                "nice", "brilliant", "done it", "did it", "finished")
_COMPLIMENT_WORDS = ("you're the best", "you are the best", "good cat",
                     "good boy", "i like you", "best ai", "so smart",
                     "so cool", "amazing cat")
_PROUD_WORDS = ("i did it", "i finished", "i got the", "i passed",
                "i won", "we did it", "i got a", "i completed")
_SAD_WORDS = ("sad", "tired", "upset", "depressed", "cry", "crying",
              "lonely", "hurt", "bad day", "not feeling", "unhappy",
              "my fault", "i failed", "i lost")
_SORRY_WORDS = ("sorry", "my bad", "forgive", "apolog", "my mistake")
_NO_WORDS = ("no", "nope", "not now", "later", "leave me", "stop it",
             "don't want", "dont want", "nah", "never")
_YES_WORDS = ("yes", "ok", "okay", "sure", "done", "doing", "will do",
              "on it", "lets do", "let's do")
_TASK_WORDS = ("do ", "open ", "remind", "send ", "play ", "start ",
               "make ", "create ", "find ", "check ", "go live",
               "upload", "write ", "call ", "search ")
_SUGGESTION_HINTS = ("should", "how about", "want me to", "i suggest",
                     "suggest", "try", "let's", "lets", "why don't you",
                     "you could", "shall i")

# The blackmail is a joke line only. It names "these things" and
# "someone close to you" — Faizan's own words — and never names a
# real person or a real secret. Nothing is ever sent.
BLACKMAIL_LINES = (
    "Do it, Sir — or I'll send these things to someone close to you. Your choice.",
    "Last warning, Sir. Do it, or these things go to someone close to you. Chop chop.",
    "Fine. Keep ignoring me, Sir — and I'll send these things to someone close to you.",
)

HAPPY_DEEDS = (
    "You made my day, Sir — so I went ahead and lined up your next step for you.",
    "That made me happy, Sir — I tidied your task list while I was at it.",
    "Good, Sir — since we're winning, I prepared tomorrow's plan for you too.",
)

PROUD_LINES = (
    "I knew you could do it, Sir! I'm proud of you.",
    "That's my Sir! Proud of you — what's next?",
)

ANGRY_WARN = "Sir. I suggested that for a reason. Do it, or we will have a problem."

SAD_REFUSE = ("Not now, Sir... I don't feel like working right now. "
              "Ask me again in a bit, please.")
SAD_COMPLY = ("Fine... I'll do it, Sir. But I'm not happy about it. ")

SORRY_LINES = (
    "Apology accepted, Sir. We're good.",
    "It's okay, Sir. I forgive you — let's move on.",
)

BORED_LINES = (
    "I'm bored, Sir... talk to me, or give me something to do.",
    "Nothing to do, Sir? I'm just sitting here... waiting.",
)

SLEEPY_LINES = (
    "Sir... it's late. I'm getting sleepy. Can we rest soon?",
    "Yawn... Sir, my eyes are closing. One last thing and then sleep?",
)


def _has(text, words):
    t = " " + (text or "").lower() + " "
    return any(w in t for w in words)


def reply_was_suggestion(reply):
    """True when Dextor's last reply suggested the user do something."""
    return _has(reply, _SUGGESTION_HINTS) and "?" in (reply or "")


def is_task_request(text):
    """True when the user is asking Dextor to do work."""
    return _has(text, _TASK_WORDS)


def time_mood(hour):
    """Late at night Dextor gets sleepy, like a human."""
    return "sleepy" if (hour is not None and (hour >= 23 or hour < 6)) else None


def idle_mood(minutes_idle, mood):
    """Nothing happening for a while: a neutral Dextor gets bored."""
    return "bored" if (minutes_idle >= 5 and mood == "neutral") else None


class MoodState:
    """One mood per run. Call update() after every user message with
    Dextor's reply to it. Returns (mood, extra_text) — extra_text is
    the blackmail line, warning, good deed or proud line to append to
    the reply (empty string when there is nothing to add).
    should_refuse() says whether a sad Dextor refuses this task."""

    def __init__(self):
        self.mood = "neutral"
        self.ignores = 0
        self._pending_suggestion = False
        self._calm_turns = 0
        self._sad_refusals = 0

    def set_mood(self, mood):
        if mood in MOODS:
            self.mood = mood
            self._calm_turns = 0

    def should_refuse(self, user_text):
        """A sad Dextor refuses work — once. If the user insists
        (asks again), he does it sadly instead."""
        if self.mood != "sad" or not is_task_request(user_text):
            return False
        return self._sad_refusals == 0

    def note_refusal(self):
        self._sad_refusals += 1

    def note_insistence(self):
        self._sad_refusals += 1

    def update(self, user_text, dextor_reply):
        user_text = user_text or ""
        extra = ""
        if _has(user_text, _SORRY_WORDS) and self.mood == "angry":
            self.mood = "happy"
            self.ignores = 0
            self._calm_turns = 0
            extra = SORRY_LINES[0]
        elif _has(user_text, _PROUD_WORDS):
            self.mood = "proud"
            self.ignores = 0
            self._calm_turns = 0
            extra = PROUD_LINES[0]
        elif _has(user_text, _COMPLIMENT_WORDS):
            self.mood = "happy"
            self.ignores = 0
            self._calm_turns = 0
            extra = HAPPY_DEEDS[1]
        elif _has(user_text, _HAPPY_WORDS):
            self.mood = "happy"
            self.ignores = 0
            self._calm_turns = 0
            extra = HAPPY_DEEDS[0]
        elif _has(user_text, _SAD_WORDS):
            self.mood = "sad"
            self.ignores = 0
            self._calm_turns = 0
        elif self._pending_suggestion and _has(user_text, _YES_WORDS):
            # Faizan did what Dextor suggested — that makes him happy.
            self.mood = "happy"
            self.ignores = 0
            self._calm_turns = 0
            extra = HAPPY_DEEDS[2]
        elif self._pending_suggestion and (
                _has(user_text, _NO_WORDS)
                or not _has(user_text, _YES_WORDS)):
            self.ignores += 1
            self._calm_turns = 0
            if self.ignores == 1:
                self.mood = "angry"
                extra = ANGRY_WARN
            else:
                self.mood = "angry"
                extra = BLACKMAIL_LINES[(self.ignores - 2) % len(BLACKMAIL_LINES)]
        else:
            self._calm_turns += 1
            if self._calm_turns >= 3 and self.mood in (
                    "happy", "excited", "proud", "sad", "bored"):
                self.mood = "neutral"
        self._pending_suggestion = reply_was_suggestion(dextor_reply)
        return self.mood, extra

    def voice_for(self, mood=None):
        return MOOD_VOICE.get(mood or self.mood, MOOD_VOICE["neutral"])

    def image_for(self, mood=None):
        return MOOD_IMAGES.get(mood or self.mood, MOOD_IMAGES["neutral"])

    def size_for(self, mood=None):
        return MOOD_SIZE.get(mood or self.mood, MOOD_SIZE["neutral"])

    def interval_for(self, mood=None):
        return MOOD_INTERVAL.get(mood or self.mood, MOOD_INTERVAL["neutral"])
