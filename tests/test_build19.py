"""BUILD 19 tests — TORVIS full autopilot (no-confirm, opt-in),
YouTube autopilot, channel niche, caption + hashtags, site watcher,
multilingual voice, human-like speaking.

Run:  python3 -m unittest discover -s tests -v
Covers: master autopilot on/off (confirm skipped when ON, asked
when OFF) for installs, YouTube upload and a generic account post;
hard limits that autopilot never overrides (protected, other
people's systems/accounts, paying, deleting outside H:); YouTube
niche analysis from fake channel data (never invented data);
caption/hashtags; site watcher down/up/change; meeting alert
no-confirm; language detection + voice picking (ur-PK for Urdu,
never an English voice on Urdu text); pronunciation status;
human-like speaking (strip filler, short sentences, no URL/code
reading, identity answer); JsApi natives; backend tools; HUD
chips/Settings; BUILD 19 marker.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import backend
import jarvis
import jarvis_build18 as b18
import jarvis_build19 as b19

MARKER = b19.BUILD19_MARKER
ROOT = Path(__file__).resolve().parent.parent
HUD = ROOT / "jarvis-hud.html"

# The real save_config, captured before any test stubs it out (see
# TestJsApiBuild19Natives._api): the stub is restored in tearDown
# so it never leaks into later test files.
_REAL_SAVE_CONFIG = jarvis.save_config
VOICES = [
    "Microsoft Asad Online (Natural) - Urdu (Pakistan)",
    "Microsoft Ryan Online (Natural)",
    "Microsoft Aria Online (Natural)",
    "Microsoft Sabine Online (Natural) - French (France)",
    "Microsoft Elvira Online (Natural) - Spanish (Spain)",
]
VIDEOS = [
    {"title": "How to earn with AI tools", "views": 1000, "likes": 50},
    {"title": "Earn with AI tools part 2", "views": 3000, "likes": 200},
    {"title": "My morning routine", "views": 100, "likes": 5},
]


def fake_fetcher_factory(results):
    """fetcher(url) -> (ok, status, content), from a dict of
    url -> list of results to return in order."""
    def fetch(url):
        queue = results.get(url) or [(True, 200, "page")]
        return queue.pop(0) if len(queue) > 1 else queue[0]
    return fetch


class TestAutopilotState(unittest.TestCase):
    def test_both_toggles_off_by_default(self):
        s = b19.AutopilotState()
        self.assertFalse(s.enabled)
        self.assertFalse(s.youtube_enabled)
        self.assertFalse(s.youtube_no_confirm())
        self.assertIn("AUTOPILOT: OFF", s.indicator_text())
        self.assertIn("YOUTUBE AUTOPILOT: OFF", s.youtube_indicator_text())

    def test_master_on_covers_youtube(self):
        s = b19.AutopilotState()
        s.enable()
        self.assertTrue(s.youtube_no_confirm())

    def test_youtube_only_covers_youtube(self):
        s = b19.AutopilotState()
        s.enable_youtube()
        self.assertTrue(s.youtube_no_confirm())
        self.assertTrue(s.needs_confirm("upload"))

    def test_needs_confirm_off_by_default(self):
        s = b19.AutopilotState()
        self.assertTrue(s.needs_confirm("upload"))
        self.assertTrue(s.needs_confirm("install", path="H:\\JARVIS-Work\\x.msi",
                                        official_source=True))
        self.assertTrue(s.needs_confirm("book_meeting"))

    def test_needs_confirm_skipped_when_on(self):
        s = b19.AutopilotState(enabled=True)
        self.assertFalse(s.needs_confirm("upload"))
        self.assertFalse(s.needs_confirm("book_meeting"))
        self.assertFalse(s.needs_confirm("type_in_kali"))

    def test_hard_limits_never_skipped(self):
        s = b19.AutopilotState(enabled=True)
        self.assertTrue(s.needs_confirm("pay"))
        self.assertTrue(s.needs_confirm("purchase"))
        self.assertTrue(s.needs_confirm("scan_other"))
        self.assertTrue(s.needs_confirm("access_other_account"))
        self.assertTrue(s.needs_confirm("anything", protected=True))
        self.assertTrue(s.needs_confirm("anything", other_person=True))
        self.assertTrue(s.needs_confirm("anything", other_account=True))
        self.assertTrue(s.needs_confirm("anything", pay=True))

    def test_delete_outside_h_never_autopiloted(self):
        s = b19.AutopilotState(enabled=True)
        self.assertTrue(s.needs_confirm("delete", path="C:\\Users\\x\\file.txt"))
        self.assertTrue(s.needs_confirm("delete", path="H:\\JARVIS-Work\\old.txt"))
        self.assertFalse(s.needs_confirm("delete", path="H:\\JARVIS-Work\\old.txt",
                                         explicit=True))

    def test_install_only_official_source(self):
        s = b19.AutopilotState(enabled=True)
        self.assertTrue(s.install_needs_confirm("C:\\Downloads\\setup.exe"))
        self.assertTrue(s.install_needs_confirm("D:\\random\\setup.exe"))
        self.assertFalse(s.install_needs_confirm("H:\\JARVIS-Work\\setup.exe"))
        self.assertFalse(s.install_needs_confirm("C:\\setup.exe", official_source=True))

    def test_account_post_own_vs_other(self):
        s = b19.AutopilotState(enabled=True)
        self.assertFalse(s.account_post_needs_confirm("youtube", own_account=True))
        self.assertTrue(s.account_post_needs_confirm("youtube", own_account=False))
        s2 = b19.AutopilotState()
        self.assertTrue(s2.account_post_needs_confirm("youtube", own_account=True))

    def test_parse_autopilot_command(self):
        self.assertEqual(b19.parse_autopilot_command("turn autopilot on")["action"], "autopilot_on")
        self.assertEqual(b19.parse_autopilot_command("turn autopilot off")["action"], "autopilot_off")
        self.assertEqual(b19.parse_autopilot_command("autopilot status")["action"], "autopilot_status")
        self.assertEqual(b19.parse_autopilot_command("turn youtube autopilot on")["action"], "youtube_autopilot_on")
        self.assertEqual(b19.parse_autopilot_command("turn youtube autopilot off")["action"], "youtube_autopilot_off")
        self.assertIsNone(b19.parse_autopilot_command("what time is it"))

    def test_meeting_alert_never_needs_confirm(self):
        self.assertFalse(b19.meeting_alert_needs_confirm())


class TestYoutubeNicheAndCaption(unittest.TestCase):
    def test_not_connected_never_invents_data(self):
        r = b19.analyze_youtube_channel(None)
        self.assertFalse(r["ok"])
        self.assertIn("YouTube not connected yet", r["message"])
        self.assertNotIn("best_niche", r)

    def test_no_videos_no_recommendation(self):
        r = b19.analyze_youtube_channel([])
        self.assertFalse(r["ok"])
        self.assertIsNone(r["best_niche"])

    def test_best_niche_from_real_views(self):
        r = b19.analyze_youtube_channel(VIDEOS)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["videos"], 3)
        self.assertEqual(r["total_views"], 4100)
        # "ai" + "tools" + "earn" win on total views (4000 across 2 videos).
        self.assertIn(r["best_niche"], ("ai", "tools", "earn"))
        self.assertEqual(r["best"]["total_views"], 4000)
        self.assertIn("4,000", r["recommendation"])

    def test_explicit_topic_beats_title_words(self):
        r = b19.analyze_youtube_channel([
            {"title": "Video one", "views": 500, "likes": 10, "topic": "cooking"},
            {"title": "Video two", "views": 100, "likes": 2, "topic": "gaming"},
        ])
        self.assertEqual(r["best_niche"], "cooking")

    def test_caption_hashtags_from_title_and_topics(self):
        c = b19.make_youtube_caption("Earn with AI tools", topic="AI tools",
                                     best_topics=["ai", "money"])
        self.assertIn("#ai", c["hashtags"])
        self.assertIn("#tools", [h.lower() for h in c["hashtags"]])
        self.assertIn("Earn with AI tools", c["caption"])
        self.assertLessEqual(len(c["hashtags"]), 8)

    def test_caption_no_title_fallback(self):
        c = b19.make_youtube_caption("")
        self.assertEqual(c["title"], "My new video")
        self.assertTrue(c["hashtags"])

    def test_youtube_upload_needs_confirm(self):
        off = b19.AutopilotState()
        on = b19.AutopilotState(enabled=True)
        yt = b19.AutopilotState(youtube_enabled=True)
        self.assertTrue(b19.youtube_upload_needs_confirm(off, confirmed=False))
        self.assertFalse(b19.youtube_upload_needs_confirm(off, confirmed=True))
        self.assertFalse(b19.youtube_upload_needs_confirm(on, confirmed=False))
        self.assertFalse(b19.youtube_upload_needs_confirm(yt, confirmed=False))
        self.assertFalse(b19.youtube_upload_needs_confirm(None, confirmed=True))


class TestSiteWatcher(unittest.TestCase):
    def test_defaults_are_his_sites(self):
        w = b19.SiteWatcher()
        self.assertIn("https://whop.com/zero-to-first-dollar-online-2d4f/", w.sites)
        self.assertIn("https://summit-roofing-co-denver-2.whop.site", w.sites)
        self.assertEqual(w.interval_s, 30 * 60)

    def test_load_watched_sites(self):
        sites = b19.load_watched_sites("# comment\n\nhttps://a.example/\nhttps://b.example/\nhttps://a.example/\nnot-a-url\n")
        self.assertEqual(sites, ["https://a.example/", "https://b.example/"])
        self.assertEqual(b19.load_watched_sites("", use_defaults=True),
                         b19.DEFAULT_WATCHED_SITES)

    def test_add_and_remove_site(self):
        w = b19.SiteWatcher(sites=[])
        self.assertTrue(w.add_site("https://x.example/")["ok"])
        self.assertIn("https://x.example/", w.sites)
        self.assertFalse(w.add_site("not-a-url")["ok"])
        self.assertTrue(w.remove_site("https://x.example/")["ok"])
        self.assertNotIn("https://x.example/", w.sites)

    def test_first_check_never_reports_change(self):
        w = b19.SiteWatcher(sites=["https://a.example/"],
                            fetcher=fake_fetcher_factory(
                                {"https://a.example/": [(True, 200, "v1")]}))
        r = w.check_site("https://a.example/")
        self.assertTrue(r["ok"])
        self.assertFalse(r["changed"])
        self.assertIsNone(r["notification"])

    def test_down_then_up_notifications(self):
        w = b19.SiteWatcher(sites=["https://a.example/"],
                            fetcher=fake_fetcher_factory(
                                {"https://a.example/": [(True, 200, "v1"),
                                                         (False, None, None),
                                                         (True, 200, "v1")]}))
        w.check_site("https://a.example/")
        down = w.check_site("https://a.example/")
        self.assertIn("went down", down["notification"])
        up = w.check_site("https://a.example/")
        self.assertIn("back up", up["notification"])

    def test_changed_page_notification(self):
        w = b19.SiteWatcher(sites=["https://a.example/"],
                            fetcher=fake_fetcher_factory(
                                {"https://a.example/": [(True, 200, "v1"),
                                                         (True, 200, "v2")]}))
        w.check_site("https://a.example/")
        r = w.check_site("https://a.example/")
        self.assertTrue(r["changed"])
        self.assertIn("changed", r["notification"])

    def test_due_every_30_minutes(self):
        w = b19.SiteWatcher(sites=[])
        self.assertTrue(w.due())
        w.last_checked_at = 1000.0
        self.assertFalse(w.due(now=1000.0 + 29 * 60))
        self.assertTrue(w.due(now=1000.0 + 30 * 60))

    def test_check_all_collects_notifications(self):
        w = b19.SiteWatcher(
            sites=["https://a.example/", "https://b.example/"],
            fetcher=fake_fetcher_factory({
                "https://a.example/": [(True, 200, "v1"), (False, None, None)],
                "https://b.example/": [(True, 200, "v1"), (True, 200, "v1")]}))
        self.assertEqual(w.check_all(), [])
        notes = w.check_all()
        self.assertEqual(len(notes), 1)
        self.assertIn("went down", notes[0])


class TestMultilingualVoice(unittest.TestCase):
    def test_detect_urdu_script(self):
        self.assertEqual(b19.detect_reply_language("السلام علیکم، آپ کیسے ہیں؟"), "urdu")

    def test_detect_arabic_script_without_urdu_letters(self):
        self.assertEqual(b19.detect_reply_language("السلام عليكم، كيف حالك؟"), "arabic")

    def test_detect_roman_urdu(self):
        self.assertEqual(b19.detect_reply_language("mujhe batao, kya haal hai?"), "roman-urdu")

    def test_detect_english(self):
        self.assertEqual(b19.detect_reply_language("Hello, how are you today?"), "english")

    def test_detect_hindi_devanagari(self):
        self.assertEqual(b19.detect_reply_language("नमस्ते, आप कैसे हैं?"), "hindi")

    def test_detect_french_and_spanish(self):
        self.assertEqual(b19.detect_reply_language("Bonjour monsieur, merci beaucoup"), "french")
        self.assertEqual(b19.detect_reply_language("Hola, muchas gracias por todo"), "spanish")

    def test_locale_for_language(self):
        self.assertEqual(b19.locale_for_language("urdu"), "ur-PK")
        self.assertEqual(b19.locale_for_language("roman-urdu"), "ur-PK")
        self.assertEqual(b19.locale_for_language("english"), "en-GB")
        self.assertEqual(b19.locale_for_language("french"), "fr-FR")
        self.assertEqual(b19.locale_for_language("unknown-language"), "en-GB")

    def test_pick_urdu_voice(self):
        picked = b19.pick_voice_for_text(VOICES, "mujhe batao kya haal hai")
        self.assertEqual(picked["language"], "roman-urdu")
        self.assertEqual(picked["locale"], "ur-PK")
        self.assertIn("Asad", picked["voice"])
        self.assertTrue(picked["installed"])

    def test_no_urdu_voice_never_forces_english(self):
        english_only = ["Microsoft Ryan Online (Natural)"]
        picked = b19.pick_voice_for_text(english_only, "mujhe batao kya haal hai")
        self.assertIsNone(picked["voice"])
        self.assertFalse(picked["installed"])
        self.assertIn("ur-PK", picked["fallback_message"])

    def test_pick_french_voice(self):
        picked = b19.pick_voice_for_text(VOICES, "Bonjour monsieur, merci beaucoup")
        self.assertEqual(picked["language"], "french")
        self.assertIn("Sabine", picked["voice"])

    def test_per_language_setting_wins(self):
        picked = b19.pick_voice_for_text(
            VOICES, "Hello there",
            per_language={"english": "Microsoft Aria Online (Natural)"})
        self.assertIn("Aria", picked["voice"])

    def test_pronunciation_status(self):
        status = b19.pronunciation_status(VOICES)
        by_lang = {r["language"]: r for r in status["languages"]}
        self.assertTrue(by_lang["urdu"]["installed"])
        self.assertTrue(by_lang["english"]["installed"])
        self.assertTrue(by_lang["french"]["installed"])
        self.assertIn("german", status["missing"])

    def test_validate_per_language_voices(self):
        cleaned = b19.validate_per_language_voices(
            {"urdu": "Microsoft Asad Online (Natural)", "klingon": "x", "english": ""})
        self.assertEqual(cleaned, {"urdu": "Microsoft Asad Online (Natural)"})
        self.assertEqual(b19.validate_per_language_voices("not a dict"), {})


class TestHumanLikeSpeaking(unittest.TestCase):
    def test_strip_robotic_filler(self):
        self.assertEqual(b19.strip_robotic_filler("Let me check that for you. It is done."),
                         "It is done.")
        self.assertEqual(b19.strip_robotic_filler("As an AI, I can help. Here is the answer."),
                         "I can help. Here is the answer.")
        self.assertEqual(b19.strip_robotic_filler("One moment please. Ready now."),
                         "Ready now.")

    def test_humanize_removes_url_and_code(self):
        out = b19.humanize_reply("Here it is: https://example.com/page and `print(1)` done.")
        self.assertNotIn("https://", out)
        self.assertNotIn("print(1)", out)
        self.assertIn("that link", out)

    def test_humanize_short_sentences(self):
        out = b19.humanize_reply("First sentence here. Second sentence here. Third sentence here. Fourth sentence here. Fifth sentence here.")
        self.assertLessEqual(len([s for s in out.split(".") if s.strip()]), 3)

    def test_identity_question_answered_plainly(self):
        self.assertTrue(b19.is_identity_question("Are you human?"))
        self.assertTrue(b19.is_identity_question("are you a real person?"))
        self.assertFalse(b19.is_identity_question("Are you free tomorrow?"))
        out = b19.humanize_reply("Are you human?")
        self.assertIn("TORVIS", out)
        self.assertIn("AI assistant", out)
        self.assertNotIn("human", out.split("—")[0].lower().replace("i'm torvis", ""))

    def test_identity_answer_text(self):
        self.assertIn("TORVIS", b19.IDENTITY_ANSWER)
        self.assertIn("AI assistant", b19.IDENTITY_ANSWER)
        self.assertNotIn("I am a human", b19.IDENTITY_ANSWER)

    def test_tone_for_reply(self):
        self.assertEqual(b19.tone_for_reply("How are you?")["tone"], "question")
        self.assertEqual(b19.tone_for_reply("Great, it is done!")["tone"], "warm")
        self.assertEqual(b19.tone_for_reply("Sorry, that failed.")["tone"], "gentle")
        self.assertEqual(b19.tone_for_reply("The build is ready.")["tone"], "natural")

    def test_speaking_style_check(self):
        bad = b19.speaking_style_check("Let me check that. See https://example.com for more. " + "Word " * 70)
        self.assertFalse(bad["human_like"])
        self.assertTrue(any("filler" in i for i in bad["issues"]))
        self.assertTrue(any("URL" in i for i in bad["issues"]))
        good = b19.speaking_style_check("Done, Sir. The build is ready.")
        self.assertTrue(good["human_like"])
        self.assertEqual(good["issues"], [])


class TestJarvisAppBuild19Wiring(unittest.TestCase):
    def _app(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        old_dir, old_file = jarvis.CFG_DIR, jarvis.CFG_FILE
        jarvis.CFG_DIR = Path(tmp.name) / "NovaAgent"
        jarvis.CFG_FILE = jarvis.CFG_DIR / "config.json"
        self.addCleanup(lambda: setattr(jarvis, "CFG_DIR", old_dir))
        self.addCleanup(lambda: setattr(jarvis, "CFG_FILE", old_file))
        return jarvis.JarvisApp({"provider": "ollama", "protected_paths": [],
                                 "autopilot_enabled": False,
                                 "youtube_autopilot_enabled": False})

    def test_defaults_off(self):
        self.assertFalse(jarvis.DEFAULTS["autopilot_enabled"])
        self.assertFalse(jarvis.DEFAULTS["youtube_autopilot_enabled"])
        self.assertEqual(jarvis.DEFAULTS["voice_per_language"], {})
        app = self._app()
        self.assertFalse(app.autopilot.enabled)
        self.assertFalse(app.autopilot.youtube_enabled)
        self.assertEqual(app.site_watcher.sites, b19.DEFAULT_WATCHED_SITES)

    def test_set_autopilot(self):
        app = self._app()
        r = app.set_autopilot(True)
        self.assertTrue(r["ok"], r)
        self.assertTrue(app.autopilot.enabled)
        self.assertTrue(app.set_autopilot(False)["ok"])
        self.assertFalse(app.autopilot.enabled)

    def test_set_youtube_autopilot(self):
        app = self._app()
        self.assertTrue(app.set_youtube_autopilot(True)["ok"])
        self.assertTrue(app.autopilot.youtube_enabled)
        self.assertTrue(app.autopilot.youtube_no_confirm())
        self.assertTrue(app.set_youtube_autopilot(False)["ok"])
        self.assertFalse(app.autopilot.youtube_enabled)

    def test_handle_build19_command(self):
        app = self._app()
        self.assertIn("Autopilot on", app.handle_build19_command("autopilot_on"))
        self.assertIn("Autopilot off", app.handle_build19_command("autopilot_off"))
        self.assertIn("YouTube autopilot on", app.handle_build19_command("youtube_autopilot_on"))
        self.assertIn("watching these sites", app.handle_build19_command("list_watched_sites"))

    def test_identity_question_via_run_command(self):
        app = self._app()
        said = []
        app.speaker.say = lambda text: said.append(text)
        app._run_command("Are you human?")
        self.assertTrue(said)
        self.assertIn("TORVIS", said[0])

    def test_self_check_has_build19_lines(self):
        app = self._app()
        lines = app.self_check()
        self.assertTrue(all(ln.startswith("[SELF-CHECK]") for ln in lines))
        for needle in ("Autopilot", "Site watcher", "Multilingual voice",
                       "Human-like speaking", "Meeting alerts"):
            self.assertTrue(any(needle in ln for ln in lines), needle)

    def test_pronunciation_status_via_app(self):
        app = self._app()
        r = app.pronunciation_status()
        self.assertIn("languages", r)
        self.assertTrue(any(row["language"] == "urdu" for row in r["languages"]))


class TestJsApiBuild19Natives(unittest.TestCase):
    def _api(self):
        app = object.__new__(jarvis.JarvisApp)
        app.autopilot = b19.AutopilotState()
        app.site_watcher = b19.SiteWatcher(sites=[])
        app.voice_per_language = {}
        for name in ("set_autopilot", "autopilot_status", "set_youtube_autopilot",
                     "pronunciation_status", "watch_site", "site_status"):
            setattr(app, name, getattr(jarvis.JarvisApp, name).__get__(app, jarvis.JarvisApp))
        app.config = {"autopilot_enabled": False, "youtube_autopilot_enabled": False}

        class _Hud:
            def log(self, line):
                pass
        app.hud = _Hud()
        app.speaker = type("S", (), {"voice_per_language": {}})()
        jarvis.save_config = lambda cfg: None
        return jarvis.JsApi(app)

    def tearDown(self):
        # Restore the real save_config: the stub must not leak into
        # later test files that rely on saving the config for real.
        jarvis.save_config = _REAL_SAVE_CONFIG

    def test_native_autopilot(self):
        api = self._api()
        r = api.native_autopilot(True)
        self.assertTrue(r["ok"], r)
        self.assertTrue(r["autopilot_enabled"])
        r = api.native_autopilot_status()
        self.assertTrue(r["autopilot_enabled"])
        self.assertTrue(api.native_autopilot(False)["ok"])

    def test_native_youtube_autopilot(self):
        api = self._api()
        r = api.native_youtube_autopilot(True)
        self.assertTrue(r["ok"], r)
        self.assertTrue(r["youtube_autopilot_enabled"])

    def test_native_pronunciation_status(self):
        api = self._api()
        r = api.native_pronunciation_status()
        self.assertIn("languages", r)

    def test_native_watch_and_site_status(self):
        api = self._api()
        r = api.native_watch_site("https://example.com/")
        self.assertTrue(r["ok"], r)
        self.assertIn("https://example.com/", r["sites"])
        r = api.native_site_status()
        self.assertIn("sites", r)


class TestBackendBuild19Tools(unittest.TestCase):
    def setUp(self):
        backend._AUTOPILOT_STATE = None
        backend._SITE_WATCHER = None
        backend.TEST_YOUTUBE_VIDEOS = "unset"

    def tearDown(self):
        backend._AUTOPILOT_STATE = None
        backend._SITE_WATCHER = None
        backend.TEST_YOUTUBE_VIDEOS = "unset"

    def test_tools_registered(self):
        for name in ("autopilot_status", "enable_autopilot",
                     "enable_youtube_autopilot", "analyze_youtube_channel",
                     "make_youtube_caption", "youtube_autopilot_post",
                     "watch_site", "list_watched_sites", "site_status",
                     "pronunciation_status"):
            self.assertIn(name, backend.TOOLS, name)

    def test_autopilot_tools(self):
        self.assertFalse(backend.tool_autopilot_status({})["autopilot_enabled"])
        self.assertTrue(backend.tool_enable_autopilot({"enabled": True})["ok"])
        self.assertTrue(backend.tool_autopilot_status({})["autopilot_enabled"])
        self.assertTrue(backend.tool_enable_autopilot({"enabled": False})["ok"])
        self.assertFalse(backend.tool_autopilot_status({})["autopilot_enabled"])

    def test_youtube_autopilot_tool(self):
        self.assertTrue(backend.tool_enable_youtube_autopilot({"enabled": True})["ok"])
        self.assertTrue(backend.tool_autopilot_status({})["youtube_autopilot_enabled"])

    def test_youtube_upload_skips_confirm_in_autopilot(self):
        import os
        # A video file that does not exist still fails — but on the
        # file check, not on the confirm gate, when autopilot is on.
        backend.tool_enable_autopilot({"enabled": True})
        r = backend.tool_youtube_upload({"video_path": "H:\\JARVIS-Work\\missing.mp4",
                                         "title": "Test"})
        self.assertNotIn("needs_confirm", r)
        self.assertIn("not found", r["error"].lower())
        backend.tool_enable_autopilot({"enabled": False})
        r = backend.tool_youtube_upload({"video_path": "H:\\JARVIS-Work\\missing.mp4",
                                         "title": "Test"})
        # Missing file is checked before the confirm gate, so it still
        # fails on the file — use a real temp file for the gate test.
        self.assertIn("not found", r["error"].lower())

    def test_youtube_upload_confirm_gate_with_real_file(self):
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
            path = f.name
        try:
            r = backend.tool_youtube_upload({"video_path": path, "title": "Test"})
            self.assertTrue(r.get("needs_confirm"), r)
            backend.tool_enable_autopilot({"enabled": True})
            r = backend.tool_youtube_upload({"video_path": path, "title": "Test"})
            self.assertFalse(r.get("needs_confirm"), r)
            # On Linux the Google client is not installed, so the
            # upload fails at the API step, not at the confirm gate.
            self.assertTrue("not connected" in r["error"].lower()
                            or "google api client" in r["error"].lower(), r)
        finally:
            backend.tool_enable_autopilot({"enabled": False})
            Path(path).unlink(missing_ok=True)

    def test_install_skips_confirm_in_autopilot_only_official(self):
        with tempfile.NamedTemporaryFile(suffix=".msi", delete=False) as f:
            path = f.name
        try:
            r = backend.tool_install_software({"path": path})
            self.assertTrue(r.get("needs_confirm"), r)
            backend.tool_enable_autopilot({"enabled": True})
            # Unknown installer outside H: still asks, even on autopilot.
            r = backend.tool_install_software({"path": path})
            self.assertTrue(r.get("needs_confirm"), r)
            backend.tool_enable_autopilot({"enabled": False})
        finally:
            Path(path).unlink(missing_ok=True)

    def test_analyze_channel_tool_with_fake_data(self):
        backend.TEST_YOUTUBE_VIDEOS = VIDEOS
        r = backend.tool_analyze_youtube_channel({})
        self.assertTrue(r["ok"], r)
        self.assertIn(r["best_niche"], ("ai", "tools", "earn"))

    def test_analyze_channel_tool_not_connected(self):
        backend.TEST_YOUTUBE_VIDEOS = None
        r = backend.tool_analyze_youtube_channel({})
        self.assertFalse(r["ok"])
        self.assertIn("not connected", r["error"].lower())

    def test_caption_tool(self):
        r = backend.tool_make_youtube_caption({"title": "Earn with AI tools",
                                               "topic": "AI tools"})
        self.assertTrue(r["ok"])
        self.assertTrue(r["hashtags"])

    def test_autopilot_post_requires_h_drive(self):
        r = backend.tool_youtube_autopilot_post(
            {"video_path": "C:\\Users\\x\\video.mp4", "title": "Test"})
        self.assertFalse(r["ok"])
        self.assertIn("H: drive", r["error"])

    def test_watch_site_tools(self):
        self.assertTrue(backend.tool_watch_site({"url": "https://example.com/"})["ok"])
        self.assertIn("https://example.com/",
                      backend.tool_list_watched_sites({})["sites"])
        self.assertIn("sites", backend.tool_site_status({}))

    def test_pronunciation_status_tool(self):
        r = backend.tool_pronunciation_status({"available_voices": VOICES})
        self.assertTrue(r["ok"])
        by_lang = {row["language"]: row for row in r["languages"]}
        self.assertTrue(by_lang["urdu"]["installed"])
        self.assertFalse(by_lang["german"]["installed"])

    def test_system_prompt_has_build19(self):
        self.assertIn("BUILD 19", backend.SYSTEM_PROMPT)
        self.assertIn("autopilot", backend.SYSTEM_PROMPT.lower())
        self.assertIn("MULTILINGUAL VOICE", backend.SYSTEM_PROMPT)
        self.assertIn("HUMAN-LIKE SPEAKING", backend.SYSTEM_PROMPT)
        self.assertIn("never claim to be human", backend.SYSTEM_PROMPT.lower())


class TestHudBuild19(unittest.TestCase):
    def setUp(self):
        self.html = HUD.read_text(encoding="utf-8")

    def test_autopilot_chip_and_settings(self):
        self.assertIn('id="autopilotChip"', self.html)
        self.assertIn("AUTOPILOT: OFF", self.html)
        for el in ("autopilotToggleBtn", "ytAutopilotToggleBtn",
                   "voiceUrdu", "voiceEnglish", "watchedSites",
                   "pronunciationBtn", "siteCheckBtn", "watchSitesBtn"):
            self.assertIn(el, self.html)
        self.assertIn("BUILD 19", self.html)

    def test_multilingual_voice_picker_in_hud(self):
        self.assertIn("detectReplyLanguage", self.html)
        self.assertIn("ur-PK", self.html)
        self.assertIn("LANG_LOCALES", self.html)

    def test_native_functions_wired(self):
        for fn in ("native_autopilot", "native_youtube_autopilot",
                   "native_pronunciation_status", "native_watch_site",
                   "native_site_status"):
            self.assertIn(fn, self.html)


class TestMarkerAndNoSystemDrive(unittest.TestCase):
    def test_build19_marker(self):
        self.assertIn("BUILD 19", MARKER)
        self.assertIn("FULL AUTOPILOT NO-CONFIRM", MARKER)
        self.assertIn("YOUTUBE AUTOPILOT", MARKER)
        self.assertIn("CHANNEL NICHE", MARKER)
        self.assertIn("SITE WATCHER", MARKER)
        self.assertIn("MULTILINGUAL VOICE", MARKER)
        self.assertIn("HUMAN-LIKE SPEAKING", MARKER)
        self.assertIn("NO GROQ", MARKER)
        self.assertIn("NO OLLAMA", MARKER)
        self.assertIn("MISTRAL MAIN", MARKER)

    def test_build19_marker_in_jarvis_and_backend(self):
        self.assertIn(MARKER, (ROOT / "jarvis.py").read_text(encoding="utf-8"))
        self.assertIn(MARKER, (ROOT / "backend.py").read_text(encoding="utf-8"))

    def test_no_system_drive_paths_in_build19(self):
        src = (ROOT / "jarvis_build19.py").read_text(encoding="utf-8")
        self.assertNotIn("C:\\\\", src)
        self.assertNotIn("C:/", src)
        self.assertNotIn('"C:', src)

    def test_build18_kept(self):
        self.assertIn(b18.BUILD18_MARKER, (ROOT / "jarvis.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
