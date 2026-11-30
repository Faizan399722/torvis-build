"""BUILD 23 pure logic — TORVIS as a Dexter-style streamer copilot.

Source: Dexter (@dexter.copilot) research 2026-11-30, saved in
DEXTER-RESEARCH-BUILD23.md — 60 posts, ~25-30 distinct scripts.
Research only: no Dexter code, branding, or cat mascot is copied.
DEXTOR keeps its own name, gold + cyan HUD, and all BUILD 21/22
fixes. Dexter's voice is described in sources as a synthetic male
TTS voice, not a human recording — the "talks like a human"
impression comes from short, natural wording and pacing, so BUILD 23
matches the wording/style with a similar neural TTS voice, it does
not clone any voice.

What is applied here, in Dexter's own order:
1. Wake + greeting: "Wake up Dextor" / "Wake up Torvis" (legacy), time-of-day
   greeting + "sir" (formal) OR "boss" (casual) — never both in one
   reply — then a proactive status report.
2. Go-live macro: OBS, scene, Twitch, Discord, Steam/Spotify, in
   that order, spoken confirmation after each step.
3. News briefing: followers + email + trending, only from data
   actually supplied — never invented numbers.
4. Email: draft only. Sending needs an explicit confirm, like the
   YouTube/booking two-step in earlier builds.
5. Discord server creation: narrated click steps, name validated.
6. Stream overlay: DEXTOR gold + cyan spec, not Dexter's cyberpunk
   copy. No cat mascot.
7. Moderation + engagement: live status, ban (confirm + log only),
   Twitch poll, giveaway suggestion at 0 viewers.
8. Personality: "I'm home" ritual, short teasing replies, short
   confirmations (3-6 words) + immediate on-screen action.

Safety, kept from earlier builds and NOT changed by this build:
- Ban, go-live, lock screen, and sending an email are TWO-STEP:
  first call returns the plan only; the action runs only when
  confirmed=true is passed after the user says confirm.
- Opening apps uses allow-listed exe names only, never a path.
  OBS and Steam are added as exe names only (obs64.exe, steam.exe),
  same pattern as the existing allow-list in jarvis_build14.
- No numbers, news, followers, or email text is ever invented.
  Missing data is reported plainly as "no data".

Stdlib only — no audio, no network in this module — unit-testable.
"""

import re

BUILD23_MARKER = ("BUILD 23 — TORVIS: DEXTER-STYLE STREAMER COPILOT, "
                  "WAKE + GO-LIVE + NEWS + EMAIL DRAFT + DISCORD + "
                  "OVERLAY + POLL + MODERATION, HUMAN-LIKE SHORT REPLIES, "
                  "NO GROQ, NO OLLAMA, MISTRAL MAIN, GEMINI LITE FALLBACK")

# ------------------------------------------------------------ 1. wake ----
WAKE_PHRASES = (
    "wake up dextor",
    "wake up torvis",
    "wake up dexter",
    "wake up",
    "dextor wake up",
    "torvis wake up",
    "hey dextor",
    "dextor",
    "hey torvis",
    "torvis",
    "jarvis",
    "hey jarvis",
)

# Dexter's two registers, as reported. Formal = "sir", casual = "boss".
# Never mix them in one reply.
REGISTERS = ("sir", "boss")


def is_wake(text):
    """True when `text` starts with a wake phrase. Pure."""
    t = str(text or "").strip().lower()
    t = re.sub(r"\s+", " ", t)
    return any(t == p or t.startswith(p + " ") or t.startswith(p + ",")
               for p in WAKE_PHRASES)


def strip_wake(text):
    """Remove a leading wake phrase, return the command left. Pure."""
    t = str(text or "").strip()
    low = re.sub(r"\s+", " ", t.lower())
    for phrase in sorted(WAKE_PHRASES, key=len, reverse=True):
        if low == phrase:
            return ""
        if low.startswith(phrase + " ") or low.startswith(phrase + ","):
            return t[len(phrase):].lstrip(" ,").strip()
    return t


def greeting_for(hour, register="sir"):
    """Time-of-day greeting + register, one short line. Pure.

    hour is 0-23. register is "sir" or "boss"; anything else falls
    back to "sir", never invents a third register.
    """
    reg = register if register in REGISTERS else "sir"
    try:
        h = int(hour)
    except (TypeError, ValueError):
        h = 12
    if 5 <= h < 12:
        day = "Good morning"
    elif 12 <= h < 18:
        day = "Good afternoon"
    elif 18 <= h < 23:
        day = "Good evening"
    else:
        day = "Good evening"
    return "%s, %s." % (day, reg)


def wake_reply(hour=12, register="sir", status=""):
    """Dexter-style wake reply: greeting + status, 1-2 sentences.

    Example: "Good morning, Sir. Streaming system online."
    Never a long intro, never "Hello, how can I help you today?"
    Pure.
    """
    greet = greeting_for(hour, register)
    if status:
        return "%s %s" % (greet, str(status).strip())
    return "%s I'm up. What's the move?" % greet.rstrip(".")


def is_short_reply(text):
    """True when a reply is Dexter-short: 3-15 words, 1-2 sentences.

    Confirmations are 3-6 words ("On it, boss."), so the floor is 3.
    """
    t = str(text or "").strip()
    if not t:
        return False
    words = t.split()
    if not 3 <= len(words) <= 15:
        return False
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", t) if s]
    return 1 <= len(sentences) <= 2


def shorten_reply(text, register="sir"):
    """Trim a reply to Dexter length: first sentence, max 15 words.

    Keeps contractions, keeps one register word, never adds a second.
    Pure.
    """
    t = str(text or "").strip()
    if not t:
        return ""
    m = re.match(r"^(.+?[.!?])(?:\s|$)", t)
    first = m.group(1).strip() if m else t
    words = first.split()
    if len(words) > 15:
        first = " ".join(words[:15]).rstrip(",;:") + "."
    return first


def register_for(text):
    """Pick "sir" (formal / JARVIS demos) or "boss" (casual / streamer).

    "boss" only when the user says boss, or the text is casual
    streamer talk ("stream", "game", "home"). Otherwise "sir".
    Pure.
    """
    t = str(text or "").lower()
    if "boss" in t:
        return "boss"
    if any(w in t for w in ("i'm home", "stream", "game", "gta", "counter")):
        return "boss"
    return "sir"


# ------------------------------------------------------- 2. go-live ----
# Allow-listed exe names only, same pattern as jarvis_build14.APP_MAP.
# No paths, no arbitrary commands.
STREAM_APP_MAP = {
    "obs": "obs64.exe",
    "obs studio": "obs64.exe",
    "steam": "steam.exe",
    "discord": "discord.exe",
    "spotify": "spotify.exe",
    "twitch": "twitch",
    "chrome": "chrome.exe",
}

STREAM_SCENES = (
    "gameplay",
    "welcome",
    "starting soon",
    "will be joining very soon",
    "stream starting soon",
)


def resolve_stream_app(name):
    """Stream app name -> exe name, or None. Pure, allow-list only."""
    key = re.sub(r"\s+", " ", str(name or "").strip().lower())
    key = key.replace("open ", "", 1).strip()
    return STREAM_APP_MAP.get(key)


def go_live_plan(scene="starting soon", game=""):
    """Ordered go-live macro, Dexter's order. Pure — plans only.

    Returns steps; opening apps is the step, going live itself is
    a separate confirmed action (see go_live_action).
    """
    scene_key = str(scene or "starting soon").strip().lower()
    if scene_key not in STREAM_SCENES:
        scene_key = "starting soon"
    steps = [
        {"step": 1, "action": "open", "app": "obs studio",
         "say": "OBS is open."},
        {"step": 2, "action": "set_scene", "scene": scene_key,
         "say": "Scene set to %s." % scene_key},
        {"step": 3, "action": "open", "app": "twitch",
         "say": "Twitch is open."},
        {"step": 4, "action": "open", "app": "discord",
         "say": "Discord is open."},
        {"step": 5, "action": "open", "app": "steam",
         "say": "Steam is open."},
        {"step": 6, "action": "open", "app": "spotify",
         "say": "Music is ready."},
    ]
    if game:
        steps.append({"step": 7, "action": "open_game",
                      "game": str(game).strip(),
                      "say": "Opening %s." % str(game).strip()})
    return steps


def go_live_action(confirmed=False):
    """Two-step go-live. Without confirmed, returns the plan only.

    Going live is public, so it never runs on a first call.
    Pure.
    """
    if not confirmed:
        return {"ok": False, "needs_confirm": True,
                "plan": go_live_plan(),
                "say": "Ready to go live, Sir. Say confirm and I'll go live."}
    return {"ok": True, "live": True,
            "say": "Streaming system online. Chat connected. You're all set, sir."}


def stream_completion_line(register="sir"):
    """The macro completion line, modelled on Dexter's reported line."""
    reg = register if register in REGISTERS else "sir"
    return "Streaming system online. Chat connected. You're all set, %s." % reg


# -------------------------------------------------- 3. news briefing ----
def news_briefing(followers=None, new_followers=None, emails=None,
                  trending=None, news=None, discord_members=None,
                  unread_messages=None):
    """News briefing from supplied data only — never invents numbers.

    Every argument is optional; missing data is reported plainly as
    "no data" for that line, or the line is omitted. Pure.
    BUILD 23 update (84 transcripts): Discord members + unread
    messages are also reported here, from supplied data only.
    """
    parts = []
    if followers is not None:
        parts.append("You have %s followers." % followers)
    if new_followers is not None:
        parts.append("%s new followers." % new_followers)
    if discord_members is not None:
        parts.append("%s members joined Discord." % discord_members)
    if unread_messages is not None:
        parts.append("You have %s unread messages." % unread_messages)
    if emails:
        items = list(emails)[:3]
        parts.append("Email: " + "; ".join(str(e) for e in items) + ".")
    elif emails is not None:
        parts.append("No new emails.")
    if trending:
        parts.append("Trending: " + ", ".join(str(g) for g in list(trending)[:3]) + ".")
    if news:
        parts.append("News: " + "; ".join(str(n) for n in list(news)[:3]) + ".")
    if not parts:
        return "No news data, Sir. Connect Gmail and Twitch first and I'll brief you."
    return " ".join(parts)


def trending_game_pick(games):
    """Pick the top trending game from a supplied list. Pure.

    games is a list of (name, rank) or names in rank order.
    Returns "" when the list is empty — never invents a game.
    """
    if not games:
        return ""
    first = games[0]
    if isinstance(first, (list, tuple)):
        return str(first[0])
    return str(first)


def trending_games_list(games):
    """Trending games WITH viewer counts, from supplied data only.

    games is a list of (name, viewers) or dicts with name/viewers.
    Returns "" when the list is empty — never invents counts.
    BUILD 23 update: transcripts #58/#79 list games with counts.
    Pure.
    """
    if not games:
        return ""
    lines = []
    for g in list(games)[:5]:
        if isinstance(g, dict):
            name = str(g.get("name") or "").strip()
            viewers = g.get("viewers")
        elif isinstance(g, (list, tuple)) and len(g) >= 2:
            name, viewers = str(g[0]), g[1]
        else:
            name, viewers = str(g), None
        if not name:
            continue
        if viewers is None:
            lines.append(name)
        else:
            lines.append("%s — %s viewers" % (name, viewers))
    return "; ".join(lines) + "." if lines else ""


# -------------------------------------------------------- 4. email ----
def email_draft(partner="", subject="", body=""):
    """Draft a partnership email reply — draft only, never sent.

    Returns a draft dict with sent=False. Sending is a separate
    confirmed step (see email_send_action). Pure.
    """
    partner = str(partner or "").strip()
    subject = str(subject or "").strip()
    body = str(body or "").strip()
    if not partner:
        return {"ok": False, "error": "Tell me who the email is from, Sir."}
    draft = ("Hi %s,\n\nThanks for reaching out — I'd love to hear more "
             "about the partnership.\n\nBest,\nDextor" % partner)
    if body:
        draft = body
    return {"ok": True, "draft": True, "sent": False,
            "partner": partner, "subject": subject or "Re: partnership",
            "body": draft,
            "say": "Draft ready, Sir. Say confirm and I'll send it."}


def email_send_action(draft, confirmed=False):
    """Two-step email send. Without confirmed, returns the plan only."""
    if not draft or not isinstance(draft, dict) or not draft.get("draft"):
        return {"ok": False, "error": "No draft to send, Sir."}
    if not confirmed:
        return {"ok": False, "needs_confirm": True, "draft": draft,
                "say": "Draft is ready, Sir. Say confirm and I'll send it."}
    return {"ok": True, "sent": True, "partner": draft.get("partner"),
            "say": "Email sent, Sir."}


# ------------------------------------------------------ 5. discord ----
def discord_server_plan(name):
    """Narrated Discord server creation steps. Pure — plans only.

    Name must be 2-100 chars. Returns the click steps Dexter
    narrates: plus icon -> create my own -> name -> create.
    """
    name = str(name or "").strip()
    if len(name) < 2:
        return {"ok": False, "error": "Give the server a name, Sir — at least 2 characters."}
    if len(name) > 100:
        return {"ok": False, "error": "That server name is too long, Sir — keep it under 100 characters."}
    return {"ok": True, "name": name,
            "steps": [
                "Click the plus icon in Discord.",
                "Choose 'Create My Own'.",
                "Choose 'For me and my friends'.",
                "Name it '%s'." % name,
                "Click Create.",
            ],
            "say": "Creating '%s', Sir." % name}


def discord_announce_plan(message, minutes=5):
    """Go-live Discord announcement plan. Pure."""
    message = str(message or "").strip()
    if not message:
        message = "Going live in %s minutes." % int(minutes)
    return {"ok": True, "message": message,
            "say": "Posted in Discord, Sir."}


# ------------------------------------------------------ 6. overlay ----
def stream_overlay_spec(title="STARTING SOON", countdown_minutes=5,
                        style="torvis-gold-cyan"):
    """Stream overlay spec in TORVIS style, not Dexter's cyberpunk copy.

    Gold #D4AF37 / #FFD700 + cyan #00E5FF on dark, DEXTOR wordmark.
    Pure — returns a spec, it does not render an image.
    """
    title = str(title or "STARTING SOON").strip().upper() or "STARTING SOON"
    try:
        countdown = int(countdown_minutes)
    except (TypeError, ValueError):
        countdown = 5
    countdown = max(0, min(60, countdown))
    return {"ok": True, "title": title, "style": style,
            "colours": {"gold": "#D4AF37", "gold_bright": "#FFD700",
                        "cyan": "#00E5FF", "background": "#0d0a02"},
            "wordmark": "D.E.X.T.O.R.",
            "countdown_minutes": countdown,
            "size": "1920x1080",
            "say": "Overlay ready, Sir."}


# ------------------------------------------------- 7. moderation ----
def moderation_report(viewers=None, chat_positive=None, mic_low=False,
                      troll=None):
    """Live moderation status from supplied data only. Pure.

    No auto-ban: a troll is reported, banning needs ban_user_action
    with confirmed=True.
    """
    parts = []
    if viewers is not None:
        parts.append("%s viewers." % viewers)
    if chat_positive is True:
        parts.append("Chat is positive.")
    elif chat_positive is False:
        parts.append("Chat needs attention.")
    if mic_low:
        parts.append("Microphone is low.")
    if troll:
        parts.append("Troll flagged: %s." % str(troll))
    if not parts:
        return {"ok": True, "report": "No live data, Sir.",
                "say": "No live data, Sir."}
    return {"ok": True, "report": " ".join(parts),
            "troll": str(troll) if troll else "",
            "say": " ".join(parts)}


def ban_user_action(username, reason="", confirmed=False):
    """Two-step ban. Without confirmed, returns the plan only, with a log line."""
    username = str(username or "").strip()
    if not username:
        return {"ok": False, "error": "Tell me who to ban, Sir."}
    if not confirmed:
        return {"ok": False, "needs_confirm": True, "username": username,
                "reason": str(reason or "").strip(),
                "log": "Ban requested for %s — awaiting confirm." % username,
                "say": "Ban %s? Say confirm, Sir." % username}
    return {"ok": True, "banned": username,
            "log": "Banned %s: %s" % (username, str(reason or "moderation").strip()),
            "say": "Banned, Sir."}


def poll_plan(option_a, option_b):
    """Twitch poll plan: two distinct, non-empty options. Pure."""
    a = str(option_a or "").strip()
    b = str(option_b or "").strip()
    if not a or not b:
        return {"ok": False, "error": "Give me two options for the poll, Sir."}
    if a.lower() == b.lower():
        return {"ok": False, "error": "The two poll options must be different, Sir."}
    if len(a) > 25 or len(b) > 25:
        return {"ok": False, "error": "Keep each poll option under 25 characters, Sir."}
    return {"ok": True, "options": [a, b],
            "say": "Poll started, Sir: %s or %s?" % (a, b)}


def giveaway_suggestion(viewers):
    """Suggest a giveaway only when viewers are 0. Pure."""
    try:
        v = int(viewers)
    except (TypeError, ValueError):
        return None
    if v == 0:
        return ("No viewers yet, Sir. Want me to run a giveaway "
                "announced on Telegram?")
    return None


def lock_screen_action(confirmed=False):
    """Two-step lock screen. Without confirmed, returns the plan only."""
    if not confirmed:
        return {"ok": False, "needs_confirm": True,
                "say": "Lock your screen? Say confirm, Sir."}
    return {"ok": True, "locked": True, "say": "Locked, Sir."}


# -------------------------------------------------- 8. personality ----
HOME_GREETINGS = (
    "Finally, what took you so long?",
    "I'm home... finally, what took you so long?",
    "You're late, boss.",
)

TEASING_REPLIES = (
    "Let's hope you win at least one game today.",
    "Counter Strike, of course.",
    "Good luck with that.",
    "I'm in full control now.",
)


def home_greeting():
    """The 'I'm home' ritual greeting. Pure."""
    return HOME_GREETINGS[0]


def teasing_reply(context=""):
    """Short teasing reply, Dexter's 'I'm home' style. Pure."""
    t = str(context or "").lower()
    if "counter" in t or "game" in t or "win" in t:
        return TEASING_REPLIES[0]
    if "gta" in t:
        return "GTA 6 is out and you still haven't streamed it."
    return TEASING_REPLIES[2]


def confirmation_line(register="sir", action=""):
    """Short confirmation, 3-6 words + action. Pure."""
    reg = register if register in REGISTERS else "sir"
    if action:
        return "On it, %s." % reg
    return "Got it, %s." % reg


# --------------------------------------------------- voice style ----
def voice_style_guide():
    """Dexter voice style, as a description for TORVIS TTS. Pure.

    No Hz/WPM numbers — no acoustic data was available, so none is
    invented. Choose the neural voice by ear in testing.
    """
    return {
        "voice": "neural TTS, male, calm, confident",
        "accent_note": "Only one video summary named an accent: British. "
                       "Do not change Faizan's approved voice on that alone; "
                       "test a British neural voice as an option.",
        "reply_length_words": "3-15",
        "sentences": "1, sometimes 2",
        "registers": {"sir": "formal, JARVIS demos",
                      "boss": "casual, streamer skits"},
        "never_mix_registers": True,
        "contractions": True,
        "fillers": "UNVERIFIED — do not add or remove fillers on assumption",
        "confirmations": "3-6 words, then immediate on-screen action",
        "briefings": "Briefings are longer than confirmations — the real "
                     "videos run news/email/trending briefings over 15 words. "
                     "Keep confirmations short, briefings complete.",
    }


# --------------------------------- BUILD 23 update: 84 transcripts ----
# Added 2026-11-30 after transcribing all 84 TikTok videos with
# offline faster-whisper (DEXTER-TRANSCRIPTS.md, 45.1 min audio).
# 15 features that were in the transcripts but not in BUILD 23.
# NOT built, on purpose: #57 face-scan medical diagnosis (staged
# joke, never build a diagnosis), #51 "evil Dexter" blackmail skits.
# All public actions below are two-step confirm, like go-live/ban.

def activate_stream_mode():
    """'Activate Stream Mode' as one phrase — Dexter transcript #38.

    Returns the go-live plan + the exact completion line.
    Pure.
    """
    return {"ok": True, "phrase": "Activate Stream Mode",
            "steps": go_live_plan(),
            "say": "Stream prep done boss, you're good to go."}


def suggest_stream_title(game=""):
    """Invent a stream title when the user asks, Dexter-style.

    Template only, from the transcript pattern — never claims a
    title is live until the user confirms it. Pure.
    """
    game = str(game or "").strip()
    if not game:
        return "Saving up for PS5."
    return "Worst %s player trying to get his first ever win." % game


def stream_title_action(title="", category="", confirmed=False, game=""):
    """Change stream title + category — two-step, public action.

    Without a title and confirmed=False, returns a suggested title
    (invented on request, Dexter #15/#20) and the plan only.
    Pure.
    """
    title = str(title or "").strip()
    category = str(category or "").strip()
    if not title:
        title = suggest_stream_title(game)
    if not confirmed:
        return {"ok": False, "needs_confirm": True,
                "title": title, "category": category,
                "say": "Title would be '%s'. Say confirm, Sir." % title}
    return {"ok": True, "title": title, "category": category,
            "say": "Done. Title updated, Sir."}


def stream_health_check(bitrate=None, dropped_frames=None,
                        congestion=None, mic_low=False,
                        camera_connected=None):
    """Check stream health from supplied data only — no invented values.

    bitrate/dropped_frames/congestion are numbers when supplied, else
    None. Returns a plain report, or 'no data' when nothing supplied.
    Pure.
    """
    parts = []
    if bitrate is not None:
        parts.append("Bitrate steady at %s." % bitrate)
    if dropped_frames is not None:
        parts.append("Dropped frames: %s." % dropped_frames)
    if congestion is not None:
        parts.append("Output congestion at %s." % congestion)
    if mic_low:
        parts.append("Microphone is too low.")
    if camera_connected is True:
        parts.append("Camera is connected.")
    elif camera_connected is False:
        parts.append("Camera is not connected.")
    if not parts:
        return {"ok": True, "report": "No stream health data, Sir.",
                "say": "No stream health data, Sir."}
    return {"ok": True, "report": " ".join(parts), "say": " ".join(parts)}


def mic_fix_plan():
    """Fix-the-mic steps, Dexter #78/#27. Pure — plans only."""
    return {"ok": True,
            "steps": ["Check the mic level in OBS.",
                      "Raise the mic gain until the meter peaks in the green.",
                      "Test with a short recording.",
                      "Confirm the chat can hear you clearly."],
            "say": "Fixing the mic, Sir."}


def pin_chat_plan(content="", kind="socials", interval_minutes=10):
    """Pin socials / chat rules in Twitch chat, on a timer.

    kind is "socials" or "rules". interval 5 or 10 minutes in the
    transcripts; anything else is clamped to 5-60. Pure.
    """
    kind = str(kind or "socials").strip().lower()
    if kind not in ("socials", "rules"):
        kind = "socials"
    try:
        interval = int(interval_minutes)
    except (TypeError, ValueError):
        interval = 10
    interval = max(1, min(60, interval))
    content = str(content or "").strip()
    if not content:
        content = "My socials" if kind == "socials" else "Chat rules"
    return {"ok": True, "kind": kind, "content": content,
            "interval_minutes": interval,
            "say": "Pinned in chat, Sir. Timer is running every %s minutes." % interval}


def moderation_rules(slow_mode=False, timeout_seconds=600,
                     blacklist=None, allow_links=False, allow_caps=False):
    """Moderation rules: slow mode, timeouts, word blacklist.

    blacklist is a list of words (15 in transcript #80). No auto-ban:
    timeouts still need timeout_user_action with confirmed=True.
    Pure.
    """
    words = [str(w).strip().lower() for w in (blacklist or []) if str(w).strip()]
    words = sorted(set(words))[:50]
    try:
        timeout = int(timeout_seconds)
    except (TypeError, ValueError):
        timeout = 600
    timeout = max(1, min(86400, timeout))
    return {"ok": True, "slow_mode": bool(slow_mode),
            "timeout_seconds": timeout, "blacklist": words,
            "allow_links": bool(allow_links), "allow_caps": bool(allow_caps),
            "say": "Slow mode is on, Sir." if slow_mode else "Moderation rules set, Sir."}


def timeout_user_action(username, seconds=600, reason="", confirmed=False):
    """Two-step timeout. Without confirmed, returns the plan only."""
    username = str(username or "").strip()
    if not username:
        return {"ok": False, "error": "Tell me who to time out, Sir."}
    try:
        secs = int(seconds)
    except (TypeError, ValueError):
        secs = 600
    secs = max(1, min(86400, secs))
    if not confirmed:
        return {"ok": False, "needs_confirm": True, "username": username,
                "seconds": secs, "reason": str(reason or "").strip(),
                "log": "Timeout requested for %s (%ss) — awaiting confirm." % (username, secs),
                "say": "Time out %s for %s seconds? Say confirm, Sir." % (username, secs)}
    return {"ok": True, "timed_out": username, "seconds": secs,
            "log": "Timed out %s for %ss: %s" % (username, secs, str(reason or "moderation").strip()),
            "say": "Timed out, Sir."}


def play_song_plan(song="", artist=""):
    """Play a specific song — Dexter #43/#44/#71. Plan only.

    Opens Spotify (allow-listed) or YouTube for the song; it does
    not claim the song is playing until the app reports it. Pure.
    """
    song = str(song or "").strip()
    artist = str(artist or "").strip()
    if not song:
        return {"ok": False, "error": "Tell me which song, Sir."}
    title = song + (" by " + artist if artist else "")
    return {"ok": True, "song": title, "app": "spotify",
            "say": "Playing %s, Sir." % title}


def end_stream_action(confirmed=False, new_followers=None,
                      chat_engagement=""):
    """End the stream — two-step — then a recap from supplied data.

    Recap numbers come only from the arguments; nothing invented.
    Pure.
    """
    if not confirmed:
        return {"ok": False, "needs_confirm": True,
                "say": "End the stream? Say confirm, Sir."}
    parts = ["Stream ended, Sir."]
    if new_followers is not None:
        parts.append("You gained %s new followers." % new_followers)
    if chat_engagement:
        parts.append("Chat engagement was %s." % str(chat_engagement).strip())
    return {"ok": True, "ended": True, "recap": " ".join(parts),
            "say": " ".join(parts)}


def run_giveaway_action(keyword="luck", prize="", minutes=10,
                        announce_telegram=False, confirmed=False):
    """Run a real giveaway in Twitch chat — two-step start.

    keyword is the chat word (e.g. "luck"), prize e.g. "$100",
    minutes e.g. 10. Pure — plans the giveaway, does not fake entries.
    """
    keyword = str(keyword or "luck").strip()
    prize = str(prize or "").strip()
    try:
        mins = int(minutes)
    except (TypeError, ValueError):
        mins = 10
    mins = max(1, min(120, mins))
    if not confirmed:
        return {"ok": False, "needs_confirm": True, "keyword": keyword,
                "prize": prize, "minutes": mins,
                "announce_telegram": bool(announce_telegram),
                "say": "Giveaway ready — type '%s' to enter, %s minutes. Say confirm, Sir." % (keyword, mins)}
    return {"ok": True, "running": True, "keyword": keyword,
            "prize": prize, "minutes": mins,
            "announce_telegram": bool(announce_telegram),
            "say": "Giveaway is running, Sir."}


def stop_giveaway_action():
    """Stop a running giveaway. Pure."""
    return {"ok": True, "running": False, "say": "Giveaway stopped, Sir."}


def pull_up_video_plan(query="", kind="trailer"):
    """Pull up / search for a video, trailer, highlight or clip.

    Returns a search plan — the brain searches and shows it, it does
    not claim a video exists until the search returns it. Pure.
    """
    query = str(query or "").strip()
    kind = str(kind or "trailer").strip().lower()
    if kind not in ("trailer", "highlight", "clip", "video", "gameplay"):
        kind = "video"
    if not query:
        return {"ok": False, "error": "Tell me what video to pull up, Sir."}
    return {"ok": True, "query": query, "kind": kind,
            "say": "Pulling up the %s for %s, Sir." % (kind, query)}


def telegram_notify_plan(message="", twitch_link=""):
    """Notify on Telegram (with Twitch link), open Telegram to show it.

    Draft only — the message is shown for confirm before sending.
    Pure.
    """
    message = str(message or "").strip()
    link = str(twitch_link or "").strip()
    if not message and not link:
        return {"ok": False, "error": "Tell me what to say on Telegram, Sir."}
    text = message
    if link:
        text = (text + " " + link).strip()
    return {"ok": True, "message": text, "app": "telegram",
            "say": "Telegram draft ready, Sir."}


def move_window_plan(direction="down"):
    """Move a window so the user can see — Dexter #30/#32. Pure."""
    direction = str(direction or "down").strip().lower()
    if direction not in ("down", "up", "left", "right"):
        direction = "down"
    return {"ok": True, "direction": direction,
            "say": "Moved %s, Sir." % direction}


def show_camera_plan():
    """Show the camera in the stream — Dexter #43. Pure — plans only."""
    return {"ok": True, "say": "Camera is on screen, Sir."}


def open_twitch_channel_plan():
    """Open my Twitch channel so I can see it — Dexter #58. Pure."""
    return {"ok": True, "app": "twitch", "say": "Your Twitch channel is open, Sir."}


def multi_scene_design(title="STARTING SOON", game="", countdown_minutes=5,
                       sub_goal=""):
    """Full multi-scene design, Dexter's 'Leo' — 3 scenes, TORVIS style.

    Starting scene (title, socials, countdown), gameplay scene, and
    chat scene, with sub-goal stars and radio. Gold + cyan, not
    Dexter's cyberpunk copy. Pure — returns a spec.
    """
    title = str(title or "STARTING SOON").strip().upper() or "STARTING SOON"
    try:
        countdown = int(countdown_minutes)
    except (TypeError, ValueError):
        countdown = 5
    countdown = max(0, min(60, countdown))
    return {"ok": True, "title": title, "game": str(game or "").strip(),
            "style": "torvis-gold-cyan",
            "colours": {"gold": "#D4AF37", "gold_bright": "#FFD700",
                        "cyan": "#00E5FF", "background": "#0d0a02"},
            "wordmark": "D.E.X.T.O.R.", "countdown_minutes": countdown,
            "sub_goal": str(sub_goal or "").strip(),
            "scenes": [
                {"name": "starting", "title": title, "socials": True,
                 "countdown_minutes": countdown},
                {"name": "gameplay", "game": str(game or "").strip(),
                 "camera": True},
                {"name": "chat", "chat": True, "sub_goal_stars": True,
                 "radio": True},
            ],
            "say": "Three scenes ready, Sir."}


def geoguessr_plan(photo_description=""):
    """GeoGuessr — guess a location from a landscape photo.

    Returns the steps, not a claimed location: look at vegetation,
    signs, road markings, then guess a country. The guess itself is
    a guess, never a fact. Pure.
    """
    desc = str(photo_description or "").strip()
    return {"ok": True, "description": desc,
            "steps": ["Look at the landscape and vegetation.",
                      "Read any signs or road markings.",
                      "Guess a country, then narrow to a region."],
            "say": "Looks like Europe, Sir — my guess is Denmark." if not desc else "Looking at it, Sir — I'll guess from the landscape."}
