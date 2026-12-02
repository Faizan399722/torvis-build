"""BUILD 31 tests — multi-fallback model rotation.

Run:  python3 -m unittest discover -s tests -v
Covers: parsing/formatting the Settings "Fallback brains" textarea
(one brain per line: provider | base_url | model | api_key),
dedupe + round-robin (ModelRotator), building the rotation list
(main first, then Settings brains, then the single fallback), and
the Agent walking the chain when a brain fails or its quota
finishes — silently, like BUILD 20 — plus the plain messages when
every brain fails. No network, no real keys (placeholders only).
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import backend as nova
import jarvis
import jarvis_build31 as b31

ROOT = Path(__file__).resolve().parent.parent

GEMINI = "https://generativelanguage.googleapis.com/v1beta/openai/"
GROQ = "https://api.groq.com/openai/v1"


def make_agent(rotation_models=None, fallback_enabled=True,
               fallback_provider="openai"):
    return nova.Agent({
        "provider": "openai", "api_key": "key-main", "model": "model-a",
        "base_url": "https://a.test/v1",
        "rotation_models": rotation_models if rotation_models is not None else [
            {"provider": "openai", "api_key": "key-1",
             "model": "model-b", "base_url": "https://b.test/v1"},
            {"provider": "openai", "api_key": "key-2",
             "model": "model-c", "base_url": "https://c.test/v1"},
        ],
        "fallback": {"enabled": fallback_enabled,
                     "provider": fallback_provider,
                     "api_key": "key-fb", "model": "model-fb",
                     "base_url": "https://fb.test/v1"}})


class TestParseRotationLine(unittest.TestCase):
    def test_full_line(self):
        spec = b31.parse_rotation_line(
            "openai | https://b.test/v1 | model-b | key-1")
        self.assertEqual(spec, {"provider": "openai",
                                "base_url": "https://b.test/v1",
                                "model": "model-b", "api_key": "key-1"})

    def test_blank_key_ok(self):
        spec = b31.parse_rotation_line(
            "openai | https://b.test/v1 | model-b | ")
        self.assertEqual(spec["api_key"], "")

    def test_missing_key_ok(self):
        spec = b31.parse_rotation_line(
            "openai | https://b.test/v1 | model-b")
        self.assertEqual(spec["api_key"], "")

    def test_blank_provider_defaults_to_openai(self):
        spec = b31.parse_rotation_line(" | https://b.test/v1 | model-b | ")
        self.assertEqual(spec["provider"], "openai")

    def test_comment_and_blank_are_none(self):
        self.assertIsNone(b31.parse_rotation_line("# a comment"))
        self.assertIsNone(b31.parse_rotation_line("   # indented"))
        self.assertIsNone(b31.parse_rotation_line(""))
        self.assertIsNone(b31.parse_rotation_line("   "))

    def test_malformed_is_none(self):
        self.assertIsNone(b31.parse_rotation_line("openai | model-b"))
        self.assertIsNone(b31.parse_rotation_line("only-one-part"))
        self.assertIsNone(b31.parse_rotation_line(
            "openai |  | model-b | key-1"))  # empty base_url
        self.assertIsNone(b31.parse_rotation_line(
            "openai | https://b.test/v1 |  | key-1"))  # empty model

    def test_non_string_is_none(self):
        self.assertIsNone(b31.parse_rotation_line(None))
        self.assertIsNone(b31.parse_rotation_line(42))

    def test_whitespace_stripped(self):
        spec = b31.parse_rotation_line(
            "  openai  |  https://b.test/v1  |  model-b  |  key-1  ")
        self.assertEqual(spec["model"], "model-b")
        self.assertEqual(spec["api_key"], "key-1")


class TestParseRotationText(unittest.TestCase):
    def test_multi_line_skips_bad_lines_preserves_order(self):
        specs = b31.parse_rotation_text(
            "openai | https://b.test/v1 | model-b | key-1\n"
            "# comment\n"
            "\n"
            "garbage line\n"
            "openai | https://c.test/v1 | model-c | \n")
        self.assertEqual([s["model"] for s in specs],
                         ["model-b", "model-c"])
        self.assertEqual(specs[1]["api_key"], "")

    def test_non_string_is_empty(self):
        self.assertEqual(b31.parse_rotation_text(None), [])
        self.assertEqual(b31.parse_rotation_text(42), [])


class TestFormatRotationText(unittest.TestCase):
    def test_round_trip(self):
        specs = [
            {"provider": "openai", "base_url": "https://b.test/v1",
             "model": "model-b", "api_key": "key-1"},
            {"provider": "openai", "base_url": "https://c.test/v1",
             "model": "model-c", "api_key": ""},
        ]
        self.assertEqual(b31.parse_rotation_text(
            b31.format_rotation_text(specs)), specs)

    def test_blank_key_formats_empty(self):
        text = b31.format_rotation_text(
            [{"provider": "openai", "base_url": "https://b.test/v1",
              "model": "model-b", "api_key": ""}])
        self.assertTrue(text.endswith("| "))
        self.assertNotIn("key", text)


class TestDedupeSpecs(unittest.TestCase):
    def test_first_wins_order_preserved(self):
        a = {"provider": "openai", "base_url": "https://a.test/v1",
             "model": "model-a", "api_key": "key-main"}
        b = {"provider": "openai", "base_url": "https://b.test/v1",
             "model": "model-b", "api_key": "key-1"}
        out = b31.dedupe_specs([a, b, dict(a, api_key="other-key"), b])
        self.assertEqual(out, [a, b])

    def test_blank_provider_matches_openai(self):
        a = {"provider": "", "base_url": "https://a.test/v1",
             "model": "model-a", "api_key": ""}
        b = {"provider": "openai", "base_url": "https://a.test/v1",
             "model": "model-a", "api_key": "key-1"}
        self.assertEqual(len(b31.dedupe_specs([a, b])), 1)

    def test_spec_key_ignores_provider_case(self):
        self.assertEqual(
            b31.spec_key({"provider": "OpenAI", "base_url": "https://x/v1",
                          "model": "m"}),
            b31.spec_key({"provider": "openai", "base_url": "https://x/v1",
                          "model": "m"}))


class TestModelRotator(unittest.TestCase):
    def test_try_order_starts_at_pointer_and_wraps(self):
        r = b31.ModelRotator([{"model": "a"}, {"model": "b"}, {"model": "c"}])
        self.assertEqual([s["model"] for s in r.try_order()], ["a", "b", "c"])
        r.advance_after_success({"model": "a"})
        self.assertEqual([s["model"] for s in r.try_order()], ["b", "c", "a"])
        self.assertEqual(r.current()["model"], "b")

    def test_advance_wraps_around(self):
        r = b31.ModelRotator([{"model": "a"}, {"model": "b"}])
        r.advance_after_success({"model": "b"})
        self.assertEqual(r.current()["model"], "a")
        r.advance_after_success({"model": "a"})
        self.assertEqual(r.current()["model"], "b")

    def test_advance_unknown_spec_leaves_pointer(self):
        r = b31.ModelRotator([{"model": "a"}, {"model": "b"}])
        r.advance_after_success({"model": "zzz"})
        self.assertEqual(r.current()["model"], "a")
        r.advance_after_success(None)
        self.assertEqual(r.current()["model"], "a")

    def test_round_robin_over_questions(self):
        r = b31.ModelRotator([{"model": "a"}, {"model": "b"}, {"model": "c"}])
        starts = []
        for _ in range(5):
            starts.append(r.current()["model"])
            r.advance_after_success(r.current())
        self.assertEqual(starts, ["a", "b", "c", "a", "b"])

    def test_empty_list(self):
        r = b31.ModelRotator([])
        self.assertIsNone(r.current())
        self.assertEqual(r.try_order(), [])
        r.advance_after_success({"model": "a"})  # must not raise


class TestBuildRotationSpecs(unittest.TestCase):
    def test_primary_extras_fallback_in_order(self):
        primary = {"provider": "openai", "api_key": "k",
                   "model": "model-a", "base_url": "https://a.test/v1"}
        fallback = {"enabled": True, "provider": "openai", "api_key": "k",
                    "model": "model-fb", "base_url": "https://fb.test/v1"}
        extras = [{"provider": "openai", "api_key": "key-1",
                   "model": "model-b", "base_url": "https://b.test/v1"}]
        out = b31.build_rotation_specs(primary, fallback, extras)
        self.assertEqual([s["model"] for s in out],
                         ["model-a", "model-b", "model-fb"])

    def test_fallback_disabled_not_included(self):
        primary = {"provider": "openai", "api_key": "k",
                   "model": "model-a", "base_url": "https://a.test/v1"}
        fallback = {"enabled": False, "provider": "openai", "api_key": "k",
                    "model": "model-fb", "base_url": "https://fb.test/v1"}
        out = b31.build_rotation_specs(primary, fallback, [])
        self.assertEqual([s["model"] for s in out], ["model-a"])

    def test_extra_duplicating_primary_dropped(self):
        primary = {"provider": "openai", "api_key": "k",
                   "model": "model-a", "base_url": "https://a.test/v1"}
        fallback = {"enabled": True, "provider": "openai", "api_key": "k",
                    "model": "model-fb", "base_url": "https://fb.test/v1"}
        extras = [{"provider": "openai", "api_key": "other",
                   "model": "model-a", "base_url": "https://a.test/v1"}]
        out = b31.build_rotation_specs(primary, fallback, extras)
        self.assertEqual([s["model"] for s in out], ["model-a", "model-fb"])
        self.assertEqual(out[0]["api_key"], "k")  # first wins

    def test_string_extras_parsed(self):
        primary = {"provider": "openai", "api_key": "k",
                   "model": "model-a", "base_url": "https://a.test/v1"}
        fallback = {"enabled": True, "provider": "openai", "api_key": "k",
                    "model": "model-fb", "base_url": "https://fb.test/v1"}
        out = b31.build_rotation_specs(
            primary, fallback,
            ["openai | https://b.test/v1 | model-b | key-1"])
        self.assertEqual([s["model"] for s in out],
                         ["model-a", "model-b", "model-fb"])

    def test_coerce_rotation_models(self):
        self.assertEqual(b31.coerce_rotation_models(
            "openai | https://b.test/v1 | model-b | key-1\nbad line\n"),
            [{"provider": "openai", "base_url": "https://b.test/v1",
              "model": "model-b", "api_key": "key-1"}])
        self.assertEqual(b31.coerce_rotation_models(42), [])
        self.assertEqual(b31.coerce_rotation_models(None), [])


class TestAgentRotation(unittest.TestCase):
    def tearDown(self):
        nova.set_protected_paths([])

    def _quiet(self, agent):
        agent._fast_chat = lambda text: None

    def test_agent_builds_rotation_from_config(self):
        agent = make_agent()
        self.assertEqual([s["model"] for s in agent.rotation_specs()],
                         ["model-a", "model-b", "model-c", "model-fb"])
        self.assertEqual(agent.rotation_status(),
                         {"current": "model-a", "count": 4,
                          "models": ["model-a", "model-b", "model-c",
                                     "model-fb"]})

    def test_rotation_status_never_leaks_keys(self):
        agent = make_agent()
        blob = str(agent.rotation_status()) + str(agent.rotation_specs())
        for key in ("key-main", "key-1", "key-2", "key-fb"):
            self.assertNotIn(key, blob)

    def test_rotation_dedupes_primary_duplicate(self):
        agent = make_agent(rotation_models=[
            {"provider": "openai", "api_key": "other",
             "model": "model-a", "base_url": "https://a.test/v1"},
            {"provider": "openai", "api_key": "key-1",
             "model": "model-b", "base_url": "https://b.test/v1"},
        ])
        self.assertEqual([s["model"] for s in agent.rotation_specs()],
                         ["model-a", "model-b", "model-fb"])

    def test_fallback_disabled_excluded_from_rotation(self):
        agent = make_agent(fallback_enabled=False)
        self.assertEqual([s["model"] for s in agent.rotation_specs()],
                         ["model-a", "model-b", "model-c"])

    def test_chat_tries_next_spec_after_quota_error(self):
        agent = make_agent()
        self._quiet(agent)

        def fake():
            if agent.model == "model-a":
                raise RuntimeError(
                    "generate_content_free_tier_requests exceeded")
            if agent.model == "model-b":
                return "reply from b"
            raise AssertionError("should not reach " + agent.model)
        agent._run_provider_loop = fake
        reply = agent.chat("hello")
        self.assertEqual(reply, "reply from b")
        self.assertEqual(agent.fallback_switch_count, 1)
        self.assertIn("quota", agent.last_fallback_note)
        for banned in ("quota", "fallback", "switched to", "Main brain"):
            self.assertNotIn(banned, reply)
        # Next question starts on the brain after the one that
        # answered (model-b answered -> model-c is current).
        self.assertEqual(agent.rotation_status()["current"], "model-c")

    def test_chat_walks_three_spec_chain(self):
        agent = make_agent()
        self._quiet(agent)
        seen = []
        agent.on_tool = lambda name, detail: seen.append((name, detail))

        def fake():
            if agent.model == "model-a":
                raise RuntimeError(
                    "generate_content_free_tier_requests exceeded")
            if agent.model == "model-b":
                raise nova.TransientModelError(
                    'Model API error 503: {"error": {"status": "UNAVAILABLE"}}')
            if agent.model == "model-c":
                return "reply from c"
            raise AssertionError("should not reach " + agent.model)
        agent._run_provider_loop = fake
        reply = agent.chat("hello")
        self.assertEqual(reply, "reply from c")
        self.assertEqual(agent.fallback_switch_count, 2)
        self.assertIn("overloaded", agent.last_fallback_note)
        for banned in ("overloaded", "fallback brain", "switched to",
                       "↪", "Main brain"):
            self.assertNotIn(banned, reply)
        self.assertIn(("fallback_switch", agent.last_fallback_note), seen)
        self.assertEqual(agent.rotation_status()["current"], "model-fb")

    def test_chat_round_robin_across_questions(self):
        agent = make_agent()
        self._quiet(agent)
        seen = []

        def fake():
            seen.append(agent.model)
            return "ok"
        agent._run_provider_loop = fake
        agent.chat("one")
        agent.chat("two")
        agent.chat("three")
        self.assertEqual(seen, ["model-a", "model-b", "model-c"])
        self.assertEqual(agent.rotation_status()["current"], "model-fb")

    def test_fast_path_success_advances_pointer(self):
        agent = make_agent()
        agent._fast_chat = lambda text: "fast reply"
        self.assertEqual(agent.chat("hi"), "fast reply")
        self.assertEqual(agent.rotation_status()["current"], "model-b")
        # The next question starts on model-b in the loop path.
        agent._fast_chat = lambda text: None
        seen = []
        agent._run_provider_loop = lambda: seen.append(agent.model) or "ok"
        agent.chat("hello")
        self.assertEqual(seen, ["model-b"])

    def test_empty_rotation_behaves_as_before(self):
        agent = make_agent(rotation_models=[], fallback_provider="ollama")
        self._quiet(agent)

        def fake():
            if agent.provider == "ollama":
                return "The answer is 42."
            raise nova.TransientModelError(
                'Model API error 503: {"error": {"status": "UNAVAILABLE"}}')
        agent._run_provider_loop = fake
        reply = agent.chat("what is the answer?")
        self.assertEqual(reply, "The answer is 42.")
        self.assertEqual(agent.fallback_switch_count, 1)
        self.assertEqual(agent.provider, "openai")  # primary restored

    def test_all_brains_fail_two_specs_says_both(self):
        agent = make_agent(rotation_models=[], fallback_provider="openai")
        self._quiet(agent)
        agent._run_provider_loop = lambda: (_ for _ in ()).throw(
            nova.TransientModelError(
                'Model API error 503: {"error": {"status": "UNAVAILABLE"}}'))
        reply = agent.chat("hello")
        self.assertIn("both brains failed", reply)
        self.assertEqual(agent.fallback_switch_count, 1)
        self.assertEqual(agent.provider, "openai")  # primary restored
        for banned in ("Model API error", "UNAVAILABLE", "Details:"):
            self.assertNotIn(banned, reply)

    def test_all_brains_fail_many_specs_says_none(self):
        agent = make_agent()
        self._quiet(agent)
        agent._run_provider_loop = lambda: (_ for _ in ()).throw(
            nova.TransientModelError(
                'Model API error 503: {"error": {"status": "UNAVAILABLE"}}'))
        reply = agent.chat("hello")
        self.assertIn("none of the brains", reply)
        self.assertEqual(agent.fallback_switch_count, 3)
        self.assertEqual(agent.rotation_status()["current"], "model-a")
        for banned in ("Model API error", "UNAVAILABLE", "Details:"):
            self.assertNotIn(banned, reply)

    def test_all_brains_fail_ollama_last_stays_plain(self):
        # Ollama is the LAST brain in the chain here, so its plain
        # "not installed" message is the one that applies.
        agent = make_agent(rotation_models=[
            {"provider": "openai", "api_key": "key-1",
             "model": "model-b", "base_url": "https://b.test/v1"},
        ], fallback_provider="ollama")
        self._quiet(agent)
        agent._run_provider_loop = lambda: (_ for _ in ()).throw(
            RuntimeError("Could not reach the model API: down"))
        reply = agent.chat("hello")
        self.assertIn("Ollama does not look installed", reply)
        self.assertIn("Mistral", reply)
        self.assertNotIn("switched to", reply)
        self.assertNotIn("↪", reply)

    def test_plain_error_does_not_walk_chain(self):
        agent = make_agent()
        self._quiet(agent)
        agent._run_provider_loop = lambda: (_ for _ in ()).throw(
            RuntimeError("bad request: unknown field foo"))
        reply = agent.chat("hello")
        self.assertTrue(reply.startswith("⚠ "))
        self.assertIn("bad request", reply)
        self.assertEqual(agent.fallback_switch_count, 0)

    def test_quota_with_no_fallback_brain_says_quota_plainly(self):
        agent = make_agent(rotation_models=[], fallback_enabled=False)
        self._quiet(agent)
        agent._run_provider_loop = lambda: (_ for _ in ()).throw(
            RuntimeError("generate_content_free_tier_requests exceeded"))
        reply = agent.chat("hello")
        self.assertIn("quota", reply.lower())
        self.assertIn("Details:", reply)
        self.assertEqual(agent.fallback_switch_count, 0)


class TestNativeSettingsRotation(unittest.TestCase):
    """JsApi rotation plumbing: get blanks keys, save parses the
    textarea text (or a spec list) into config["rotation_models"]."""

    class _FakeSpeaker:
        def __init__(self):
            self.said = []

        def say(self, text):
            self.said.append(text)

    class _Hud:
        def __init__(self):
            self.logged = []

        def log(self, line):
            self.logged.append(line)

    def _api(self):
        app = object.__new__(jarvis.JarvisApp)
        app.speaker = self._FakeSpeaker()
        app.hud = self._Hud()
        app.config = {"provider": "openai", "api_key": "key-main",
                      "base_url": "https://a.test/v1", "model": "model-a",
                      "rotation_models": [
                          {"provider": "openai", "api_key": "key-1",
                           "model": "model-b",
                           "base_url": "https://b.test/v1"},
                          {"provider": "openai", "api_key": "",
                           "model": "model-c",
                           "base_url": "https://c.test/v1"},
                      ],
                      "fallback": {"enabled": True, "provider": "openai",
                                   "api_key": "key-fb", "model": "model-fb",
                                   "base_url": "https://fb.test/v1"}}
        return jarvis.JsApi(app)

    def test_get_settings_returns_rotation_blanked(self):
        import json as _json
        api = self._api()
        s = api.native_get_settings()
        self.assertEqual([m["model"] for m in s["rotation_models"]],
                         ["model-b", "model-c"])
        self.assertTrue(all(m["api_key"] == "" for m in s["rotation_models"]))
        self.assertIn("model-b", s["rotation_text"])
        self.assertIn("model-c", s["rotation_text"])
        self.assertNotIn("key-1", _json.dumps(s))
        self.assertNotIn("key-main", _json.dumps(s))

    def test_save_settings_parses_rotation_text(self):
        import json as _json, os, tempfile
        api = self._api()
        old_appdata = os.environ.get("APPDATA")
        with tempfile.TemporaryDirectory() as td:
            os.environ["APPDATA"] = td
            try:
                msg = api.native_save_settings(_json.dumps({
                    "rotation_text":
                        "openai | https://b.test/v1 | model-b | key-1\n"
                        "openai | https://c.test/v1 | model-c | \n"
                        "# comment\n"
                        "bad line\n"}))
            finally:
                if old_appdata is None:
                    os.environ.pop("APPDATA", None)
                else:
                    os.environ["APPDATA"] = old_appdata
        self.assertIn("Settings saved", msg)
        self.assertEqual(api._app.config["rotation_models"], [
            {"provider": "openai", "base_url": "https://b.test/v1",
             "model": "model-b", "api_key": "key-1"},
            {"provider": "openai", "base_url": "https://c.test/v1",
             "model": "model-c", "api_key": ""},
        ])

    def test_save_settings_accepts_rotation_models_list(self):
        import json as _json, os, tempfile
        api = self._api()
        old_appdata = os.environ.get("APPDATA")
        with tempfile.TemporaryDirectory() as td:
            os.environ["APPDATA"] = td
            try:
                msg = api.native_save_settings(_json.dumps({
                    "rotation_models": [
                        {"provider": "openai", "api_key": "key-1",
                         "model": "model-b",
                         "base_url": "https://b.test/v1"},
                        {"provider": "openai", "api_key": "key-1",
                         "model": "model-b",
                         "base_url": "https://b.test/v1"},
                    ]}))
            finally:
                if old_appdata is None:
                    os.environ.pop("APPDATA", None)
                else:
                    os.environ["APPDATA"] = old_appdata
        self.assertIn("Settings saved", msg)
        # Duplicates are removed on save.
        self.assertEqual(len(api._app.config["rotation_models"]), 1)
        self.assertEqual(api._app.config["rotation_models"][0]["model"],
                         "model-b")


class TestBuild31Marker(unittest.TestCase):
    def test_marker(self):
        self.assertIn("BUILD 31", b31.BUILD31_MARKER)
        self.assertIn("ROTATION", b31.BUILD31_MARKER)
        self.assertIn("BUILD 31", (ROOT / "jarvis.py").read_text(encoding="utf-8"))
        self.assertIn("BUILD 31", (ROOT / "README.md").read_text(encoding="utf-8"))

    def test_backend_imports_b31(self):
        self.assertIsNotNone(nova.b31)

    def test_rotation_note_names_free_models(self):
        self.assertIn("Gemini", b31.DEFAULT_ROTATION_NOTE)
        self.assertIn("Groq", b31.DEFAULT_ROTATION_NOTE)
        self.assertIn("OpenRouter", b31.DEFAULT_ROTATION_NOTE)


class TestBuild31Hud(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (ROOT / "jarvis-hud.html").read_text(encoding="utf-8")

    def test_rotation_textarea_present(self):
        self.assertIn('id="rotationModels"', self.html)
        self.assertIn("Fallback brains — one per line", self.html)
        self.assertIn("provider | base_url | model | api_key", self.html)
        self.assertIn("tries them in order when one fails", self.html)
        self.assertIn("starts each question on the next brain", self.html)

    def test_rotation_wired_in_load_and_save(self):
        self.assertIn("s.rotation_text", self.html)
        self.assertIn('rotation_text: $("rotationModels").value', self.html)

    def test_packaging_includes_build31(self):
        for name in ("appveyor.yml", "build.bat"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn('jarvis_build31.py', text)
            self.assertIn('jarvis_build31', text)


if __name__ == "__main__":
    unittest.main()
