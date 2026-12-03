"""BUILD 35 — DEXTOR SPEAKS IN FAIZAN'S ELEVENLABS VOICE.

Faizan picked a voice for Dextor and gave its ElevenLabs voice
ID (ZoiZ8fuDWInAcwPXaVeq); the Muse catalog Voice 1 he picked
earlier is Muse-only and cannot be copied into Dextor (no audio
or ID for it exists outside Muse). His OWN ElevenLabs voice can:
Dextor calls the ElevenLabs text-to-speech API with his voice
ID + his API key, gets the audio back, and plays it instead of
the Windows neural voice.

The API key lives ONLY on his PC, in %APPDATA%\\NovaAgent\\
config.json as "elevenlabs_api_key" (or in the Dextor Settings
ElevenLabs key field) — never in chat, never in the code or the
repo (the repo is public). The voice ID is his own voice, so it
is safe to keep in the code as the default; config
"elevenlabs_voice_id" overrides it. Only the Text-to-Speech
permission is needed on the key (Faizan, 2026-12-03: do NOT give
it access to everything).

Flow: the text box / HUD speak() first asks Python
(native_speak_elevenlabs) for an ElevenLabs audio data URI. If
one comes back, the page plays it with `new Audio(uri)` and the
cat's mouth flaps via speaking_started/ended, exactly like the
Windows voice. If there is no key, or the API call fails, the
page falls back to speechSynthesis (the Windows voice) — Dextor
never goes silent because ElevenLabs is down.

Pure-logic module: no imports with side effects, no windows.
The HTTP call uses urllib (stdlib) — the same client backend.py
already uses — so no new dependency for the exe.
"""

import base64
import json
import urllib.error
import urllib.request

BUILD35_MARKER = ("BUILD 35 — ELEVENLABS VOICE: Dextor speaks in "
                  "Faizan's ElevenLabs voice "
                  "(ZoiZ8fuDWInAcwPXaVeq) when his API key is set")

# Faizan's own ElevenLabs voice (his voice ID, given 2026-12-03).
ELEVENLABS_VOICE_ID = "ZoiZ8fuDWInAcwPXaVeq"
# Multilingual model: best quality for a cloned voice, and it
# speaks his English / Roman Urdu / Urdu mix.
ELEVENLABS_MODEL_ID = "eleven_multilingual_v2"
ELEVENLABS_TTS_URL = ("https://api.elevenlabs.io/v1/text-to-speech/"
                      "{voice_id}")
# The API call is one short reply (1–3 sentences); 30s is ample
# and keeps a stuck call from hanging the chat.
ELEVENLABS_TIMEOUT_SECONDS = 30


def elevenlabs_tts_url(voice_id):
    """The text-to-speech endpoint for one voice."""
    return ELEVENLABS_TTS_URL.format(voice_id=str(voice_id).strip())


def elevenlabs_tts_headers(api_key):
    """Auth + audio response headers for the TTS call."""
    return {
        "Accept": "audio/mpeg",
        "Content-Type": "application/json",
        "xi-api-key": str(api_key).strip(),
    }


def elevenlabs_tts_payload(text):
    """The JSON body: the reply text, the model, and a steady
    natural voice setting (stability 0.5, similarity 0.75)."""
    return {
        "text": str(text),
        "model_id": ELEVENLABS_MODEL_ID,
        "voice_settings": {
            "stability": 0.5,
            "similarity_boost": 0.75,
            "style": 0.0,
            "use_speaker_boost": True,
        },
    }


def fetch_elevenlabs_audio(api_key, voice_id, text, urlopen=None):
    """Call ElevenLabs TTS and return the MP3 audio bytes, or
    None when anything fails (no key, bad key, bad voice, no
    network, non-audio reply). Never raises — the caller falls
    back to the Windows voice, so Dextor never goes silent.
    `urlopen` is injectable for tests."""
    if not str(api_key or "").strip():
        return None
    if not str(text or "").strip():
        return None
    opener = urlopen or urllib.request.urlopen
    req = urllib.request.Request(
        elevenlabs_tts_url(voice_id),
        data=json.dumps(elevenlabs_tts_payload(text)).encode("utf-8"),
        headers=elevenlabs_tts_headers(api_key),
        method="POST",
    )
    try:
        with opener(req, timeout=ELEVENLABS_TIMEOUT_SECONDS) as resp:
            ctype = ""
            try:
                ctype = str(resp.headers.get("Content-Type") or "")
            except Exception:  # noqa: BLE001 — headers are best-effort
                pass
            if "audio" not in ctype.lower() and ctype:
                return None
            data = resp.read()
    except Exception:  # noqa: BLE001 — any failure means fallback
        return None
    if not data:
        return None
    return data


def audio_data_uri(mp3_bytes):
    """An MP3 as a data URI the page can play with `new Audio()`."""
    return ("data:audio/mpeg;base64,"
            + base64.b64encode(bytes(mp3_bytes)).decode("ascii"))
