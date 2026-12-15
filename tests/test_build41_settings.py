"""BUILD 41 (addition) tests — Settings actually save + Add Brain.

Faizan (2026-12-05): changed the main brain (provider / base URL /
model / API key) in Settings, restarted, and the OLD settings came
back — and there were no per-brain lines for multiple brains.

Covers: the rotation key merge-back on save (blanked keys keep the
saved key; a typed key replaces it); the round-trip of Faizan's
exact main-brain values (provider openrouter, base
https://openrouter.ai/api/v1, model
nvidia/nemotron-3-ultra-550b-a55b:free) through native_save_settings
+ load_config; the Fallback Base URL save/load; the Add Brain row
serialization (rows -> rotation_text lines, blank rows skipped)
and the HUD pieces (button, rows container, row JS, delayed close);
the save message echoes the saved model + brain count; the BUILD
41 marker (mini title + Settings list top).

Run:  python3 -m unittest discover -s tests -v
No network, no windows, no real Win32/.NET calls.
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jarvis  # noqa: F401  (importing jarvis must keep working)
import jarvis_build31 as b31
import jarvis_build41 as b41

ROOT = Path(__file__).resolve().parent.parent
HUD = (ROOT / "jarvis-hud.html").read_text(encoding="utf-8")
MINI = (ROOT / "dextor-mini.html").read_text(encoding="utf-8")

FAIZAN_MAIN = {
    "provider": "openrouter",
    "base_url": "https://openrouter.ai/api/v1",
    "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
    "api_key": "sk-or-test-new",
}
FAIZAN_ROT_SAVED = [
    {"provider": "openrouter", "base_url": "https://openrouter.ai/api/v1",
     "model": "nvidia/nemotron-3.5-lightning:free", "api_key": "sk-or-saved-1"},
    {"provider": "openai",
     "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
     "model": "gemini-3.5-flash-lite", "api_key": "sk-gem-saved-2"},
]


class _FakeSpeaker:
    def say(self, text):
        pass


class _Hud:
    def log(self, line):
        pass


class _TempAppdata(unittest.TestCase):
    """Temp APPDATA per test, restored afterwards (jarvis resolves
    the config dir at call time from the env)."""

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self._old_appdata = os.environ.get("APPDATA")
        os.environ["APPDATA"] = self._td.name

    def tearDown(self):
        if self._old_appdata is None:
            os.environ.pop("APPDATA", None)
        else:
            os.environ["APPDATA"] = self._old_appdata
        self._td.cleanup()

    def _api(self, config):
        app = object.__new__(jarvis.JarvisApp)
        app.speaker = _FakeSpeaker()
        app.hud = _Hud()
        app.config = dict(config)
        app._agent = None
        app._agent_snap = None
        return jarvis.JsApi(app)

    def _base_config(self):
        return {
            "provider": "openai", "api_key": "mistral-old-key",
            "base_url": "https://api.mistral.ai/v1",
            "model": "mistral-medium-latest",
            "fallback": {"enabled": True, "provider": "openai",
                         "api_key": "gemini-old-key",
                         "model": "gemini-3.5-flash-lite",
                         "base_url": "https://generativelanguage."
                                     "googleapis.com/v1beta/openai/"},
            "rotation_models": [dict(s) for s in FAIZAN_ROT_SAVED],
        }


class TestMergeRotationKeys(unittest.TestCase):
    def test_blank_key_keeps_saved_key(self):
        new = [{"provider": "openrouter",
                "base_url": "https://openrouter.ai/api/v1",
                "model": "nvidia/nemotron-3.5-lightning:free",
                "api_key": ""}]
        out = b41.merge_rotation_keys(new, FAIZAN_ROT_SAVED)
        self.assertEqual(out[0]["api_key"], "sk-or-saved-1")

    def test_typed_key_replaces_saved_key(self):
        new = [{"provider": "openrouter",
                "base_url": "https://openrouter.ai/api/v1",
                "model": "nvidia/nemotron-3.5-lightning:free",
                "api_key": "sk-or-typed-new"}]
        out = b41.merge_rotation_keys(new, FAIZAN_ROT_SAVED)
        self.assertEqual(out[0]["api_key"], "sk-or-typed-new")

    def test_new_brain_without_saved_match_keeps_blank_key(self):
        new = [{"provider": "openrouter",
                "base_url": "https://openrouter.ai/api/v1",
                "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
                "api_key": ""}]
        out = b41.merge_rotation_keys(new, FAIZAN_ROT_SAVED)
        self.assertEqual(out[0]["api_key"], "")

    def test_provider_match_is_case_insensitive(self):
        new = [{"provider": "OpenRouter",
                "base_url": "https://openrouter.ai/api/v1",
                "model": "nvidia/nemotron-3.5-lightning:free",
                "api_key": ""}]
        out = b41.merge_rotation_keys(new, FAIZAN_ROT_SAVED)
        self.assertEqual(out[0]["api_key"], "sk-or-saved-1")

    def test_blank_provider_matches_openai_default(self):
        new = [{"provider": "",
                "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
                "model": "gemini-3.5-flash-lite", "api_key": ""}]
        out = b41.merge_rotation_keys(new, FAIZAN_ROT_SAVED)
        self.assertEqual(out[0]["provider"], "openai")
        self.assertEqual(out[0]["api_key"], "sk-gem-saved-2")

    def test_different_model_does_not_inherit_key(self):
        new = [{"provider": "openrouter",
                "base_url": "https://openrouter.ai/api/v1",
                "model": "some/other-model", "api_key": ""}]
        out = b41.merge_rotation_keys(new, FAIZAN_ROT_SAVED)
        self.assertEqual(out[0]["api_key"], "")

    def test_bad_input_gives_empty_list(self):
        self.assertEqual(b41.merge_rotation_keys(None, None), [])
        self.assertEqual(b41.merge_rotation_keys("nope", "nope"), [])
        self.assertEqual(b41.merge_rotation_keys([None, "x"], None), [])


class TestSettingsRoundTrip(_TempAppdata):
    def _save_faizans_main_brain(self, api, rotation_text):
        payload = dict(FAIZAN_MAIN)
        payload.update({
            "fallback_provider": "openai",
            "fallback_base_url": "https://generativelanguage."
                                 "googleapis.com/v1beta/openai/",
            "fallback_model": "gemini-3.5-flash-lite",
            "fallback_api_key": "",
            "rotation_text": rotation_text,
        })
        return api.native_save_settings(json.dumps(payload))

    def test_faizans_main_brain_survives_save_and_restart(self):
        # Seed the on-disk config with the OLD values, as load_config
        # would read them on a real start.
        jarvis.save_config(self._base_config())
        api = self._api(jarvis.load_config())
        # Open Settings: keys are blanked on load (never shown back).
        s = api.native_get_settings()
        self.assertNotIn("sk-or-saved-1", json.dumps(s))
        self.assertNotIn("mistral-old-key", json.dumps(s))
        # User edits ONLY the main brain; the rotation textarea is
        # left exactly as loaded (blanked keys).
        msg = self._save_faizans_main_brain(api, s["rotation_text"])
        self.assertIn("Settings saved", msg)
        # Restart: load_config from disk.
        cfg = jarvis.load_config()
        self.assertEqual(cfg.get("provider"), FAIZAN_MAIN["provider"])
        self.assertEqual(cfg.get("base_url"), FAIZAN_MAIN["base_url"])
        self.assertEqual(cfg.get("model"), FAIZAN_MAIN["model"])
        self.assertEqual(cfg.get("api_key"), FAIZAN_MAIN["api_key"])

    def test_rotation_keys_survive_a_plain_save(self):
        jarvis.save_config(self._base_config())
        api = self._api(jarvis.load_config())
        s = api.native_get_settings()
        self._save_faizans_main_brain(api, s["rotation_text"])
        cfg = jarvis.load_config()
        kept = {m["model"]: m["api_key"]
                for m in cfg.get("rotation_models") or []}
        self.assertEqual(kept.get("nvidia/nemotron-3.5-lightning:free"),
                         "sk-or-saved-1")
        self.assertEqual(kept.get("gemini-3.5-flash-lite"), "sk-gem-saved-2")

    def test_rotation_key_replaced_when_typed(self):
        jarvis.save_config(self._base_config())
        api = self._api(jarvis.load_config())
        s = api.native_get_settings()
        text = s["rotation_text"].replace(
            "nvidia/nemotron-3.5-lightning:free | ",
            "nvidia/nemotron-3.5-lightning:free | sk-or-typed-new")
        self._save_faizans_main_brain(api, text)
        cfg = jarvis.load_config()
        kept = {m["model"]: m["api_key"]
                for m in cfg.get("rotation_models") or []}
        self.assertEqual(kept.get("nvidia/nemotron-3.5-lightning:free"),
                         "sk-or-typed-new")

    def test_fallback_base_url_saves_and_loads(self):
        jarvis.save_config(self._base_config())
        api = self._api(jarvis.load_config())
        s = api.native_get_settings()
        self.assertEqual(
            s["fallback_base_url"],
            "https://generativelanguage.googleapis.com/v1beta/openai/")
        msg = self._save_faizans_main_brain(api, s["rotation_text"])
        self.assertIn("Settings saved", msg)
        cfg = jarvis.load_config()
        self.assertEqual(
            (cfg.get("fallback") or {}).get("base_url"),
            "https://generativelanguage.googleapis.com/v1beta/openai/")

    def test_fallback_base_url_can_change(self):
        jarvis.save_config(self._base_config())
        api = self._api(jarvis.load_config())
        payload = dict(FAIZAN_MAIN)
        payload.update({
            "fallback_provider": "openai",
            "fallback_base_url": "https://api.openrouter.ai/v1",
            "fallback_model": "nvidia/nemotron-3-ultra-550b-a55b:free",
            "fallback_api_key": "sk-or-fb-new",
            "rotation_text": "",
        })
        msg = api.native_save_settings(json.dumps(payload))
        self.assertIn("Settings saved", msg)
        cfg = jarvis.load_config()
        self.assertEqual((cfg.get("fallback") or {}).get("base_url"),
                         "https://api.openrouter.ai/v1")

    def test_save_message_echoes_saved_model_and_brain_count(self):
        jarvis.save_config(self._base_config())
        api = self._api(jarvis.load_config())
        s = api.native_get_settings()
        msg = self._save_faizans_main_brain(api, s["rotation_text"])
        self.assertIn("Settings saved", msg)
        self.assertIn("nvidia/nemotron-3-ultra-550b-a55b:free", msg)
        self.assertIn("openrouter", msg)
        self.assertIn("2 fallback brain", msg)

    def test_rotation_models_list_branch_also_merges_keys(self):
        jarvis.save_config(self._base_config())
        api = self._api(jarvis.load_config())
        payload = dict(FAIZAN_MAIN)
        payload["rotation_models"] = [
            {"provider": "openrouter",
             "base_url": "https://openrouter.ai/api/v1",
             "model": "nvidia/nemotron-3.5-lightning:free",
             "api_key": ""}]
        msg = api.native_save_settings(json.dumps(payload))
        self.assertIn("Settings saved", msg)
        cfg = jarvis.load_config()
        self.assertEqual(len(cfg.get("rotation_models") or []), 1)
        self.assertEqual(cfg["rotation_models"][0]["api_key"],
                         "sk-or-saved-1")


class TestAddBrainRows(unittest.TestCase):
    """The Add Brain rows serialize to the same line format the
    textarea already used (provider | base_url | model | api_key),
    so b31 parses them back identically; blank rows are skipped."""

    def test_rows_serialize_to_rotation_lines(self):
        rows = [
            {"provider": "openrouter",
             "base_url": "https://openrouter.ai/api/v1",
             "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
             "api_key": "sk-or-x"},
            {"provider": "openai",
             "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
             "model": "gemini-3.5-flash-lite", "api_key": ""},
        ]
        text = b31.format_rotation_text(rows)
        self.assertEqual(text.splitlines(), [
            "openrouter | https://openrouter.ai/api/v1 | "
            "nvidia/nemotron-3-ultra-550b-a55b:free | sk-or-x",
            "openai | https://generativelanguage.googleapis.com/v1beta/openai/ | "
            "gemini-3.5-flash-lite | ",
        ])
        self.assertEqual(b31.parse_rotation_text(text), [
            {"provider": "openrouter",
             "base_url": "https://openrouter.ai/api/v1",
             "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
             "api_key": "sk-or-x"},
            {"provider": "openai",
             "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
             "model": "gemini-3.5-flash-lite", "api_key": ""},
        ])

    def test_blank_rows_are_skipped_before_serializing(self):
        # The HUD skips a row whose provider AND model are both
        # blank (collectBrainRows); the same rule here.
        rows = [
            {"provider": "", "base_url": "", "model": "", "api_key": ""},
            {"provider": "openrouter",
             "base_url": "https://openrouter.ai/api/v1",
             "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
             "api_key": ""},
        ]
        kept = [r for r in rows
                if (r.get("provider") or "").strip()
                or (r.get("model") or "").strip()]
        self.assertEqual(len(kept), 1)
        self.assertEqual(b31.format_rotation_text(kept).splitlines(),
                         ["openrouter | https://openrouter.ai/api/v1 | "
                          "nvidia/nemotron-3-ultra-550b-a55b:free | "])


class TestAddBrainHud(unittest.TestCase):
    def test_add_brain_button_and_rows_container_exist(self):
        self.assertIn('id="addBrainBtn"', HUD)
        self.assertIn("ADD BRAIN", HUD)
        self.assertIn('id="brainRows"', HUD)

    def test_brain_row_js_present(self):
        for name in ("brainRowEl", "collectBrainRows",
                     "brainRowsToText", "syncRotationTextarea",
                     "renderBrainRows", "parseRotationTextToRows"):
            self.assertIn(name, HUD, name)
        # Blank rows are skipped in the JS collector.
        self.assertIn("if (!spec.provider && !spec.model) return;", HUD)
        # A new row is prefilled with provider openai, nothing else.
        self.assertIn('provider: "openai", base_url: "", model: "", api_key: ""',
                      HUD)

    def test_fallback_base_url_field_and_payload(self):
        self.assertIn('id="setFbBaseUrl"', HUD)
        self.assertIn("fallback_base_url", HUD)
        self.assertIn('fallback_base_url: $("setFbBaseUrl").value', HUD)

    def test_rows_render_on_load(self):
        self.assertIn("renderBrainRows(s.rotation_models)", HUD)
        self.assertIn("parseRotationTextToRows(s.rotation_text", HUD)

    def test_save_shows_message_before_closing(self):
        # Delayed close (~1.5 s) so the saved message is visible;
        # Cancel/Back still close at once (no delay on that path).
        # The message itself comes from Python (native_save_settings
        # echoes the saved model) and is shown in setStatus.
        self.assertIn("setTimeout(() => { if ($(\"settingsPanel\")"
                      ".classList.contains(\"open\")) closeSettingsPanel(); }, 1500)",
                      HUD)
        self.assertIn("$(\"setStatus\").textContent = msg;", HUD)


class TestBuild41MarkerSettings(unittest.TestCase):
    def test_mini_title_says_build41(self):
        # BUILD 48 supersedes the BUILD 47 marker: the mini title
        # now reads BUILD 48.
        self.assertIn('<span class="build-tag">BUILD 50</span>', MINI)
        self.assertNotIn('<span class="build-tag">BUILD 47</span>', MINI)
        self.assertNotIn('<span class="build-tag">BUILD 46</span>', MINI)

    def test_settings_list_tops_at_build41(self):
        # BUILD 48 tops the list now; 47/46 still sit above 45/44/43/42/41/40/39/38.
        self.assertIn("BUILD 48", HUD)
        self.assertLess(HUD.index("BUILD 50"), HUD.index("BUILD 49"))
        self.assertLess(HUD.index("BUILD 49"), HUD.index("BUILD 48"))
        self.assertLess(HUD.index("BUILD 48"), HUD.index("BUILD 47"))
        self.assertIn("BUILD 47", HUD)
        self.assertLess(HUD.index("BUILD 47"), HUD.index("BUILD 46"))
        self.assertIn("BUILD 46", HUD)
        self.assertLess(HUD.index("BUILD 46"), HUD.index("BUILD 45"))
        self.assertIn("BUILD 45", HUD)
        self.assertLess(HUD.index("BUILD 45"), HUD.index("BUILD 44"))
        self.assertIn("BUILD 44", HUD)
        self.assertLess(HUD.index("BUILD 44"), HUD.index("BUILD 43"))
        self.assertIn("BUILD 43", HUD)
        self.assertLess(HUD.index("BUILD 43"), HUD.index("BUILD 42"))
        self.assertIn("BUILD 42", HUD)
        self.assertLess(HUD.index("BUILD 42"), HUD.index("BUILD 41"))
        self.assertIn("BUILD 41", HUD)
        self.assertLess(HUD.index("BUILD 41"), HUD.index("BUILD 40"))
        self.assertLess(HUD.index("BUILD 40"), HUD.index("BUILD 39"))
        self.assertLess(HUD.index("BUILD 39"), HUD.index("BUILD 38"))

    def test_build41_marker_text(self):
        self.assertIn("BUILD 41", b41.BUILD41_MARKER)
        self.assertIn("BUILD 41", (ROOT / "README.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
