"""BUILD 35 tests — Dextor speaks in Faizan's ElevenLabs voice.

Run:  python3 -m unittest discover -s tests -v
Covers: the b35 marker + voice ID + TTS URL/headers/payload,
fetch_elevenlabs_audio (mocked HTTP: success, HTTP error, no
key, empty text, non-audio reply), the audio data URI, the
native_speak_elevenlabs bridge in jarvis.py, the Settings
ElevenLabs key/voice fields, the mini + HUD speak paths trying
ElevenLabs first with a Windows-voice fallback, and
jarvis_build35.py in the build lists. No network, no windows.
"""
import io
import json
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jarvis
import jarvis_build35 as b35

ROOT = Path(__file__).resolve().parent.parent
JARVIS_SRC = (ROOT / "jarvis.py").read_text(encoding="utf-8")
MINI = (ROOT / "dextor-mini.html").read_text(encoding="utf-8")
HUD = (ROOT / "jarvis-hud.html").read_text(encoding="utf-8")


class FakeResp:
    """A minimal urllib response for the mocked ElevenLabs call."""
    def __init__(self, data, ctype="audio/mpeg"):
        self._data = data
        self.headers = {"Content-Type": ctype}

    def read(self):
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class TestMarkerAndConfig(unittest.TestCase):
    def test_marker(self):
        self.assertIn("BUILD 35", b35.BUILD35_MARKER)
        self.assertIn("ELEVENLABS", b35.BUILD35_MARKER)

    def test_voice_id(self):
        self.assertEqual(b35.ELEVENLABS_VOICE_ID,
                         "ZoiZ8fuDWInAcwPXaVeq")

    def test_url(self):
        url = b35.elevenlabs_tts_url(b35.ELEVENLABS_VOICE_ID)
        self.assertTrue(url.startswith(
            "https://api.elevenlabs.io/v1/text-to-speech/"))
        self.assertIn(b35.ELEVENLABS_VOICE_ID, url)

    def test_headers(self):
        h = b35.elevenlabs_tts_headers("sk_test")
        self.assertEqual(h["xi-api-key"], "sk_test")
        self.assertEqual(h["Accept"], "audio/mpeg")
        self.assertEqual(h["Content-Type"], "application/json")

    def test_payload(self):
        p = b35.elevenlabs_tts_payload("Hello, Sir.")
        self.assertEqual(p["text"], "Hello, Sir.")
        self.assertEqual(p["model_id"], b35.ELEVENLABS_MODEL_ID)
        self.assertIn("voice_settings", p)

    def test_data_uri(self):
        uri = b35.audio_data_uri(b"\x00\x01\x02")
        self.assertTrue(uri.startswith("data:audio/mpeg;base64,"))
        self.assertIn("AAEC", uri)


class TestFetch(unittest.TestCase):
    def test_success_returns_bytes(self):
        def fake_open(req, timeout=None):
            self.assertIn(b35.ELEVENLABS_VOICE_ID, req.full_url)
            self.assertEqual(req.get_header("Xi-api-key"), "sk_test")
            body = json.loads(req.data.decode("utf-8"))
            self.assertEqual(body["text"], "Hi")
            return FakeResp(b"MP3BYTES")
        self.assertEqual(
            b35.fetch_elevenlabs_audio("sk_test",
                                       b35.ELEVENLABS_VOICE_ID,
                                       "Hi", urlopen=fake_open),
            b"MP3BYTES")

    def test_no_key_returns_none(self):
        self.assertIsNone(b35.fetch_elevenlabs_audio(
            "", b35.ELEVENLABS_VOICE_ID, "Hi",
            urlopen=lambda *a, **k: FakeResp(b"x")))

    def test_empty_text_returns_none(self):
        self.assertIsNone(b35.fetch_elevenlabs_audio(
            "sk_test", b35.ELEVENLABS_VOICE_ID, "   ",
            urlopen=lambda *a, **k: FakeResp(b"x")))

    def test_http_error_returns_none(self):
        def raising(req, timeout=None):
            raise urllib.error.HTTPError(req.full_url, 401, "bad key",
                                         {}, io.BytesIO(b"{}"))
        self.assertIsNone(b35.fetch_elevenlabs_audio(
            "sk_bad", b35.ELEVENLABS_VOICE_ID, "Hi", urlopen=raising))

    def test_non_audio_reply_returns_none(self):
        self.assertIsNone(b35.fetch_elevenlabs_audio(
            "sk_test", b35.ELEVENLABS_VOICE_ID, "Hi",
            urlopen=lambda *a, **k: FakeResp(
                b'{"detail":"error"}', "application/json")))


class TestJarvisWiring(unittest.TestCase):
    def test_imports_b35(self):
        self.assertIn("import jarvis_build35 as b35", JARVIS_SRC)

    def test_native_speak_elevenlabs(self):
        self.assertIn("def native_speak_elevenlabs(self, text)",
                      JARVIS_SRC)
        self.assertIn('cfg.get("elevenlabs_api_key")', JARVIS_SRC)
        self.assertIn("b35.fetch_elevenlabs_audio", JARVIS_SRC)
        self.assertIn("b35.audio_data_uri", JARVIS_SRC)

    def test_settings_save_and_status(self):
        self.assertIn('data.get("elevenlabs_api_key")', JARVIS_SRC)
        self.assertIn('cfg["elevenlabs_api_key"]', JARVIS_SRC)
        # Status shows only whether a key is saved (a bool) —
        # the key itself is never shown back.
        self.assertIn(
            '"elevenlabs_api_key_saved": bool('
            '\n                self._app.config.get("elevenlabs_api_key"))',
            JARVIS_SRC)
        self.assertIn('"elevenlabs_voice_id"', JARVIS_SRC)


class TestMiniSpeaksElevenlabsFirst(unittest.TestCase):
    def test_mini_tries_elevenlabs_then_falls_back(self):
        self.assertIn("native_speak_elevenlabs", MINI)
        self.assertIn("speakElevenlabs", MINI)
        self.assertIn("new Audio(uri)", MINI)
        self.assertIn("speechSynthesis.speak(u)", MINI)
        # Lip-sync still fires for the ElevenLabs audio.
        self.assertIn("speaking_started", MINI)
        self.assertIn("speaking_ended", MINI)


class TestHudSpeaksElevenlabsFirst(unittest.TestCase):
    def test_settings_fields(self):
        self.assertIn('id="elevenlabsApiKey"', HUD)
        self.assertIn('id="elevenlabsVoiceId"', HUD)
        self.assertIn("elevenlabs_api_key:", HUD)
        self.assertIn("elevenlabs_voice_id:", HUD)

    def test_speak_reply_tries_elevenlabs_first(self):
        self.assertIn("speakElevenlabsReply", HUD)
        self.assertIn("native_speak_elevenlabs", HUD)
        self.assertIn("new Audio(uri)", HUD)
        # The old fallbacks are still there.
        self.assertIn("native_speak_fallback", HUD)
        self.assertIn("speechSynthesis.speak(u)", HUD)


class TestBuildLists(unittest.TestCase):
    def test_build35_in_build_lists(self):
        for fname in ("appveyor.yml", "build.bat"):
            text = (ROOT / fname).read_text(encoding="utf-8")
            self.assertIn('jarvis_build35.py;.', text, fname)
            self.assertIn("--hidden-import jarvis_build35", text, fname)


if __name__ == "__main__":
    unittest.main()
