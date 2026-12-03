"""BUILD 21 tests — the 8 fixes Faizan reported on the BUILD 20 exe.

1. Fast answers: first-sentence-first, one quick call for short chat,
   no 2-3-question queue, retry waits cut from (2, 5, 10) to (1, 2).
2. Pronunciation: Roman Urdu transliterated to Urdu script before the
   ur-PK neural voice, SSML prosody, and the engine that actually
   spoke is logged (no silent SAPI fallback).
3. Memory: tasks auto-extracted from plain words and persisted across
   a simulated restart, then loaded into the prompt on every chat.
4. Auto briefing on startup: last work + tasks + reminders + Gmail
   status, once per session, never invented emails.
5. Always on: camera / clap wake / gestures default ON, no toggle
   buttons left in the HUD or Settings.
6. Auto-stop: a new typed message or voice input stops the old speech
   mid-sentence on its own — no STOP SPEAKING click needed.
7. Whop + Gumroad: real API tools that upload from the H: drive
   (mocked, no real network); missing key is one plain error.
8. Text button: moves above the text box when it is open, back to
   bottom-left when closed, on all three close paths.
"""
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import backend as nova
import jarvis
import jarvis_build21 as b21

HUD = Path(__file__).resolve().parent.parent / "jarvis-hud.html"


# ---------------------------------------------------------------- fix 1
class TestFastAnswers(unittest.TestCase):
    def test_short_chat_is_fast(self):
        self.assertTrue(b21.is_fast_chat("hello"))
        self.assertTrue(b21.is_fast_chat("how are you?"))
        self.assertTrue(b21.is_fast_chat("aap kaise ho"))  # short Roman Urdu chat

    def test_tool_words_are_not_fast(self):
        for text in ("open the downloads folder", "upload my ebook to Whop",
                     "remind me to call Ali tomorrow", "what is 12 times 8?",
                     "take a photo", "check my status"):
            self.assertFalse(b21.is_fast_chat(text), text)

    def test_long_text_is_not_fast(self):
        self.assertFalse(b21.is_fast_chat(" ".join(["word"] * 60)))

    def test_first_sentence(self):
        self.assertEqual(b21.first_sentence("Hello, Sir. I checked your mail. It is ready."),
                         "Hello, Sir.")
        self.assertEqual(b21.first_sentence("No full stop here"), "No full stop here")
        self.assertEqual(b21.first_sentence(""), "")

    def test_fast_chat_max_tokens_is_small(self):
        self.assertLessEqual(b21.fast_chat_max_tokens(), 300)

    def test_retry_waits_are_short(self):
        # Was (2, 5, 10): up to 17s of waiting on an overloaded brain
        # before the fallback even started. Now at most 3s.
        self.assertEqual(nova._RETRY_WAITS, (1, 2))

    def test_fast_chat_path_skips_tool_loop(self):
        agent = nova.Agent({"provider": "openai", "api_key": "k", "model": "m",
                            "base_url": "https://example.test/v1"})
        agent._run_provider_loop = mock.Mock(
            side_effect=AssertionError("tool loop must not run for short chat"))
        fake_reply = {"choices": [{"message": {"content": "Hello, Sir — quick answer."}}]}
        with mock.patch.object(nova, "_http_json", return_value=fake_reply) as http:
            reply = agent.chat("hello")
        self.assertEqual(reply, "Hello, Sir — quick answer.")
        http.assert_called_once()
        # The fast call is one short call, not the full tool loop.
        self.assertLessEqual(http.call_args[0][2].get("max_tokens", 9999), 300)

    def test_fast_chat_falls_back_to_tool_loop_on_failure(self):
        agent = nova.Agent({"provider": "openai", "api_key": "k", "model": "m",
                            "base_url": "https://example.test/v1"})
        agent._run_provider_loop = mock.Mock(return_value="tool loop reply")
        with mock.patch.object(nova, "_http_json",
                               side_effect=nova.TransientModelError("503")):
            self.assertEqual(agent.chat("hello"), "tool loop reply")


# ---------------------------------------------------------------- fix 2
class TestPronunciation(unittest.TestCase):
    def test_roman_urdu_detected(self):
        self.assertTrue(b21.detect_roman_urdu("mujhe kal report karni hai"))
        self.assertTrue(b21.detect_roman_urdu("aap kaise ho, sir?"))
        self.assertFalse(b21.detect_roman_urdu("hello, how are you today?"))
        self.assertFalse(b21.detect_roman_urdu(""))

    def test_transliteration_maps_common_words(self):
        out, n = b21.transliterate_roman_urdu("mujhe kal ali ko call karna hai")
        self.assertGreater(n, 0)
        self.assertIn("مجھے", out)
        self.assertIn("کل", out)
        self.assertIn("علی", out)
        # An unknown word is kept as-is, never dropped.
        self.assertIn("call", out)

    def test_roman_urdu_is_transliterated_for_ur_pk_voice(self):
        # prepare_for_tts returns the text the ur-PK voice will get:
        # Urdu script, slowed down. The voice itself is picked by the
        # Speaker (b20.edge_voice_for_text) — see the Speaker test.
        prepared = b21.prepare_for_tts("mujhe kal report karni hai", "roman-urdu")
        self.assertGreater(prepared["transliterated"], 0)
        self.assertEqual(prepared["rate"], "-15%")
        self.assertRegex(prepared["text"], r"[\u0600-\u06ff]")

    def test_english_is_left_as_is(self):
        prepared = b21.prepare_for_tts("hello there, how are you?", "english")
        self.assertEqual(prepared["text"], "hello there, how are you?")
        self.assertEqual(prepared["transliterated"], 0)

    def test_ssml_names_voice_and_rate(self):
        ssml = b21.build_edge_ssml("مجھے کل رپورٹ کرنی ہے", "ur-PK-AsadNeural",
                                   rate="-10%")
        self.assertIn("ur-PK-AsadNeural", ssml)
        self.assertIn('-10%', ssml)
        self.assertIn("<speak", ssml)
        self.assertIn("مجھے", ssml)

    def test_voice_report_names_engine(self):
        self.assertIn("edge-tts", b21.voice_spoken_report("edge-tts", "ur-PK-AsadNeural"))
        self.assertIn("SAPI", b21.voice_spoken_report("pyttsx3", "Microsoft Zira"))

    def test_edge_tts_speaks_transliterated_roman_urdu(self):
        speaker = jarvis.Speaker()
        seen = {}

        def fake_runner(cmd):
            seen["cmd"] = list(cmd)
            out = cmd[cmd.index("--file") + 1]
            Path(out).write_bytes(b"fake-mp3")
            return 0

        speaker._edge_tts_runner = fake_runner
        speaker._mp3_player = lambda path: seen.setdefault("played", path)
        self.assertTrue(speaker._speak_via_edge_tts("mujhe kal report karni hai"))
        # The voice that actually spoke is recorded, with the ur-PK voice.
        self.assertIn("edge-tts", speaker.last_voice_report())
        self.assertIn("ur-PK-AsadNeural", speaker.last_voice_report())
        # The text sent to edge-tts is Urdu script, not Latin letters.
        text_arg = seen["cmd"][seen["cmd"].index("--text") + 1]
        self.assertRegex(text_arg, r"[\u0600-\u06ff]")

    def test_edge_tts_failure_returns_false_so_sapi_can_take_over(self):
        speaker = jarvis.Speaker()
        speaker._edge_tts_runner = lambda cmd: 1  # edge-tts fails
        speaker._mp3_player = lambda path: None
        self.assertFalse(speaker._speak_via_edge_tts("hello there"))


# ---------------------------------------------------------------- fix 3
class TestMemoryOfTasks(unittest.TestCase):
    def test_tasks_auto_extracted_from_plain_words(self):
        tasks = b21.extract_tasks_from_text("mujhe kal Ali ko call karna hai")
        self.assertTrue(any("Ali" in t for t in tasks))
        self.assertTrue(b21.extract_tasks_from_text("I have to upload my ebook tomorrow"))
        self.assertEqual(b21.extract_tasks_from_text("hello, how are you?"), [])
        self.assertEqual(b21.extract_tasks_from_text(""), [])

    def test_tasks_persist_across_a_simulated_restart(self):
        import jarvis_build14 as b14
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory.json"
            first = b14.MemoryStore(path)
            first.remember_task("Call Ali about the shop")
            first.remember_task("Upload the Canva pack to Whop")
            # Simulate a restart: a brand-new store on the same file.
            second = b14.MemoryStore(path)
            self.assertIn("Call Ali about the shop", second.tasks())
            self.assertIn("Upload the Canva pack to Whop", second.tasks())

    def test_chat_auto_remembers_and_reloads_tasks(self):
        import jarvis_build14 as b14
        import jarvis_build15 as b15
        agent = nova.Agent({"provider": "openai", "api_key": "k", "model": "m",
                            "base_url": "https://example.test/v1"})
        with tempfile.TemporaryDirectory() as tmp:
            agent.memory = b14.MemoryStore(Path(tmp) / "memory.json")
            agent.chat_history = b15.ChatHistoryStore(Path(tmp) / "chat.json")
            agent._run_provider_loop = mock.Mock(return_value="noted, Sir")
            agent.chat("mujhe kal Ali ko call karna hai")
            # The task is persisted immediately — no explicit
            # "remember this" needed — and a fresh store sees it.
            fresh = b14.MemoryStore(Path(tmp) / "memory.json")
            self.assertTrue(any("Ali" in t for t in fresh.tasks()))
            # And the next chat reloads it: the brain prompt sees it.
            agent.chat("what were we working on?")
            prompt = agent._system_prompt()
            self.assertIn("Ali", prompt)


# ---------------------------------------------------------------- fix 4
class TestAutoBriefing(unittest.TestCase):
    def _briefing(self, **over):
        kw = dict(last_work="You were working on the Canva pack.",
                  tasks=["Upload the Canva pack to Whop"],
                  reminders=["Call Ali"],
                  meetings_text="No meetings today.",
                  gmail=None)
        kw.update(over)
        return b21.build_startup_briefing(**kw)

    def test_briefing_includes_tasks_reminders_and_gmail(self):
        gmail = {"connected": True, "ok": True,
                 "messages": [{"subject": "Whop payout update", "from": "Whop"}]}
        text = self._briefing(gmail=gmail)
        self.assertIn("Upload the Canva pack", text)
        self.assertIn("Call Ali", text)
        self.assertIn("Whop payout update", text)
        self.assertIn("Canva pack", text)  # last work

    def test_briefing_is_silent_about_gmail_when_nothing_to_report(self):
        # BUILD 33 (Faizan, 2026-12-03): no "not connected yet" /
        # "connected" announcements at startup, ever. Gmail is
        # silent unless there is actual mail to report.
        text = self._briefing(gmail={"connected": False})
        self.assertNotIn("Gmail is not connected yet", text)
        self.assertNotIn("Gmail", text)
        self.assertNotIn("Whop payout", text)
        # Connected but no messages: silent too (no "No new emails").
        text2 = self._briefing(gmail={"connected": True, "ok": True, "messages": []})
        self.assertNotIn("No new important emails", text2)
        self.assertNotIn("Gmail", text2)
        # Fetch failed: silent too.
        text3 = self._briefing(gmail={"connected": True, "ok": False,
                                      "messages": [], "error": "boom"})
        self.assertNotIn("Gmail", text3)
        self.assertNotIn("boom", text3)

    def test_briefing_is_short(self):
        text = self._briefing()
        self.assertLessEqual(b21.briefing_spoken_seconds(text), 30)
        self.assertLessEqual(b21.briefing_lines(text), 6)

    def test_briefing_flag_defaults_on_and_is_respected(self):
        self.assertTrue(jarvis.DEFAULTS["auto_briefing_enabled"])
        with tempfile.TemporaryDirectory() as tmp:
            cfg_file = Path(tmp) / "config.json"
            cfg_file.write_text(json.dumps({"auto_briefing_enabled": False}),
                                encoding="utf-8")
            with mock.patch.object(jarvis, "_config_file", return_value=cfg_file):
                cfg = jarvis.load_config()
            self.assertFalse(cfg["auto_briefing_enabled"])


# ---------------------------------------------------------------- fix 5
class TestAlwaysOn(unittest.TestCase):
    def test_defaults_are_all_on(self):
        self.assertTrue(jarvis.DEFAULTS["camera_enabled"])
        self.assertTrue(jarvis.DEFAULTS["clap_wake_enabled"])
        self.assertTrue(jarvis.DEFAULTS["gestures_enabled"])
        # Privacy/quota items stay OFF: screen watch + autopilot.
        self.assertFalse(jarvis.DEFAULTS.get("screen_watch_enabled", False))
        self.assertFalse(jarvis.DEFAULTS.get("autopilot_enabled", False))

    def test_saved_off_config_is_forced_on(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg_file = Path(tmp) / "config.json"
            cfg_file.write_text(json.dumps({"camera_enabled": False,
                                            "clap_wake_enabled": False,
                                            "gestures_enabled": False}),
                                encoding="utf-8")
            with mock.patch.object(jarvis, "_config_file", return_value=cfg_file):
                cfg = jarvis.load_config()
        self.assertTrue(cfg["camera_enabled"])
        self.assertTrue(cfg["clap_wake_enabled"])
        self.assertTrue(cfg["gestures_enabled"])

    def test_hud_has_no_always_on_toggle_buttons(self):
        html = HUD.read_text(encoding="utf-8")
        for gone in ('id="camToggleBtn"', 'id="clapToggleBtn"',
                     'id="gestureToggleBtn"', 'id="clapSensitivity"'):
            self.assertNotIn(gone, html, gone)
        for chip in ("CAMERA: ON", "CLAP WAKE: ON", "GESTURES: ON"):
            self.assertIn(chip, html, chip)

    def test_hud_chips_are_indicators_not_click_toggles(self):
        html = HUD.read_text(encoding="utf-8")
        for handler in ('$("cameraChip").addEventListener',
                        '$("clapChip").addEventListener',
                        '$("gestureChip").addEventListener'):
            self.assertNotIn(handler, html, handler)


# ---------------------------------------------------------------- fix 6
class TestAutoStop(unittest.TestCase):
    def test_say_interrupt_stops_before_speaking_new_text(self):
        # Deterministic contract: say_interrupt() stops the old
        # speech FIRST, then speaks the new text — never the other
        # way round, never queued behind the old reply.
        speaker = jarvis.Speaker()
        order = []
        speaker.stop_speaking = lambda: order.append("stop")
        speaker.say = lambda text: order.append(("say", text))
        speaker.barge_in_clear = lambda: order.append("clear-barge-in")
        speaker.say_interrupt("new question, stop the old one")
        self.assertEqual(order[0], "stop")
        self.assertEqual(order[-1], ("say", "new question, stop the old one"))

    def test_voice_queue_stop_clears_queued_utterances(self):
        import jarvis_build14 as b14
        q = b14.VoiceQueue()
        q.enqueue("first long reply that should be cut off")
        q.enqueue("second queued reply that should also go")
        self.assertEqual(q.pending(), 2)
        self.assertEqual(q.stop(), 2)
        self.assertEqual(q.pending(), 0)

    def test_new_typed_message_stops_speech_first(self):
        # native_chat (typed message path) must stop speaking before
        # asking the brain — the HUD send path does the same.
        src = Path(jarvis.__file__).read_text(encoding="utf-8")
        chat_fn = src[src.index("def native_chat"):src.index("def native_chat") + 4000]
        self.assertIn("stop_speaking", chat_fn)
        self.assertLess(chat_fn.index("stop_speaking"),
                        chat_fn.index("self._app._get_agent().chat"))

    def test_stop_button_still_exists_as_backup(self):
        html = HUD.read_text(encoding="utf-8")
        self.assertIn("stopSpeakBtn", html)
        # …but the send path no longer depends on it.
        self.assertIn("stopSpeaking(); userLine(v); processCommand(v);", html)


# ---------------------------------------------------------------- fix 7
class _FakeHttp:
    """Injectable HTTP for Whop/Gumroad clients — same signature as
    jarvis_build21._default_http: (method, url, headers, data,
    json_body) -> (status, body, headers). Unlisted routes default
    to 200 with an empty body."""
    def __init__(self, routes):
        self.routes = routes  # {(method, path): (status, json)}
        self.calls = []

    def __call__(self, method, url, headers=None, data=None, json_body=None):
        from urllib.parse import urlparse
        path = urlparse(url).path
        self.calls.append((method, path))
        status, payload = self.routes.get((method, path), (200, {}))
        return status, payload, {}


class TestWhopGumroad(unittest.TestCase):
    def test_whop_missing_key_is_one_plain_error(self):
        client = b21.WhopClient("")
        res = client.list_products()
        self.assertFalse(res["ok"])
        self.assertIn("Whop API key", res["error"])
        self.assertIn("Settings", res["error"])

    def test_gumroad_missing_token_is_one_plain_error(self):
        client = b21.GumroadClient("")
        res = client.list_products()
        self.assertFalse(res["ok"])
        self.assertIn("Gumroad access token", res["error"])

    def test_whop_upload_flow_mocked(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "product.zip"
            f.write_bytes(b"PK fake zip")
            http = _FakeHttp({
                ("POST", "/api/v2/files"): (200, {"id": "file_1",
                    "upload_url": "https://upload.test/put"}),
                ("POST", "/api/v2/apps/app_5UWRrs7haZZeiQ/experiences"):
                    (200, {"id": "exp_1"}),
                ("GET", "/api/v2/products/prod_1"): (200, {"id": "prod_1",
                    "title": "Test", "is_published": True}),
            })
            put_calls = []
            client = b21.WhopClient("whop_test_key", http=http)
            # The client's PUT goes through the same injectable http.
            orig_http = client.http
            client.http = lambda m, u, h=None, d=None, j=None: (
                put_calls.append(u) or (200, "", {})) if m == "PUT" else orig_http(m, u, h, d, j)
            res = client.upload_file(str(f))
            self.assertTrue(res["ok"], res)
            self.assertEqual(res["file"]["id"], "file_1")
            self.assertEqual(put_calls, ["https://upload.test/put"])
            att = client.attach_file_to_product("prod_1", "file_1")
            self.assertTrue(att["ok"], att)

    def test_gumroad_upload_flow_mocked(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "product.zip"
            f.write_bytes(b"PK fake zip")
            http = _FakeHttp({
                ("POST", "/v2/files/presign"): (200, {
                    "upload_id": "up_1", "key": "k1",
                    "file_url": "https://gum.test/f/1",
                    "parts": [{"presigned_url": "https://up.test/1"}]}),
                ("POST", "/v2/files/complete"): (200, {"file_url": "https://gum.test/f/1"}),
                ("GET", "/v2/products/prod_9"): (200, {"success": True, "product": {
                    "id": "prod_9", "name": "Test",
                    "short_url": "https://gumroad.com/l/test"}}),
            })
            put_calls = []
            client = b21.GumroadClient("gum_test_token", http=http)
            orig_http = client.http
            client.http = lambda m, u, h=None, d=None, j=None: (
                put_calls.append(u) or (200, "", {"ETag": '"abc"'})
                ) if m == "PUT" else orig_http(m, u, h, d, j)
            res = client.upload_file(str(f))
            self.assertTrue(res["ok"], res)
            self.assertEqual(res["file_url"], "https://gum.test/f/1")
            self.assertEqual(put_calls, ["https://up.test/1"])

    def test_backend_tools_exist_and_report_real_results(self):
        for name in ("whop_list_products", "whop_create_product",
                     "whop_upload_file", "whop_product_status",
                     "gumroad_list_products", "gumroad_create_product",
                     "gumroad_upload_file", "gumroad_product_status"):
            self.assertIn(name, nova.TOOLS, name)
        # Missing key through the backend tool: plain + specific.
        nova.set_account_keys("", "")
        res = nova.tool_whop_list_products({})
        self.assertFalse(res["ok"])
        self.assertIn("Whop API key", res["error"])
        res = nova.tool_gumroad_list_products({})
        self.assertFalse(res["ok"])
        self.assertIn("Gumroad access token", res["error"])

    def test_backend_whop_upload_returns_real_product_id_mocked(self):
        class FakeWhop:
            def __init__(self, key, **kw):
                pass

            def upload_file(self, path):
                return {"ok": True, "file": {"id": "file_99", "name": "product.zip"}}

            def attach_file_to_product(self, product_id, file_id):
                return {"ok": True}

            def get_product(self, product_id):
                return {"ok": True, "product": {"id": product_id, "title": "Test"}}

        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "product.zip"
            f.write_bytes(b"PK")
            nova.set_account_keys("whop_test_key", "")
            with mock.patch.object(nova.b21, "WhopClient", FakeWhop):
                res = nova.tool_whop_upload_file({"file": str(f), "product_id": "prod_1"})
            self.assertTrue(res["ok"], res)
            self.assertEqual(res["product"]["id"], "prod_1")
            self.assertEqual(res["file"]["id"], "file_99")

    def test_no_cannot_upload_refusal_in_these_paths(self):
        src = Path(nova.__file__).read_text(encoding="utf-8")
        for fn in ("tool_whop_upload_file", "tool_gumroad_upload_file"):
            body = src[src.index(f"def {fn}"):src.index(f"def {fn}") + 2500]
            self.assertNotIn("I cannot upload", body)
            self.assertNotIn("can't upload", body)
            self.assertNotIn("cannot upload files", body)


# ---------------------------------------------------------------- fix 8
class TestTextButtonPosition(unittest.TestCase):
    def test_css_lifts_button_above_open_text_box(self):
        html = HUD.read_text(encoding="utf-8")
        self.assertIn("body.text-open #textFab{bottom:120px;}", html)

    def test_show_hide_both_reposition_the_button(self):
        html = HUD.read_text(encoding="utf-8")
        show = html[html.index("function showTextBox()"):html.index("function toggleTextBox")]
        hide = html[html.index("function hideTextBox()"):html.index("function toggleTextBox")]
        self.assertIn("positionTextFab()", show)
        self.assertIn("positionTextFab()", hide)

    def test_all_three_close_paths_hide_the_box(self):
        html = HUD.read_text(encoding="utf-8")
        self.assertIn('$("cmdCloseBtn").addEventListener("click", hideTextBox)', html)
        self.assertIn('if (e.key === "Escape"', html)
        self.assertIn("toggleTextBox", html)

    def test_position_function_moves_button_with_real_js(self):
        """Run the real positionTextFab() in Node with a stub DOM:
        open -> button sits above the box; closed -> back to 18px."""
        import subprocess
        html = HUD.read_text(encoding="utf-8")
        fn = html[html.index("function positionTextFab(){"):
                  html.index("function showTextBox(){")]
        js = """
const fab = { style: {} };
const bar = { getBoundingClientRect: () => ({ top: 700 }) };
const document = { body: { classList: { contains: (c) => open } },
  getElementById: (id) => id === 'textFab' ? fab : bar };
const window = { innerHeight: 800 };
const $ = id => document.getElementById(id);
let open = true;
%s
positionTextFab();
const openBottom = fab.style.bottom;
open = false;
positionTextFab();
const closedBottom = fab.style.bottom;
if (openBottom !== '112px') throw new Error('open bottom was ' + openBottom);
if (closedBottom !== '18px') throw new Error('closed bottom was ' + closedBottom);
console.log('OK open=' + openBottom + ' closed=' + closedBottom);
""" % fn
        r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("OK open=112px closed=18px", r.stdout)


if __name__ == "__main__":
    unittest.main()
