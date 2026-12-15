# TORVIS — Native Edition (renamed from JARVIS in BUILD 16, 2026-11-21)

**TORVIS is Faizan's own name for his model — cool and friendly, his own name, not JARVIS/Marvel.** Wake word is now **"Torvis"** / **"Hey Torvis"**; **"Jarvis" is kept as a legacy alias for one build** so he is not locked out. The exe file, config folder (`%APPDATA%\NovaAgent\`), `jarvis.log`, and the internal `window.JARVIS_NATIVE` bridge name stay as they are in this build — only the user-facing name, HUD title, Settings marker, voice greeting, and icon changed. Similar names, if he ever wants one: **TORVIX / TORVUS / TORVIN** — TORVIS stays primary; do not rename again unless he picks one.

Icon: **logo v2.5** — same as v2 (gold helmet, cyan TORVIS text, friendly eyes, dark navy, HUD rings, sound-wave, shield/lock for ethical security), just a small smile under TORVIS and a little more glow (`icon.png` 512x512, `icon.ico` 16–256px, made from `media-generation-torvis-logo-v2-5-0-b76ed8b8-fd1f-4cb7-a680-ea5083cf1e49.png`). v3 (wings/panels) was rejected — too much. Do NOT use v3. **Note: Faizan later said "nope" to the v2.5 logo too — the icon is UNDECIDED. Do not change icon.png/icon.ico until he picks a version.**

## BUILD 23 — Dexter-style streamer copilot (2026-11-30)

Faizan's choice: "watch its every single video, find every feature in it, and apply all that to our Jarvis" — Dexter @dexter.copilot, research in `DEXTER-RESEARCH-BUILD23.md`. On top of BUILD 21/22, all BUILD 21 fixes and the BUILD 22 gold + cyan HUD are untouched. Original equivalents only — no Dexter code, branding, or cat mascot copied.

What was added (`jarvis_build23.py` + 11 new `stream_*` tools in `backend.py`):
- **Wake + greeting:** "Wake up Torvis", time-of-day + "sir" (formal) or "boss" (casual), never both in one reply; replies 3-15 words, 1-2 sentences.
- **Go-live macro:** OBS, scene, Twitch, Discord, Steam, Spotify, in that order — plan first, go live only after the user says confirm.
- **News briefing:** followers, email, trending — only from data actually supplied, never invented numbers.
- **Email:** draft only, never sends without confirm. **Discord:** server creation steps. **Overlay:** TORVIS gold + cyan spec, 1920x1080, countdown.
- **Moderation:** live report, ban (two-step confirm + log), Twitch poll, giveaway suggestion at 0 viewers, lock screen (two-step confirm).
- **Personality:** "I'm home" ritual, short teasing replies. Voice: neural TTS, male, calm — no voice cloned, no pitch/speed numbers invented (none were available in the research).

## BUILD 30 — SLEEPS, WAKES UP, AND WAITS LIKE A HUMAN (2026-11-30)

Faizan watched more of the Dexter TikTok account and asked for more animations, then refined the spec in a voice call and said Muse should pick the best animation set by its own judgment. Then, in a later voice call the same day, he changed his mind: **the character is now 3D, not 2D** — the 2D version's whole-body shake is not a real animation. The identity is the same (white cat, round black sunglasses, pink inner ears, small, no background, no pictures), but he is now a **real 3D character built live with Three.js** (`three.min.js`, bundled in the exe — no image files, no copied art; the "dox" on his shirt and the "Z" are drawn on a canvas in code). **His look (Faizan, 2026-12-01, to tell him apart from Dexter): BROWN shirt saying "dox", BLACK beanie hat, slightly tilted, sitting between his ears.** Every part is its own 3D piece with its own pivot, so every animation moves ONLY that part. **Then Faizan made a character image himself (2026-12-01) and said "use this character" — so the character is now HIS IMAGE: white cat, round black sunglasses, fluffy cheeks, BLACK shirt saying "dox", tail on the right, shown on a plane in the same Three.js scene, used EXACTLY as he made it. The brown shirt, black hat and no-tail decisions were for the old 3D model and do NOT apply to this image — ask him before changing its shirt colour, adding a hat, or removing its tail.** A flat picture cannot wag its tail or flap a mouth on its own, so the animations move the whole picture gently — a tilt, a bob, a stretch — never a big wobble:

- **Asleep on open, in bed:** when Dextor opens, he is asleep on a small bed under a gold blanket — lying low, tilted back, slow breathing, gold "Zzz" floating up. He does not teleport, does not do idle animations, and does not answer the brain while asleep — he just mumbles "Zzz... say 'wake up', Sir..."
- **Wake up:** "wake up", "utho", "uth jao", "jaag jao" or "good morning" wakes him — he THROWS the blanket off (it flies away and fades), rises up tall and stretches, and only then starts working. "Wake up and open the stream" wakes him AND does the task.
- **Go back to sleep:** "go to sleep", "so jao" or "good night" puts him back to sleep, tucked under the blanket again.
- **Coffee:** when he has stood still in one place for a while (90+ seconds, no message, no teleport), he drinks coffee — a small white cup with a gold band appears at his mouth, he tilts toward it and sips, and says "Mmm... coffee, Sir. I needed that." Steam rises from the cup while he drinks.
- **More idle life:** after 45 seconds standing still he also looks around (a slight turn left, then right), yawns (tips back), stretches (grows taller), sits down low for a while, cleans his paw (tilts to one side), and blinks (a quick squash). Only coffee talks — the rest are silent movement.
- **Always-on life:** breathing is a gentle scale pulse; the bob is a tiny tilt. The whole picture never wobbles.
- **Effects:** gold-and-cyan sparkles burst when he teleports in (pop), "Zzz" floats while he sleeps, steam rises from the coffee cup, and he does a little bounce when he is happy.
- **Lip-sync:** a dark oval sits exactly over the mouth in his drawing (measured from his image) and opens/closes fast while he speaks (the text window tells the cat window when speech starts and stops, so the mouth moves only while he is really talking); when he yawns it opens wide. At rest the oval hides and his own small mouth shows. Emotions change the mouth too — a smile for happy/proud, a frown for sad, a flat line for angry, a little "o" for sleepy — plus the head tilt and body posture for each mood.
- **Best friend:** the brain talks AND acts like a real best friend now, not just a polite assistant — warm, casual, jokes, light playful teasing and leg-pulling, celebrates his wins, cheers him up when he is down, comforts him when something fails, nags him fondly about pending tasks ("yaar, woh kaam abhi tak nahi kiya?"), remembers his likes and dislikes, asks how his day was, greets him when Dextor opens. And friendly things on its own: a small encouragement when he finishes a task, a funny one-liner when he is idle, a "missed you" line if he was away a long time, playful mood reactions. HARD LIMITS: teasing stays light and playful only — never mean, never insulting, never about anything sensitive, never actually sends anything to anyone, never harmful or embarrassing. The moment he says stop, sounds upset, or says sorry, Dextor stops the joke at once and apologises sincerely. "Serious mode" switches to plain professional replies until he says "friendly mode" again (saved as a preference, so both the full brain and the fast chat respect it). Still calls him "Sir", still 1–3 short sentences, still replies in the same language he used (English, Roman Urdu, or Urdu).
- **NEVER overlapping:** one animation at a time, fully finished before the next starts. The cat page queues them (pop, wave, wake-up, idle moves all wait their turn), and Python also waits 5 seconds after waking before any idle animation — so the coffee cup can never appear while he is still stretching up from sleep.
- **Small:** the cat stays small, about a quarter of screen height — the bed fits in the same small window, no size change.
- **Window buttons:** when Faizan clicks a real window's minimise / maximise / close button, or the taskbar, Dextor JUMPS onto that button and reacts on top of it — a wave goodbye for minimise, a happy stretch for maximise, sad for close, a pop for the taskbar — and says a short line. If he was asleep, the click wakes him first (blanket off, stretch), and the reaction still waits its turn, one animation at a time. When nothing is clicked he stays in one place doing idle animations. (Windows only — a low-level mouse hook watches the clicks; clicks on Dextor's own windows are ignored.)
- **Mini text box fixed:** the BUILD 28 edit of `dextor-mini.html` had deleted the `$` helper and the `speak()` function, which broke the SEND button and the voice in the BUILD 29 exe. Both are restored in BUILD 30 (pinned by tests now).
- Everything old still works: random teleport, pop on teleport, wave on happy, breathing, bobbing, moods.
- **Demo:** to show the character before the exe is built, there is a preview page with a full Windows window background (minimise/maximise/close, taskbar, in-window buttons) — click a button and Dextor reacts on top of it, staying still/idle otherwise; click a window button and he jumps onto it and reacts there. The preview uses the exact same `dextor-cat.html` code as the exe, so what Faizan sees is what the exe will show.

**911/911 tests pass.** Video-verified fixes (2026-12-01, every video re-checked 3 frames each): talking flap 3/s with a steady head, coffee left arm to cheek and head upright, sleep sunk down with only the head showing and a lavender "Zzz", wake-up from empty sky back-to-camera, jump-down/up with no crouch/leap/squash and the right body tilt, portal arrive with no rise (arms up, portal above head) and portal-out with arms lowering to the rim then sparkles, guide with a rounded margined outline and a long gold pointer line and no trail/glide, work with a level head and a clip on the slab, wave 1.3s, dance still first with no hop/pump and a big tail, clean-paw on the LEFT arm in profile. Look/yawn/stretch/blink removed (in no video). Sleep refined: 45° recline, face at 45°, random weird-top blanket covering both shoulders and the tail, left hand under / right hand gripping the blanket edge, no glasses and eyes closed while asleep (sleep head texture), wake-up to the screen centre, autonomous random button climbs and roaming. Faizan approved the push on 2026-12-01 ("Build push kro sb") — BUILD 30 pushed and built.

## BUILD 31 — MULTI-FALLBACK MODEL ROTATION (2026-12-02)

Faizan asked whether all the free models could work together, a different one answering each question, so one model's quota never runs out — "ok to kro is ko add ke mai settings mai different fallback brains add kr sku". Now Settings has a **Fallback brains** box (one brain per line: `provider | base_url | model | api_key`). Dextor tries them in order when one fails or its quota finishes, and starts each question on the next brain (round-robin), so the load spreads instead of hammering one brain until it dies. Fallback switches stay silent (BUILD 20 rule — recorded on the Agent, never spoken first). When every brain fails, the reply is the same plain kind as before ("both brains failed" for two brains, "none of the brains" for more; the Ollama "not installed" message when the failing brain is Ollama). Keys are never shown back; a blank key on a line means that brain has no key and its calls fail plainly — re-type a key on its line to set it.

Honest note: rotation does NOT raise OpenRouter's shared free cap — its 50 free requests a day (1,000 after $10 of credits) are counted across ALL its `:free` models together, so rotating there changes which brain answers, not how many free requests the account gets. Rotation raises the total where each model has its OWN quota: Google Gemini (each Flash model gets its own 1,500 free requests a day) and Groq (each chat model gets its own 1,000 free requests a day). Suggested free rotation: Gemini gemini-2.5-flash / gemini-2.5-flash-lite / gemini-2.0-flash, plus Groq openai/gpt-oss-120b / openai/gpt-oss-20b. Faizan approved the push on 2026-12-02 ("ok kar do push") — BUILD 31 pushed and built: AppVeyor 1.0.90 SUCCESS, DEXTOR.exe 142,538,127 bytes.

## BUILD 32 — SETTINGS WINDOW + TRANSPARENT CAT (2026-12-02/03)

Two things. First, Settings in its own window (Faizan, 2026-12-02): whenever Dextor opens, a separate Settings window opens with him; closing it (Back) closes only that window; opening Settings from inside Dextor opens that same window. Mini stays the default — no full HUD on startup. Second, the transparent cat (Faizan, 2026-12-03): BUILD 31's mini cat window opened as a solid WHITE box and the white cat was invisible against it — the pywebview window was created without `transparent=True`, while the cat page itself was already transparent. Now the cat window is transparent, so the character floats on the desktop with NO background behind him at all. The text window is untouched — it keeps its own dark panel. Note: Dextor opens asleep by design — type "wake up" / "utho" first, then chat. Faizan approved the push on 2026-12-03 ("han") — BUILD 32 pushed and built: AppVeyor 1.0.103 SUCCESS, DEXTOR.exe 142,554,507 bytes; and a GitHub Actions build (workflow added 2026-12-03 because AppVeyor's 1024 MB/day download limit was exceeded) also succeeded, artifact DEXTOR-exe 141,806,062 bytes, verified inside with PyInstaller's reader (transparent, settings_auto_open, jarvis_build32, rotation_models all in the bundled jarvis).

## BUILD 37 — ARRIVAL ANIMATIONS: SUPERMAN LANDING / RONALDO SUIII (2026-12-04)

Faizan asked what happens when Dextor arrives at a new spot while teleporting. BUILD 36 had removed the pop() arrival (he did not want the portal above his head with both arms raised), so he just appeared standing normally — and the departure sink (portalOut) is still there. Faizan then asked for an arrival animation instead: "superman ki tarah landing" AND "suiii wala animation jaise Ronaldo krta tha" — and picked BOTH ("Dono — kabhi Superman, kabhi Suiii"). So on every teleport arrival, one of the two is picked at random (50/50) and played: **Superman landing** — he comes down from above fast and lands like a superhero, crouched low with one knee bent and one fist (right hand) touching the ground, then rises to normal standing (~1.1s; no glow, no beam, no ground shake, no dust); **Suiii / Ronaldo** — he jumps up high, spins 180 degrees in the air, lands with legs apart and BOTH ARMS SPREAD WIDE, holds that pose briefly (~0.5s), then turns back to face forward and settles to normal standing (~1.6s; no shouting audio, no text). The pick lives in NEW jarvis_build37.py (pick_arrival_animation, takes an explicit rng so tests can force each choice); the _teleport loop in jarvis.py calls it after cat.move() and plays the picked JS animation (window.supermanLand / window.suiii in dextor-cat.src.html). If the JS call fails he just stands normally — never a crash, never a vanish. pop() is still never called on arrival. Character size, camera (FOV 35, distance 6.4) and all existing animations are unchanged. Push needs Faizan's explicit confirmation (HARD RULE) — not yet given; show the preview first.

## BUILD 36 — TRULY TRANSPARENT CAT, NO POP ON ARRIVAL, FULLY AUTONOMOUS (2026-12-04)

Three fixes for what Faizan reported on the BUILD 35 exe. **First, the white background + character "not loading" (most important):** the cat window opened as a WHITE box, and the white character was invisible against it — the screenshot shows the character IS rendering (head, black sunglasses, black shirt/sleeve, paw) but white-on-white, so it looks like it is not loading. Root cause: pywebview's transparent window relies on DWM (Form BackColor Black + DWMWA_SYSTEMBACKDROP_TYPE=NONE + DwmEnableBlurBehindWindow with an empty region, so DWM composes with per-pixel alpha), and on his PC that is not taking effect — plus create_window's background_color defaults to white. Fix: the cat window is now created with background_color="#000000" (black is the DWM transparent key, never white), and a background thread finds the cat window by title (FindWindowW(None, "Dextor")) and forces the same DWM transparency itself (backdrop NONE + blur-behind with an empty region), retrying until the window appears — version-independent, so it works whatever pywebview the build installs. requirements.txt now pins pywebview>=6.2.1 (the version with the transparent WebView2 background). This does NOT make the character's own black parts transparent: DWM composes with the page's per-pixel ALPHA, not its colour — the page background is transparent (alpha 0) and the character's pixels, including the black sunglasses and shirt, are opaque (alpha 255) and stay fully visible. **Second, no pop on arrival:** when the character teleported to a new spot, Python called pop() — the portal-arrival animation (portal above his head, both arms raised). Faizan (2026-12-04): "it says pop when it goes from one place to another i dont want that." The pop() call is removed from the _teleport loop: he just appears at the new spot, standing normally. portalOut() (the sink/departure) is unchanged, and the pop() function stays in dextor-cat.src.html for other callers. Note: this OVERRIDES the video-verified portal arrival (video 7f showed arms-up arrival) because Faizan explicitly said he does not want it. **Third, fully autonomous movement:** a low-level mouse hook watched every left-click, and when Faizan clicked a real window's minimize / maximize / close button, or the taskbar, Dextor jumped onto that button — so his clicks DROVE Dextor to the taskbar. Faizan (2026-12-04): "when i click something it just goes on task bar not anywhere else i told you i want it fully depending on itself not like i told him to go somewhere he can go anywhere on the screen if he wants to." The click hook is removed entirely: no click moves him, and click-to-wake goes away too (he wakes by typing "wake up"). _react_to_button and _auto_climb_button are KEPT — the _teleport roam loop still moves him to random spots anywhere on screen and still climbs onto buttons ON HIS OWN WILL (1-in-3 per roam cycle, per his Dec 1 request). That is the movement he asked for. **959/959 tests pass.** Push needs Faizan's explicit confirmation (HARD RULE) — not yet given. Transparency could NOT be visually verified on the Linux build machine (no Windows, pywebview not installed there) — Faizan must check on his PC: the cat window must have NO background at all (the white cat visible against his desktop), no pop/portal on arrival, and clicks must not move him.

## BUILD 35 — DEXTOR SPEAKS IN FAIZAN'S ELEVENLABS VOICE (2026-12-03)

Faizan's ElevenLabs voice (ID ZoiZ8fuDWInAcwPXaVeq) now speaks Dextor's replies. The Muse catalog Voice 1 he picked earlier is Muse-only and cannot be copied into Dextor (no audio or ID for it exists outside Muse) — his own ElevenLabs voice is the one that can go in. How it works: when Dextor speaks, the text box / HUD first ask Python (native_speak_elevenlabs) for an ElevenLabs audio data URI; Python reads the API key from his own PC's config ("elevenlabs_api_key" in %APPDATA%\NovaAgent\config.json, or the new ElevenLabs key field in Dextor Settings), calls the ElevenLabs text-to-speech API with his voice ID, and returns the MP3 as a data URI; the page plays it with `new Audio(uri)` and the cat's mouth flaps via speaking_started/ended exactly like the Windows voice. No key, or any API failure, falls back to speechSynthesis (the Windows voice) and then pyttsx3 — Dextor never goes silent because ElevenLabs is down. The key stays on his PC only, never in the code or the public repo; only the Text-to-Speech permission is needed on the key. **942/942 tests pass.** Push needs Faizan's explicit confirmation (HARD RULE) — not yet given. This push includes BUILD 34's fixes (self-contained cat page + SEND hang fix) as well, since BUILD 34 was never pushed.

## BUILD 34 — SELF-CONTAINED CAT PAGE, THE CHARACTER RENDERS (2026-12-03)

Faizan ran the BUILD 33 exe: the character was VANISHED (no white box any more — the window is transparent now — but no cat either) and he could not send a message. Diagnosis: the cat page loaded three.min.js + the 7 part PNGs through relative file:// URLs from PyInstaller's _MEIPASS temp dir, and the exe's WebView2 fails to load those, so the scene never draws. Proof by contrast: the text box works because dextor-mini.html is fully self-contained (zero external files), and the in-chat widget renders because it inlines three.min.js + all part PNGs as base64. Fix: the exe's cat page is self-contained too — the human-editable source is dextor-cat.src.html (relative refs); build_inline_cat.py generates dextor-cat.html with three.min.js and every part PNG inlined as base64 data URIs, so the page has NO external file to fail on (the generator refuses to write a file that still references a part file or the three.min.js script src). Also: the #stage error text (shown when the 3D engine or WebGL fails) is now WHITE and readable on any wallpaper — the old dark default was invisible on his dark wallpaper, so a failure looked like a vanished window instead of a readable reason. And the SEND hang: after SEND the reply stayed "…" forever, because native_chat calls _push_sleep/_push_mood, which call evaluate_js synchronously — and a broken cat renderer makes evaluate_js block forever. Both pushes are now fire-and-forget on a daemon thread (b34.fire_and_forget), so the chat answers at once and a stuck renderer only stalls its own thread. **924/924 tests pass.** Push needs Faizan's explicit confirmation (HARD RULE) — not yet given.

## BUILD 33 — SETTINGS LOADS, TRAY QUIT WORKS, NO CONNECTION CHATTER (2026-12-03)

Three fixes for what Faizan reported on the BUILD 32 exe. First, the Settings window opened on a "File not found" page (ERR_FILE_NOT_FOUND): its URL was jarvis-hud.html?settings=1, and a file:// URL with a query fails to load on his PC. The flag now rides as a hash fragment (jarvis-hud.html#settings=1) — a fragment is never part of the file lookup, so the page always loads, and the page reads it from location.hash (the old query form is still accepted). Second, tray Quit did nothing in mini mode: _run_mini never set app._on_quit, so quitting only set the stop event and no window was ever destroyed — the process stayed alive, old copies kept running, and their white-box cat stayed on screen. Mini mode now quits properly (shutdown first, then destroy the cat, text and Settings windows). Third, no more connection-status announcements at startup: the briefing no longer says "Gmail not connected yet", "connected", "Calendar not connected yet" or anything like them — when Gmail or the calendar is not connected, that section is simply silent, and only real tasks, reminders, meetings and emails are spoken. An explicit status check still reports connection state plainly. **911/911 tests pass.** Pushed 2026-12-03 05:37–05:51 PST (Faizan's explicit "Yes, push BUILD 33 and build the exe"); GitHub Actions run 47119661919 SUCCEEDED (artifact DEXTOR-exe 141,807,435 bytes) and was delivered to Faizan 06:01 PST. AppVeyor build 1.0.115 was still queued at delivery.

**HARD RULE (Faizan, 2026-11-30): NEVER push code to GitHub, upload files, trigger an AppVeyor build, or publish an exe without asking Faizan FIRST and getting his explicit confirmation for that upload itself — character approval is NOT upload approval; ask every time.**

## BUILD 29 — FAIZAN'S OWN CHARACTER (2026-11-30)

Faizan drew the character himself and sent the SVG — white cat, round black sunglasses, black shirt — and said it looks better than anything Muse built. Muse adjusted it only a little, exactly as he asked: the shirt and legs are shorter and stubbier, so the cat is compact like the one in his screenshot; the inner ears are pink like the screenshot; the shirt says **"dox"** (Dextor's own name, not Dexter's brand). The tail is exactly as Faizan drew it — not touched. No pictures anywhere: the character is drawn live as SVG in `dextor-cat.html`, no background, just the thing standing in front. It breathes, swishes its tail, bobs its head, looks around, pops into a new spot when it teleports, and waves when something good happens. The moods from BUILD 28 still work on the same character — happy bounces and waves, angry shakes with a red glow, sad droops and slows down — all done with CSS on the one drawing, no face pictures.

## BUILD 28 — DEXTOR FEELS THINGS, LIKE A HUMAN (2026-11-30)

Faizan watched the TikTok video https://www.tiktok.com/@dexter.copilot/video/7713348422207606029 ("I have a cat living on a screen" — Dexter: "I'm the one who can leak your Tinder to your girlfriend... so chop chop") and asked for the same feelings. What the video shows: the cat sits in the middle of the desktop, then pops up standing somewhere else, then sits tiny at the bottom of the stream design — it teleports AND changes size, never glides.

- **Happy:** when Faizan says thanks, compliments him, or does what he suggested. Face turns happy, he gets bigger and bouncier, voice brighter — and he does something GOOD (lines up the next step, tidies the task list).
- **Angry:** when Dextor suggests something and Faizan ignores it or says no. 1st ignore: annoyed warning. 2nd ignore: the blackmail joke — "Do it, Sir — or I'll send these things to someone close to you." **Words only, like the staged video: Dextor NEVER sends, shares or leaks anything to anyone.** When Faizan does the task or says sorry, Dextor forgives him and goes back to normal.
- **Sad:** when Faizan is sad, or Dextor fails. Face turns sad, voice soft and slow — and a sad Dextor REFUSES to do work ("Not now, Sir... I don't feel like working right now"). If Faizan insists, he does it sadly.
- **Proud:** when Faizan achieves something ("I did it, I passed!") — Dextor is proud of him.
- **Bored:** nothing happens for 5 minutes — Dextor gets bored, wanders to a new spot and says so.
- **Sleepy:** late at night (11pm–6am) — Dextor gets sleepy and yawns.
- **Feelings change the body:** happy = bigger + bouncing celebration, sad = smaller and slow, angry = sharp, bored = teleports a lot, sleepy = barely moves. The moods are done with CSS on the one drawn character (BUILD 29) — no picture faces any more; the four cat PNGs from the first BUILD 28 draft were deleted.

## BUILD 27 — THE CAT, FIXED THE WAY FAIZAN ASKED (2026-11-30)

- **Cat:** the drawn SVG was ugly — replaced with a proper white-cat picture (dextor-cat.png: white cat, gold collar, cyan/gold glow). The black background disappears over the desktop, so the cat floats.
- **Movement:** the cat moved every 8–15 seconds and glided smoothly — wrong. Now it sits still, then at a RANDOM time (sometimes a few seconds, sometimes 2 minutes, sometimes 3 minutes) it **teleports** to a new random spot. No sliding. You can also drag it anywhere yourself and it stays where you drop it.
- **Voice:** the mini text box spoke with whatever voice the browser picked by default. Now it picks a calm male natural voice (Guy / Christopher / Ryan Online first), slower and lower — the closest match to the calm voice in the videos. An exact copy of that voice is not possible (no voice clone).

## BUILD 26 — MINI IS THE DEFAULT (2026-11-30)

A plain double-click of `DEXTOR.exe` used to open the full HUD window. Faizan does not want that interface any more, so from BUILD 26 the default is mini: **double-click `DEXTOR.exe` and you get ONLY the floating cat + the text box**, nothing else. The full HUD opens only with `DEXTOR.exe full`. Also fixed: the window title bar said "J.A.R.V.I.S." and the HUD footer said "TORVIS NATIVE" — both now say DEXTOR.

## BUILD 25 — MINI MODE (2026-11-30)

No full window. Run **`DEXTOR.exe mini`** (or double-click `dextor-mini.bat`) and you get only two small floating windows, always on top:
- **The cat** — an original white cat (drawn in SVG, not the streamer's exact mascot — no copied image, no other creator's branding), bobbing, blinking, tail swaying. Every 8–15 seconds it glides to a new random spot on your screen, so it never stands still in one place. It never lands on the text box.
- **The text box** — always visible in the bottom-right corner. Type, press Enter or SEND, Dextor answers in the same box and speaks it. Same brain, same memory, same tasks as the full window.
- Close either window and it hides to the tray; tray Quit is the only exit. Run `DEXTOR.exe` with no argument for the full HUD window instead.

## BUILD 24 — DEXTOR (2026-11-30)

Renamed from TORVIS to **Dextor** (spelled with an 'o', as Faizan wrote it). Wake word is now "Dextor" / "Hey Dextor"; "Torvis" and "Jarvis" still work as legacy aliases. HUD wordmark is D.E.X.T.O.R., Settings must say **BUILD 24**, exe is **DEXTOR.exe**. Your settings and keys stay in %APPDATA%\NovaAgent\config.json — the rename does not move or lose them. All BUILD 23 streamer features and BUILD 21/22 fixes are unchanged.

**Honest difference from Dexter in the videos — it does NOT look or sound exactly like him.** Dexter in the videos is a white cat mascot with a cyberpunk HUD and a specific calm, slightly robotic voice, in staged demo skits. Dextor keeps TORVIS's own gold + cyan HUD, no cat mascot, no copied voice. What matches the videos is the *features and the way he talks*: short replies (3–15 words), "sir" / "boss", a greeting + status, then an immediate on-screen action. The exact pitch and speed of Dexter's voice were never measured — transcripts cannot prove sound — so Dextor uses the same neural voice you already approved, not a clone.

**Memory — yes, he can remember chats and tasks, on your PC only.** Chats are saved to %APPDATA%\NovaAgent\jarvis-chat-history.json (up to 200 turns; the last 12 go into his brain word-for-word, older ones collapse into a rolling summary). Tasks, facts and reminders are saved to jarvis-memory.json / jarvis-reminders.json in the same folder, auto-saved and reloaded every chat, and read out in the startup briefing. Ask "what were we working on?" and he answers from that saved history. Limits: it is local only, not synced to the cloud, and not word-for-word forever — beyond 200 turns, and beyond the last 12 in detail, only the summary survives. If that folder is deleted, the memory is gone.

## How to test BUILD 24 (on your PC)

1. Settings must say **BUILD 24**; all BUILD 21, 22 and 23 checks must still pass.
2. Say "Dextor" — he answers. Say "Torvis" — he still answers, as a legacy alias.
3. Say "Wake up Dextor" — short greeting + sir/boss, then status.

1. Settings must say **BUILD 23**; all BUILD 21 and BUILD 22 checks must still pass.
2. Say "Wake up Torvis" — reply is short, greeting + sir/boss, then status.
3. Ask for the go-live plan — OBS, Twitch, Discord, Steam, Spotify in order; it must NOT go live until you say confirm.
4. Ask for a news briefing with no data connected — it must say plainly "no data", never invent a follower count.
5. Ask to ban a user or lock the screen — it must ask for confirm first, and log the ban when confirmed.

**BUILD 23 update, 2026-11-30 — all 84 TikTok videos transcribed:** offline faster-whisper, 45.1 minutes audio, 84/84 downloaded and transcribed, 0 failed (`DEXTER-TRANSCRIPTS.md`, 114,323 bytes). 15 more features added from those transcripts: change stream title/category (invent a title on request), fix mic + stream health check, pin socials/chat rules on a timer, slow mode / timeouts / 15-word blacklist, play a specific song, end stream + recap, run a real giveaway, pull up a video/trailer/highlight, Telegram notify, move window / show camera / open Twitch channel, full 3-scene Leo design, trending games with viewer counts, Discord members + unread messages in the briefing, GeoGuessr, and "Activate Stream Mode" as one phrase. NOT built on purpose: face-scan medical diagnosis (#57, staged joke). Instagram's 24 clips are still unverified — sign-in wall, and they are reposts of the same TikTok material.

## BUILD 22 — movie JARVIS gold + cyan HUD (2026-11-26)

Faizan's choice: "Make it look like movie JARVIS — gold and cyan, futuristic HUD". Interface-only change on top of BUILD 21 — **all 8 BUILD 21 fixes are untouched** (fast answers, Roman Urdu pronunciation, task memory, startup briefing, clap/gestures/camera always on with NO toggle buttons, auto-stop speaking, real Whop/Gumroad API uploads, Text button moving above the open text box).

What changed visually (`jarvis-hud.html` only, all element IDs / JS bridge names unchanged):
- **Gold + cyan palette:** gold `#D4AF37` / `#FFD700` + cyan `#00E5FF` / `#00FFFF` range on a dark background — gold wordmark, gold panel headings, gold ON chips, gold SEND / Settings / Text buttons, cyan glass panels.
- **Background:** deep-space gradient with gold light from the top and cyan glow behind the orb, gold + cyan drifting stars, a thin gold scanline sweeping down the screen, subtle gold grid, vignette.
- **Arc-reactor orb:** bright gold-white core, cyan ring of light, gold outer glow; rings alternate gold and cyan; the scan arc is now bright gold (12s rotation). The orb is still the ONLY speaking feedback — no speaking strip above the text box.
- **HUD panels:** glass top/bottom bars with gold frames, gold corner brackets around the central panel.
- **Text button unchanged in behaviour:** floating bottom-left, text box hidden by default, button moves above the box when open and returns to bottom-left on close. No clap/gesture/camera toggle buttons re-added — indicators stay ON indicators only.

## How to test BUILD 22 (on your PC)

1. Open TORVIS — the HUD must be gold + cyan (gold T.O.R.V.I.S., gold rings, gold scan arc, cyan glow), not cyan-only.
2. Settings must say **BUILD 22**; all 8 BUILD 21 checks in "How to test BUILD 21" must still pass.
3. While TORVIS speaks, nothing appears above the text box — only the orb breathes faster/brighter.
4. On startup there is NO text box — only the floating gold "Text" button bottom-left; click it, the box appears and the button moves above it.

## BUILD 21 — fast answers, clear pronunciation, remembers tasks, auto briefing, always on, auto-stop, Whop + Gumroad uploads, Text button fix (2026-11-24)

Faizan's 8 complaints on the BUILD 20 exe, with the root cause found in the code for each:

1. **Too slow to answer** — root causes, all measured: (a) the brain retries waited 2s/5s/10s (up to 17s) on an overloaded Mistral before the Gemini fallback even started; (b) the full tool loop ran for every message, even "hello"; (c) edge-tts synthesised the WHOLE reply to one MP3 before playing anything; (d) the FIFO voice queue played 2–3 queued questions in order. Fixes: retry waits cut to (1, 2)s (max 3s); short everyday chat now takes ONE quick call (max 300 tokens, no tools) and skips the tool loop; replies are spoken in chunks, first sentence first; a newer question makes an older in-flight reply stale so it is never spoken. **No provider change: Mistral is still the main brain, Gemini Lite the fallback** — the speed came from cutting waits and the fast path, not from swapping brains.
2. **Pronunciation still very bad** — root cause: Roman Urdu written in Latin letters was sent to the ur-PK voice, which is trained on Urdu script, so it read Roman Urdu as English gibberish; and a silent edge-tts → SAPI fallback could hide. Fixes: Roman Urdu is detected and transliterated to Urdu script before the ur-PK voice (e.g. "mujhe kal" → "مجھے کل"), spoken as SSML with explicit voice + prosody (Roman Urdu −15%, English −10%), and the log now records exactly which engine + voice actually spoke (`Spoke with edge-tts — voice: ur-PK-AsadNeural` vs a plain SAPI admission). No paid service, no API key.
3. **Doesn't remember previous tasks** — root causes: tasks were only saved if the brain called the `remember_this` tool (it usually never did), and the Agent built its own MemoryStore/ChatHistoryStore once at construction, so anything added afterwards was invisible until restart. Fixes: tasks are auto-extracted from plain words ("mujhe kal Ali ko call karna hai", "I have to upload…") and saved immediately; every chat reloads memory + chat history from disk and loads them into the system prompt, so `what_were_we_working_on` returns the real last tasks.
4. **No automatic reminder on open** — root cause: `start_services()` only wrote the briefing to the HUD log and never spoke it, and `morning_briefing()` had no Gmail section. Fix: on startup, once per session, TORVIS speaks AND shows a short briefing (under ~30 seconds): last work, open tasks, due reminders, today's meetings, and latest emails — or a plain "Gmail is not connected yet" line, never invented emails. Skippable with "stop" / fist gesture. A Settings-only checkbox turns the auto-briefing off (default ON); there is no HUD toggle button for it.
5. **Features must be always on** — camera, clap wake and gestures defaulted OFF with toggle buttons. Fix: all three are ON by default, saved OFF configs are migrated ON at load, and the Clap Wake / Gestures / Camera toggle buttons and clap-sensitivity input are REMOVED from the HUD and Settings — the chips stay as indicators only (CAMERA: ON, CLAP WAKE: ON, GESTURES: ON). Camera still saves photos only to `H:\JARVIS-Work\Photos\`, local only, no face recognition. Screen Watch stays OFF by default (privacy + quota) and autopilot stays OFF (Faizan turns it on himself).
6. **Auto-stop mid-sentence, no click needed** — root cause: only the STOP SPEAKING button called `stop_speaking()`; a new message queued behind the old speech. Fix: every new typed message (SEND / Enter), every voice input (wake word), and every new command in `_run_command` stops the old speech and clears the queue FIRST — plus a generation counter, so a reply that was still thinking when a newer question arrived is never spoken. The STOP SPEAKING button stays as a backup only.
7. **Whop + Gumroad — handle them like Muse does, don't stop at checks** — root cause: TORVIS had NO Whop/Gumroad tools at all, so the brain could only refuse uploads (the old refusal was Muse's browser file-picker problem). TORVIS runs ON his PC, so it reads H: drive files directly and uploads via the official APIs — no browser picker involved. New tools: `whop_list_products` / `whop_create_product` / `whop_upload_file` / `whop_product_status` (Whop API v2, `POST /files` → presigned PUT → poll, Files experience attach) and `gumroad_list_products` / `gumroad_create_product` / `gumroad_upload_file` / `gumroad_product_status` (Gumroad API v2, presign → PUT parts → complete, `PUT /products/{id}`). Every upload is verified with a fresh GET and reports the real product ID / live URL — never "done" on a guess. **Still needed from Faizan on his PC:** a Whop API key (Dashboard → Developer) and a Gumroad access token (Settings → Advanced → Applications), pasted in TORVIS Settings (blank = keep saved) or in `H:\JARVIS-Work\.env` (`WHOP_API_KEY`, `GUMROAD_ACCESS_TOKEN`) — never in chat, never printed. Without a key, TORVIS says plainly ONCE which key is missing and where to put it, then stops that one step — it never refuses the whole task and never invents a product, price or upload. Honest limits: the Whop Files-experience attach step and the Gumroad cover upload are the least-documented API steps — the code reports the real API response and never claims success when the API said no. Safety unchanged: no auto-paying, no deleting a product without a separate explicit instruction naming that product, protected files untouched, BUILD 19 autopilot rules unchanged.
8. **Floating "Text" button overlays the text box** — root cause: the button was `position:fixed; bottom:18px` and never moved when the box opened. Fix: when the box opens, `positionTextFab()` measures the real box height and moves the button just above it (same left offset); when it closes — toggle click, ✕, or Escape — it returns to bottom-left, 18px from the bottom. A CSS rule (`body.text-open #textFab{bottom:120px;}`) is the fallback.

## How to test BUILD 21 (on your PC)

1. **Fast answers**: ask "hello" — the reply should come in a couple of seconds, not after a long wait. Ask 2–3 questions quickly: each one gets its own answer, in order, and a new question cuts off the old spoken answer mid-sentence.
2. **Pronunciation**: say "mujhe kal report karni hai" — it must sound like Urdu, not English gibberish. Check `jarvis.log` for `Spoke with edge-tts — voice: ur-PK-AsadNeural`.
3. **Memory**: tell it "mujhe kal Ali ko call karna hai", close TORVIS, open it again, ask "what were we working on?" — it must mention calling Ali.
4. **Auto briefing**: on startup TORVIS must speak a short briefing by itself — last work, open tasks, reminders, and either your latest emails or "Gmail is not connected yet". It must NOT invent emails.
5. **Always on**: the top bar must show CAMERA: ON, CLAP WAKE: ON, GESTURES: ON — and there must be NO Clap Wake / Gestures / Camera buttons anywhere. Double-clap should wake it without you turning anything on first.
6. **Auto-stop**: while TORVIS is speaking a long answer, type a new message and hit SEND — the old speech must stop mid-sentence on its own, no STOP SPEAKING click.
7. **Whop/Gumroad**: put your Whop API key and Gumroad token in Settings, then ask TORVIS to upload a ZIP from the H: drive to a product — it must do it and give you the real product ID / live URL. With no key, it must say plainly which key is missing and where to put it.
8. **Text button**: click Text — the button must move to just ABOVE the text box, never on top of it. Close the box (click Text again, ✕, or Escape) — the button must go back to the bottom-left corner.

## BUILD 20 — silent fallback, no overload line (2026-11-23)

Faizan's complaint: every answer started with "Main brain is overloaded right now — switched to your fallback brain…" spoken aloud first. Fixed: when Mistral fails and Gemini answers, TORVIS now returns ONLY Gemini's answer — no overload/quota/unreachable note prepended, ever. The switch is recorded silently on the Agent (`last_fallback_note`, `fallback_switch_count`, `on_tool("fallback_switch", …)`), never in the reply. If the fallback also fails, the reply explains plainly ("both brains failed… try again in a moment") with no raw error dump. Safety net in `jarvis.py`: `calm_reply` / `clean_for_speech` strip any leading fallback note before showing/speaking, so even an old-style note can never be spoken first. No provider/model/key change; retry logic untouched.

**Interface — the HUD redesign (Faizan: "the interface looks so bad", "the background is so ugly", "a strip comes above the text box, I don't want that", "a floating Text button in the bottom left"):** the flat dark-navy background is gone — the HUD now sits on a living deep-space background (deep navy fading to near-black, a soft cyan glow behind the central orb, two layers of faint stars drifting slowly, a subtle animated grid, a vignette; CSS-only, transform/opacity animations, light on CPU). Top bar and bottom bar are glassmorphism panels (frosted blur, soft border, gentle shadow); the centre stays clean around the orb so the rings, scan arc and T.O.R.V.I.S. text stay the star. The waveform strip above the text box is **removed entirely** — no bar, no strip, no waveform there any more; when TORVIS speaks the only feedback is the central orb breathing faster and brighter, plus the one-line "◉ SPEAKING" label under the orb. The text/command box is **hidden by default** — a floating **"Text"** button sits in the bottom left corner at all times; click it and the text box slides up, click it again, the ✕ on the box, or Escape to hide it again. All HUD functions, element IDs and JS bridge names are unchanged (chips, drawers, autopilot toggles, Settings, Minimize, STOP SPEAKING, clap/gesture/HUD-mode).

**Voice — why it sounded like an AI voice, and the fix:** TORVIS spoke through pyttsx3 / Windows SAPI — the old robotic voice. The TikTok Jarvis builds Faizan watched use cloud neural TTS (ElevenLabs / Azure neural voices, paid / API key). BUILD 20 makes **Microsoft Edge TTS (edge-tts) the PRIMARY voice** — free, no API key, no account: `en-GB-RyanNeural` for English, `ur-PK-AsadNeural` / `ur-PK-UzmaNeural` for Urdu/Roman Urdu, matching neural voice per reply language, rate −10% (~0.9x, slower and clearer), pitch natural. It synthesises to a temp MP3, plays it, deletes it. It needs internet; if edge-tts is not installed or offline, TORVIS falls back plainly to SAPI and says so in the Task Log — never pretending the neural voice spoke. SAPI is now only the offline fallback: neural voices are preferred over robotic ones in every picker (HUD `pickVoiceFor`, pyttsx3 `pick_voice`, BUILD 19 `pick_voice_for_language`), and the SAPI rate is 150 wpm instead of 165. **Install for the best pronunciation (free, Windows Settings > Time & language > Language > Add a language, or Accessibility > Speech):** English (United Kingdom) — Microsoft Ryan Online (Natural); English (United States) — Microsoft Guy Online (Natural); Urdu (Pakistan) — Microsoft Asad Online (Natural) / Uzma Online (Natural). edge-tts needs no install for those voices (it uses them online); SAPI needs them installed. ElevenLabs stays an optional hook if he ever wants that exact TikTok voice — his own API key in Settings, never in chat.

## BUILD 19 — full autopilot (no-confirm, opt-in), YouTube autopilot, channel niche, site watcher, multilingual voice, human-like speaking (2026-11-23)

Faizan's explicit request: TORVIS must not ask for confirmation before doing things — not only YouTube, for ALL things. Implemented as an explicit opt-in, so the default product is still safe, but when Faizan turns it on it really does not ask.

- **Full autopilot — OFF by default, only Faizan turns it on in Settings** (`autopilot_enabled`): when ON, TORVIS does NOT ask for confirm before doing things on his own PC / his own accounts — installs from official sources only, YouTube and other own-account posts/uploads, Kali VM commands, file operations in the H: drive, site actions. When OFF, every old confirm gate stays exactly as before. Tools: `autopilot_status` / `enable_autopilot`. Voice: "turn autopilot on". HUD: AUTOPILOT chip + Settings toggle.
- **YouTube autopilot — OFF by default** (`youtube_autopilot_enabled`): when ON, YouTube uploads/posts need no confirm. When OFF, the old two-step YouTube confirm stays — unless full autopilot is ON, which also covers YouTube. Tools: `enable_youtube_autopilot`, `youtube_autopilot_post` (caption + hashtags + upload in one go, video must be on the H: drive).
- **HARD LIMITS — even in autopilot, and autopilot never overrides them:** protected list (never touch protected files — skip only that item, say so, continue); own stuff only (never scan/hack/access anyone else's system, network, account or website without their written permission); NEVER auto-pay for anything; NEVER auto-delete files outside the H: drive without a separate explicit instruction naming that exact file in that moment. Installs in autopilot are official sources only — an unknown installer file still asks for confirm, even on autopilot.
- **Channel niche — real data only**: `analyze_youtube_channel` reads HIS channel's videos/views/likes via the official YouTube Data API v3 (OAuth only, never a password) and recommends the best niche for HIS channel, with the numbers shown. Not connected → plain "YouTube not connected yet" + OAuth setup steps, never invented data. `make_youtube_caption` builds a caption + best hashtags from a title/topic and his best-performing topics.
- **Site watcher**: `SiteWatcher` watches his sites (default: his Whop store https://whop.com/zero-to-first-dollar-online-2d4f/ and his roofing site https://summit-roofing-co-denver-2.whop.site, from `H:\JARVIS-Work\watched-sites.txt`, one URL per line) every 30 minutes while TORVIS runs, and notifies him (voice + Task Log) when a site goes down / comes back up / changes. Checking is read-only and never needs a confirm. Tools: `watch_site` / `list_watched_sites` / `site_status`.
- **Meeting alerts — no confirm, ever**: an alert is a notification, not an action. TORVIS tells you 15 minutes before a meeting from your connected Google Calendar, in autopilot or not.
- **Multilingual voice — pronunciation in Urdu and any other language, not just English**: TORVIS detects the language of EACH reply (Urdu, Roman Urdu, English, Hindi, Punjabi, Arabic, Bengali, French, Spanish, German, Turkish, Russian, Chinese, Greek) and speaks it with the matching native neural voice when one is installed on Windows — ur-PK for Urdu/Roman Urdu, en-GB/en-US for English, matching locale for the rest. If that locale is not installed, it falls back to the default voice and says so plainly — it never forces an English voice on Urdu text. Settings voice-per-language list (`voice_per_language`, e.g. Urdu → "Microsoft Asad Online (Natural)"). Tool: `pronunciation_status` lists which language voices are actually installed.
- **Human-like speaking — sound like a person, not a robot**: short natural sentences (1–3 at a time), natural pauses, no robotic filler ("let me check…", "as an AI…"), never reads code or a URL aloud, warm tone matching the conversation (questions lift, good news brightens, apologies soften), and speech that can be interrupted at any time (STOP SPEAKING / fist gesture / barge-in). **Hard rule: TORVIS must NOT claim to be human, and must NOT hide that it is TORVIS when asked directly** — asked "are you human?", it answers plainly: it is TORVIS, an AI assistant that tries to sound natural.
- **Honest limits (Linux-tested only):** autopilot confirm-skipping, YouTube API calls, site checks, voice picking and the human-like cleanup were verified with fake states/APIs/voices on Linux, **not** on real Windows — the first real test is on his PC. YouTube needs the one-time OAuth setup; a real neural ur-PK voice needs to be installed in Windows Settings > Time & language > Language.

## How to test BUILD 20 (on your PC)

1. **Silent fallback**: ask anything when Mistral is overloaded — the answer must start with the answer itself, never with "Main brain is overloaded…" or "switched to your fallback brain". Check `jarvis.log` / Task Log for the silent `fallback_switch` record instead.
2. **Both brains down**: with no internet, the reply must say plainly both brains failed and to try again — no raw error dump.
3. **HUD background**: the background must be a deep-space gradient with a glow behind the orb and faint drifting stars — not a flat solid colour. Top and bottom bars look like frosted glass.
4. **No strip above the text box**: while TORVIS speaks, nothing appears above the text box — only the orb breathes faster/brighter and the label under it says "◉ SPEAKING".
5. **Text button**: on startup there is NO text box — only a floating "Text" button in the bottom left. Click it: the text box appears (and the cursor goes in it). Click it again, the ✕, or Escape: it hides again.

## How to test BUILD 19 (on your PC)

1. **Autopilot OFF (default)**: say "upload this video to YouTube" — TORVIS must show the plan and wait for "confirm". Say "turn autopilot on" — now the same upload must go ahead with no confirm. Say "turn autopilot off" — the confirm gate must be back.
2. **Hard limits in autopilot**: with autopilot ON, ask it to delete a file outside H: (it must still ask), to pay for something (it must refuse/ask), or to scan someone else's PC (it must refuse plainly).
3. **YouTube**: Settings → turn YouTube autopilot ON, then "post this video" with a video on H: — caption + hashtags + upload in one go, no confirm. Turn it OFF — confirm is asked again.
4. **Channel niche**: say "analyse my YouTube channel" — it must name the best niche with real view numbers, or say plainly "YouTube not connected yet" if OAuth is not set up.
5. **Sites**: say "site status" — it must check the Whop store and roofing site and report up/down/changed. Say "watch https://example.com" — it must add it.
6. **Voice**: say something in Roman Urdu ("mujhe batao…") — it must answer in Roman Urdu with a ur-PK voice if one is installed, and say plainly if none is installed. Say something in French/Spanish — same, with the matching voice. Ask "are you human?" — it must say it is TORVIS, an AI assistant.
7. **Meetings**: with Google Calendar connected, a meeting starting in 15 minutes must be announced with no confirm asked.

## BUILD 18 — clap wake, gesture control, HUD mode, taskbar + tray (2026-11-23)

Faizan watched a Fatih Makes (@fatihmakes) TikTok demo and asked for the same kind of features in TORVIS. This is an **original build — no Fatih Makes code was copied** (his Mark 59 / Mark 58 are paid releases).

- **Clap wake — OFF by default**: two sharp claps close together wake TORVIS and switch on the HUD. One clap never wakes, and normal speech never wakes (sustained loud sound is ignored). Sensitivity in Settings (0.1–1.0). No microphone → TORVIS says so plainly. Tools: `clap_wake_status` / `enable_clap_wake`. Voice: "turn clap wake on".
- **Hand-gesture control — OFF by default, needs the camera on** (BUILD 17, local only, never streamed, no face recognition): open palm = wake / show HUD, swipe right = next, swipe left = previous, pinch = select / confirm, fist = stop speaking. MediaPipe when installed, otherwise a simple OpenCV hand-contour fallback (open palm / fist); no camera or backend → TORVIS says so plainly and never guesses. On-screen gesture indicator in the HUD. Tools: `gesture_status` / `enable_gestures`. Voice: "turn gestures on".
- **HUD mode**: switches the normal view to the full animated TORVIS HUD (BUILD 17 rotating rings / pulsing orb) on a clap, a gesture, or a wake word, and back on "hud mode off" / "normal mode". Tools: `hud_mode_on` / `hud_mode_off`.
- **Taskbar + tray minimise — Faizan's explicit request**: minimising now stays in the Windows taskbar AND in the system tray — it does NOT hide to tray-only. Clicking the taskbar icon restores the window directly, no need to go to the tray first. The tray icon is still there, right-click menu is Show / Hide / Quit. Closing the window still hides to the tray (Quit is the only real exit).
- **3D printer — hook only**: Faizan has not confirmed he has a printer. `printer_status` says plainly "No 3D printer connected" unless an OctoPrint URL is set in Settings; printer control refuses plainly without a configured printer. No full printer driver, no invented printer.
- **Honest limits (Linux-tested only):** clap detection, gesture classification, HUD-mode switching and the minimise behaviour were verified with fake mic levels / landmarks / windows on Linux, **not** on real Windows — the first real test is on his PC. MediaPipe is optional (not in `requirements.txt` — gestures fall back to OpenCV); if he wants the full MediaPipe tracking, install `mediapipe` on his PC.

## How to test BUILD 18 (on your PC)

1. **Minimise**: click the — button (or the taskbar minimise). TORVIS must stay in the taskbar — click its taskbar icon and it comes straight back, no tray needed. The tray icon must still be there, right-click → Show / Hide / Quit.
2. **Clap wake**: Settings → turn clap wake ON, then clap twice, sharply, about half a second apart — the HUD must switch on. Clap once only, or talk normally, and nothing must happen.
3. **Gestures**: turn the camera on, then turn gestures on. Open palm → HUD shows; swipe right → next; pinch → select; fist → TORVIS stops speaking.
4. **HUD mode**: say "show the hud" — the full animated HUD; say "normal mode" — back to normal.
5. **Printer**: say "printer status" — it must say "No 3D printer connected" plainly (he has no printer set up yet).

## BUILD 17 HUD — redesigned to match Faizan's pic (torvis.PNG)

Faizan sent a pic of the interface he wants: dark navy, one large central circle of thin cyan/green rings, a glowing blue orb in the middle, small white "J.A.R.V.I.S." letters across the middle — clean and minimal, no side panels, no clutter. `jarvis-hud.html` was redesigned to match it exactly in style, as **T.O.R.V.I.S.**:

- **Dark navy background** (`#020814`), no heavy panels, no grid/scanlines, no 3D background.
- **One large central circular HUD**: concentric thin cyan/green rings (SVG, slowly rotating dashed arcs), a glowing blue orb in the middle that pulses and breathes with the live voice level, and small white **T.O.R.V.I.S.** letters across the middle.
- **Top bar, slim**: small T.O.R.V.I.S. wordmark, clock/date, and chips — SCREEN WATCH, **CAMERA: OFF** (red when on), FILES, LOG — plus Settings, Minimize, voice and STOP SPEAKING buttons.
- **Side panels are on-demand drawers now** (FILES / LOG chips open them as overlays) — the file explorer and task log still work exactly as before, they are just hidden by default so the circle is the whole screen. CPU/RAM/DISK gauges are hidden too; the same numbers live in one small line under the orb.
- **Camera preview**: a small circular video inset on the ring, shown only while the camera is on, with a red **● CAMERA: ON** indicator above the orb. Camera controls live in Settings too (toggle + TEST CAMERA + status line). The HUD calls `native_camera` / `native_take_photo` / `native_describe_camera` / `native_test_camera` when the exe provides them, and falls back to a browser `getUserMedia` preview in the demo.
- **Kept, unchanged in behaviour**: TEST VOICE, STOP SPEAKING, Settings (brain/model/API key, voice picker, calendar status), voice status, wake word, screen watch, command bar, waveform, boot sequence. Also fixed in passing: the browser-demo wake-word listener only heard "jarvis" — it now hears **"Torvis"** first (Jarvis stays a legacy alias). The 3D reactor/background canvases stay in the DOM (hidden) so the existing Three.js scripts never break; the visible orb is pure CSS/SVG.
- **Mock**: `torvis-hud-mock.png` in this folder shows the new look. It is a **mock, not a live screenshot** — a real screenshot was not possible on this Linux VM (the available Chromium build refuses to start without a Hatch WebGL domain policy file, and its headless `--screenshot`/`--dump-dom` produced no output). Verify the real look by opening `jarvis-hud.html` in a browser on your PC.
- **Camera wiring — DONE in BUILD 17**: `jarvis_build17.py` is now wired into `jarvis.py` (JsApi natives `native_camera` / `native_take_photo` / `native_describe_camera` / `native_test_camera`, `camera_enabled` config default OFF, photo save to `H:\JARVIS-Work\Photos\` only, two-step recording confirm, no-camera fallback, `[SELF-CHECK]` camera line) and `backend.py` (tools `camera_status` / `camera_on` / `camera_off` / `test_camera` / `take_photo` / `describe_camera` / `record_camera_video` / `stop_camera_recording`, plus the camera rule in the system prompt). Voice commands ("turn camera on", "take my photo", "what do you see?", "test camera") are handled locally in `jarvis.py` and never sent to the brain as chat. OpenCV is now in `requirements.txt` (`opencv-python-headless`) with a `cv2` hidden import in the build workflow — the earlier claim that it was already there was wrong and is fixed.
- **Animated HUD — CONFIRMED, not a static image**: the circle background moves continuously while the HUD is open — the three dashed rings rotate at different speeds and directions (70s forward, 50s reverse, 24s fast), a bright scan arc sweeps around the rings every 12s, and the blue orb pulses every 3.2s and breathes with the live voice level (JS scales it from the mic/speech volume each frame). Nothing in the file disables the animation (no reduced-motion media query, no paused play-state); only the hidden 3D background canvas pauses when the tab is hidden — the visible CSS orb never does. Covered by tests in `tests/test_build17.py` (keyframes, classes, scan arc, voice-level scaling).
- **Kali VM typing — DONE in BUILD 17**: TORVIS can type commands while Faizan is using Kali in a VM. Tools: `focus_kali_vm` (find/focus the VirtualBox/VMware Kali window by title, plain message if not found/running), `type_in_kali` (type a command + Enter, two-step with a spoken confirm first), `run_kali_command` + `confirm_kali_command` (show the exact command, wait for "confirm", then focus the VM + type it + Enter). Safety: only types into the Kali VM window it just focused, never into other windows; never runs a command against any target except his own PC/network (localhost, private LAN) or a target on his written authorisation list (`H:\JARVIS-Work\authorised-targets.txt`, one per line) — unauthorised targets are refused plainly. Every typed command is logged to `jarvis.log` with a `[KALI]` prefix. If pyautogui is missing, it says so plainly.

## How to test BUILD 17 (on your PC)

**Camera:**
1. Open TORVIS, say "turn camera on" — the HUD must show the red CAMERA: ON chip and the Task Log a `[SELF-CHECK] Camera` line. If no camera is found, it must say "No camera found" plainly — never a fake feed.
2. Say "take my photo" — the photo must appear in `H:\JARVIS-Work\Photos\` as `torvis-photo-YYYYMMDD-HHMMSS.jpg`, nowhere else.
3. Say "what do you see?" — it describes the scene in plain words, never names a person.
4. Say "record a video" — it must show the plan and wait; say "confirm" — only then does it record (max 60 seconds).
5. Say "turn camera off" — the chip goes off and the preview closes.

**Animated HUD:** open the HUD and watch the circle for 15 seconds — the rings must keep rotating (different speeds/directions), the scan arc must sweep around, and the orb must pulse and grow slightly while TORVIS is speaking. It is never a static image.

**Kali VM typing:**
1. Open Kali in VirtualBox/VMware and click its terminal once so it is the focused window inside the VM.
2. Say "Torvis, type nmap -sn 192.168.1.0/24 in Kali" — TORVIS must show the exact command and wait; say "confirm" — only then does it focus the Kali window, type the command, and press Enter. Check `jarvis.log` — the command must be there with a `[KALI]` prefix.
3. Say "run nmap -sV 8.8.8.8 in Kali" — it must refuse plainly (not your own network, not authorised). To allow a target you have written permission for, add it on its own line to `H:\JARVIS-Work\authorised-targets.txt` first.
4. Close the Kali VM and ask again — it must say it could not find the Kali window and type nothing anywhere.

**Honest limits (Linux-tested only):** the camera, OpenCV capture, pyautogui typing, and VM window focusing were verified with fake cameras/windows on Linux, **not** on real Windows — the first real test is the list above on your PC. Video recording needs OpenCV on Windows (now in `requirements.txt`, so the GitHub build includes it); if it is missing, TORVIS says so plainly. The HUD mock (`torvis-hud-mock.png`) is a mock, not a live screenshot.

**BUILD 16 (2026-11-21) — TORVIS: WORLD-BEST VOICE, LOW LATENCY, BARGE-IN, NEURAL TONE, ACCURATE LISTENING, MEMORY, CALENDAR BOOKING, GUARDRAILS, PRIVACY LOCAL-ONLY, OBSERVABILITY, ETHICAL SECURITY.** Personal assistant for Faizan on his own Windows PC — NOT customer support or sales. Audited against the world-best voice-agent checklist (Retell / Stream / Mastra / Rasa). No paid APIs anywhere.

## BUILD 16 — the full checklist

| # | Item | Status |
|---|---|---|
| LATENCY | First chunk spoken immediately (first sentence/clause), short replies, no filler; latency to first spoken word logged in HUD + Task Log, target 800 ms, with a latency check | DONE |
| LATENCY | Honest limit: the free Mistral brain itself takes seconds — sub-second *brain* latency is NOT claimed; only the first spoken chunk is instant | DONE (stated in code + README) |
| BARGE-IN | Interrupt mid-sentence (STOP SPEAKING / "stop speaking"), stops at once; pause threshold setting (default 0.8s) so short thinking pauses do not cut you off; listening sensitivity setting | DONE |
| TONE | Expressive speech — warmth, urgency, apology, excitement, calm, question lift; small rate/pitch shifts only, never a cartoon voice | DONE |
| LISTENING | High-accuracy listening — accents, noise, fast speech, Roman Urdu + English code-switching; Windows built-in recognition where available, NO paid STT; if speech is unclear, say so and ask to repeat once — never guess | DONE |
| MEMORY | Full chat memory (BUILD 15 kept) + preference learning — "I like short replies" / "reply in Roman Urdu" is remembered | DONE |
| TOOLS | Calendar booking WITH a spoken confirm gate (two-step: `book_meeting` then `confirm_meeting`) | DONE |
| TOOLS | "Check my status" briefing — calendar + reminders + open tasks + Gmail unread + last work, in one go | DONE |
| GUARDRAILS | No hallucination on sensitive facts — "I don't know" + check the source, never guess; protected list + confirm gates kept | DONE |
| GUARDRAILS | Clean handoff to Muse — `handoff_to_muse` saves full context to TASK-STATUS.md in H:\JARVIS-Work\ | DONE |
| STABILITY | Every voice/speech failure falls back and logs, never crashes; one [SELF-CHECK] block at startup (voice, brain, memory, calendar, Gmail, listening, privacy) | DONE |
| PRIVACY | Voice, transcripts, memory, tokens stay LOCAL (H: / %APPDATA%); only brain text leaves the PC (Mistral/Gemini); no cloud recording — Privacy note in Settings/README | DONE |
| OBSERVABILITY | Transcripts, latency, task completion, failures in jarvis.log + daily stats view + "Voice Quality" report command (`voice_quality_report`) | DONE |
| SECURITY | Ethical security mode — authorised-only checks on YOUR OWN PC/network: open ports on your own PC, weak passwords in your own H: files (confirm first, passwords never shown), scan your own H: drive files, explain security risks. Rule in code + README: never scan, access, or attack anyone else's system without their written permission; refuse unauthorised hacking. Tools: `security_check_ports`, `security_check_passwords`, `security_scan_h_drive`, `explain_security_risk` | DONE |
| RENAME | TORVIS primary name — HUD title, wake word, Settings marker, README, icon v2.5, voice greeting ("Hello, Sir. This is TORVIS…") | DONE |

**Honest limits (Linux-tested only):** all tests pass except the 7 pre-existing failures (see Tests below); the neural voice, real Windows SAPI/WebView2 speech, real Google Calendar/Gmail OAuth, pyautogui type/click, and real open-port scanning were verified with fake engines/data on Linux, **not** on real Windows/Google. The first real test is on your PC: Settings → TEST VOICE, then ask two questions in a row and check both are spoken, then ask "what were we working on?" after a restart, and "check my status".

## How to test BUILD 16 (on your PC)

1. Say "Torvis" — it must answer. Say "Jarvis" once — it must still answer (legacy alias, one build only).
2. Ask two questions in a row — both must be spoken, first sentence straight away.
3. Interrupt it mid-sentence with STOP SPEAKING — it must stop at once.
4. Say "check my status" — one briefing: today's meetings, reminders, tasks, Gmail unread, last work.
5. Say "book a meeting with Ali tomorrow at 3pm" — it must show the plan and wait; say "confirm" — only then is it booked.
6. Say "check the open ports on my PC" — it must list them; ask it to scan someone else's PC — it must refuse plainly.
7. Say "give me a voice quality report" — it must show replies spoken fully, average latency, tasks done/failed.

## BUILD 15 — history (kept in BUILD 16)

**BUILD 15 (2026-11-21) — FULL CHAT MEMORY, GOOGLE CALENDAR, NEURAL VOICE, LOW LATENCY, NEVER SILENT, NO GROQ, NO OLLAMA, MISTRAL MAIN, GEMINI LITE FALLBACK.** The complete best/perfect version — every item Faizan asked for is either DONE, or HOOK-ONLY (needs his one-time setup, with a plain message saying what). Nothing was silently skipped. No paid APIs anywhere.

## BUILD 15 — the full checklist

| # | Item | Status |
|---|---|---|
| VOICE | Human-like neural voice first — Microsoft Ryan / Guy / Aria Online (Natural), free, built into Windows/Edge | DONE |
| VOICE | Voice picker in Settings (voice_name) + voice pitch (voice_pitch, 1.0 = natural) | DONE |
| VOICE | Natural speed/pitch/pauses — rate 1.0, pitch 1.0, tone shifts a little by sentence type (question lifts, good news brightens, apology softens) | DONE |
| VOICE | Emotion in tone (small rate/pitch shifts, never a cartoon voice) | DONE |
| VOICE | English + Roman Urdu + Urdu script — replies in the mix you used, ur-PK voice when offered | DONE |
| VOICE | Wake word "Torvis" (also "Hey Torvis"; "Jarvis" legacy alias for one build, "Nova" still works), works minimized | DONE (BUILD 16) |
| VOICE | Barge-in interrupt — STOP SPEAKING button / "stop speaking" | DONE |
| VOICE | Never silent, FIFO queue, never drops a reply, never repeats itself (duplicate guard) | DONE |
| VOICE | TEST VOICE button in Settings | DONE |
| VOICE | Fallback chain: HUD neural voice → pyttsx3 backup → plain text, never silence | DONE |
| VOICE | Latency to first spoken word logged — Task Log `[VOICE-QUALITY]` line: engine, latency ms, last reply fully spoken yes/no | DONE |
| BRAIN | Fast streaming replies — first sentence spoken immediately, rest queued after | DONE |
| BRAIN | Short natural sentences by default (1–3), no filler ("let me check" stripped), no repeating | DONE |
| BRAIN | No false refusals — if you state a lawful purpose JARVIS acts; if genuinely unclear it asks ONE clarifying question instead of blocking | DONE |
| BRAIN | Remembers full chat history + facts + tasks + files, learns preferences (`learn_preference`) | DONE |
| MEMORY | Full chat history saved/loaded/summarised — `jarvis-chat-history.json`, last 12 turns into the brain, older chats collapse into a rolling summary | DONE |
| MEMORY | Last-task recall — ask "what were we working on?" / tool `what_were_we_working_on` | DONE |
| MEMORY | TASK-STATUS resume behaviour | DONE (unchanged) |
| PROACTIVE | Morning briefing on open — date, today's meetings, reminders, last work | DONE |
| PROACTIVE | Meeting alert 15 min before a meeting starts (spoken + HUD, once each) | DONE |
| PROACTIVE | Reminders ("remind me in 10 minutes / at 9:30 / tomorrow at 8 am") | DONE |
| PROACTIVE | Daily summary — what we talked about, open tasks, today's meetings | DONE |
| CALENDAR | Google Calendar read-only via official OAuth — today's schedule, next meeting, "you have a meeting at 3pm" | DONE (code) / HOOK-ONLY (needs his one-time Google setup below) |
| CALENDAR | Plain "Calendar not connected yet — connect it in Settings" if not set up — never invents meetings | DONE |
| CALENDAR | Meeting creation — NOT in BUILD 15 (read-only on purpose; creation with a confirm gate is a later build) | NOT IN THIS BUILD |
| PC CONTROL | Open apps (allow-list only, never a path) | DONE |
| PC CONTROL | Open/search files in H: drive only (`search_h_drive`) — never C: | DONE |
| PC CONTROL | Download (official sources), screenshot / Screen Watch on request | DONE (unchanged) |
| PC CONTROL | Type/click — pyautogui is now in requirements.txt, so it works on Windows; if missing, a plain message says so | DONE / HOOK-ONLY if pyautogui missing |
| PC CONTROL | Volume up/down/mute (media keys, pyautogui) — plain message if missing | DONE |
| PC CONTROL | Brightness — HOOK-ONLY: no safe free cross-laptop method in this build; JARVIS says so plainly if asked | HOOK-ONLY |
| ACCOUNTS | Gmail read — official Google API, read-only, OAuth only, never a password | DONE (code) / HOOK-ONLY (needs his one-time Google setup) |
| ACCOUNTS | YouTube upload — official API, OAuth, confirm gate, privacy private | DONE (unchanged) |
| ACCOUNTS | Google Calendar — official API, read-only, OAuth only | DONE (code) / HOOK-ONLY (setup below) |
| SAFETY | Protected list, confirm gates for installs/posts/deletes/payments, H: drive only never C: | DONE (unchanged) |
| SAFETY | No errors — human messages, not raw error walls; self-check on startup; Task Log for everything | DONE |
| UI | Clean HUD, STOP SPEAKING + TEST VOICE buttons, tray, Settings showing BUILD 15 + voice/memory/calendar status | DONE |

**Honest limits (Linux-tested only):** all 249 unit tests pass except the 7 pre-existing failures (see Tests below); the neural voice, real Windows SAPI/WebView2 speech, real Google Calendar/Gmail OAuth, and pyautogui type/click were verified with fake engines/data on Linux, **not** on real Windows/Google. The first real test is on your PC: Settings → TEST VOICE, then ask two questions in a row and check both are spoken, then ask "what were we working on?" after a restart.

## How to test BUILD 15 (on your PC)

1. Ask two questions in a row — both must be spoken, in a natural voice, with no long pause.
2. Say "remember this: my shop is in Lahore" — then restart TORVIS and ask "what were we working on?" — it must answer from saved chat history without you re-explaining.
3. Say "what's my schedule today?" — before Google setup it must say plainly "Calendar not connected yet", and never invent a meeting.
4. After Google setup (below), ask the same — it must list today's real meetings with times.
5. Check the Task Log: it must show `[SELF-CHECK]` lines for chat memory, calendar, Gmail, and `[VOICE-QUALITY]` with engine + latency + fully spoken.

## Google Calendar + Gmail setup (one time, free, OAuth only)

No password is ever typed into JARVIS. You do this once, in your own browser:
1. Go to [Google Cloud Console](https://console.cloud.google.com/) → create a project (any name, e.g. "JARVIS").
2. APIs & Services → Library → enable **Google Calendar API** and **Gmail API**.
3. APIs & Services → Credentials → Create Credentials → **OAuth client ID** → Application type **Desktop app** → Create.
4. Download the JSON (Download button) and save it as `%APPDATA%\NovaAgent\google-calendar-credentials.json` (the same file is used for Gmail — one file, both services).
5. In TORVIS Settings, the calendar status will now say what is missing. The first time TORVIS reads the calendar or Gmail, it opens Google sign-in in your own browser — sign in once, allow **read-only** calendar + Gmail access. The token is saved locally as `%APPDATA%\NovaAgent\google-calendar-token.json` / `google-gmail-token.json` and never leaves your PC, never goes in chat or the repo.
6. If the Google libraries are missing, JARVIS says so plainly: run `pip install google-api-python-client google-auth-oauthlib google-auth-httplib2` (already in `requirements.txt`, so the GitHub build includes them).

## Build JARVIS.exe (GitHub — the way NOVA was built)

Faizan's repo is the **private** `Faizan399722/rebuild` (BUILD 13 was built there). Upload **all** files from this folder to that repo (replace the old files), including the new `jarvis_build15.py` and `tests/test_build15.py`:
1. In the repo, upload/replace all files from this folder
   (`jarvis.py`, `backend.py`, `jarvis_build14.py`, `jarvis_build15.py`, `jarvis-hud.html`, `requirements.txt`,
   `build.bat`, `icon.ico`, `README.md`; `tests/` optional).
2. ⚠️ **The workflow file must end up at
   `.github/workflows/build-exe.yml`.** GitHub's web upload has a habit
   of flattening it to the repo root, where Actions ignores it. If
   that happens: **Add file → Create new file**, type the path
   `.github/workflows/build-exe.yml`, paste the file's contents,
   commit.
3. Open the **Actions** tab and wait for the green run
   ("Build JARVIS.exe").
4. Download the **JARVIS-exe** artifact from the run page — use
   **Microsoft Edge** (Chrome tends to block the zip as a "dangerous
   file"; in Edge: ⋯ → **Keep** → **Keep anyway**). Delete any older
   JARVIS zips from Downloads first so there's no mix-up.
5. Unzip, **delete the old JARVIS.exe**, run the new **JARVIS.exe**. Windows SmartScreen will warn about an
   unsigned app: **More info → Run anyway**. It's your own build.
6. Check Settings / the HUD top line says **BUILD 15**. Then test the voice: Settings → **TEST VOICE**, then ask two questions in a row — both must be spoken. If Q2 is silent again, send the Task Log lines (they now include `[SELF-CHECK] Voice primary/backup`, `[VOICE-QUALITY]`, and `[SPEAK]` attempts) plus a screenshot.

Prefer building on your own PC? Install Python 3.11+, unzip this
folder, double-click **build.bat** — the exe lands in `dist\`.

### Build on your own PC with auto-py-to-exe (BUILD 19)

1. Install Python 3.12 from python.org (tick **"Add Python to PATH"**).
2. Install auto-py-to-exe: `pip install auto-py-to-exe`, then run `auto-py-to-exe`.
3. In auto-py-to-exe, click **Open Config from JSON** and pick
   `auto-py-to-exe-config.json` from this folder. It fills in everything:
   - **Script Location:** `jarvis.py`
   - **One File** (one `.exe`), **Window Based** (no console window)
   - **Icon:** `icon.ico`, **Name:** `JARVIS`
   - **Additional Files:** `jarvis-hud.html`, `icon.ico`, `icon.png`,
     `backend.py`, `jarvis_build14.py` … `jarvis_build19.py`,
     `requirements.txt` — all to `.` (the exe folder)
   - **Collect All:** `webview`, `pystray`, `pyttsx3`
   - **Hidden Imports:** `pyttsx3.drivers.sapi5`, `speech_recognition`,
     `pyaudio`, `pystray`, `comtypes`, `PIL`, `cv2`, `googleapiclient.discovery`,
     `googleapiclient.http`, `google.oauth2.credentials`, `google_auth_oauthlib.flow`, `pyautogui`,
     plus `backend` and `jarvis_build14` … `jarvis_build19`
4. Click **CONVERT .PY TO .EXE**. The exe lands in the output folder
   (default `output/`), as `JARVIS.exe`.
5. No auto-py-to-exe? Just double-click `build.bat` — it runs the exact
   same build. The exact PyInstaller command both of them represent is:

```bat
python -m PyInstaller --noconfirm --onefile --windowed --name JARVIS --icon icon.ico --add-data "jarvis-hud.html;." --add-data "icon.ico;." --add-data "icon.png;." --add-data "backend.py;." --add-data "jarvis_build14.py;." --add-data "jarvis_build15.py;." --add-data "jarvis_build16.py;." --add-data "jarvis_build17.py;." --add-data "jarvis_build18.py;." --add-data "jarvis_build19.py;." --add-data "requirements.txt;." --collect-all webview --collect-all pystray --collect-all pyttsx3 --hidden-import pyttsx3.drivers.sapi5 --hidden-import speech_recognition --hidden-import pyaudio --hidden-import pystray --hidden-import comtypes --hidden-import PIL --hidden-import cv2 --hidden-import googleapiclient.discovery --hidden-import googleapiclient.http --hidden-import google.oauth2.credentials --hidden-import google_auth_oauthlib.flow --hidden-import pyautogui --hidden-import backend --hidden-import jarvis_build14 --hidden-import jarvis_build15 --hidden-import jarvis_build16 --hidden-import jarvis_build17 --hidden-import jarvis_build18 --hidden-import jarvis_build19 jarvis.py
```

(GitHub Actions and GitLab CI run the exact same Windows command — same `--add-data "file;."` form, same hidden imports. All three routes — `build.bat`, `auto-py-to-exe-config.json`, GitHub, GitLab — build the same exe.)

## BUILD 14 — what it added (all kept in BUILD 15)

Brain unchanged (Mistral main / Gemini Lite fallback, BUILD 12; long tasks still finish — 40 rounds, up to 2 auto-continuations, never "ask me to continue"). What changed:

1. **Voice, fixed properly this time** — the HUD's browser speech (`speechSynthesis`) is now the **primary** voice: every typed reply is spoken by the HUD the moment it arrives, through a FIFO queue, so replies are never cut or dropped. `pyttsx3` is now only the **backup** (wake word, or when the HUD is hidden / speech is unavailable). It spoke on Q1 then went silent on Q2, and BUILD 13's engine reuse did not fix that — so the primary path no longer depends on it. The Python backup still reuses one engine, speaks queued replies in order, and **every** speak attempt/failure is logged to `jarvis.log` as `[SPEAK]`, so a silent reply leaves a trace. **Test it:** Settings → **TEST VOICE**, or the ⏹ **STOP SPEAKING** button in the top bar / Settings to interrupt JARVIS mid-sentence. Check the Task Log after Q2: it must show `[SELF-CHECK] Voice primary: HUD speechSynthesis` and `[SELF-CHECK] Voice backup: pyttsx3 ready`.
2. **Real memory** — `jarvis-memory.json` in `%APPDATA%\NovaAgent\` (same folder as `config.json`) remembers facts and open tasks across restarts and loads them into the brain on startup. Say *"remember this …"* or use the brain tool `remember_this`. `TASK-STATUS.md` resume behaviour is unchanged.
3. **Proactive** — morning briefing at startup (date, due reminders, remembered facts, open tasks) plus reminders: *"remind me in 10 minutes to …"* / *"remind me at 9:30 to …"* / *"remind me tomorrow at 8 am to …"*. Due reminders are spoken and shown in the HUD, once each. Reminders live in `jarvis-reminders.json` next to the memory file.
4. **Faster + interruptible** — the first sentence of a reply is spoken as soon as the reply exists, the rest follows in queue order; press **STOP SPEAKING** (or say "stop speaking") to interrupt.
5. **Roman Urdu / Urdu** — JARVIS detects English, Roman Urdu, Urdu script, or a mix, and replies in the same mix; Urdu replies are spoken with an `ur-PK` voice when Windows offers one.
6. **See and do more on PC** — new brain tools: `open_app` (notepad, calculator, Chrome, Edge, Word, Excel, Settings, Terminal, PowerShell, Spotify, VS Code — allow-list only, never a path), `type_text` and `click_at` (need pyautogui on Windows; coordinates must be given by you). Screenshots already existed. Files JARVIS creates for itself go to `H:\JARVIS-Work\` when that drive exists on your PC, otherwise `~/JARVIS-Computer` — never the C: drive. Install/account-post confirm gates and the Protected List are untouched.

The JARVIS HUD with a real body. The demo HUD (a web page) could only
*pretend*: a browser tab stops listening when it is minimized and can't
look at your screen on a timer. This native edition runs the abilities
as **background services inside the .exe itself**:

- 🎧 **Wake word that works minimized** — say **"Jarvis"** (or "Hey
  Jarvis"; "Nova" still works) and JARVIS answers out loud — *"Yes,
  Sir?"* — then takes your command, even with the window minimized or
  hidden in the system tray. Say *"Jarvis, open downloads"* in one
  breath and it just does it.
- 👁 **Screen Watch that really watches** — while ON, JARVIS glances
  at your screen every interval, asks its vision brain for the single
  best next step, and delivers it by tray popup + voice + HUD log.
  Suggestions are deduped (never the same one twice), a busy/quota-hit
  brain just skips that glance, and **screenshots are never saved to
  disk or logged** — they exist in memory only for the one request.
- ⬇️ **Downloads & installs by voice** — *"Jarvis, download <link>"*
  fetches the file straight to `~/Downloads` (no browser, no
  clicking). *"Jarvis, install <file>"* runs an already-downloaded
  installer silently — after your spoken **"confirm"** (see below).
- 🛡 **The Protected List is still the one law** — files/folders in
  `protected_paths` are never read, opened, moved, deleted, downloaded
  into, or installed from. Refusals are instant and total.
- 🧏 **A calmer, deeper voice** — replies are spoken in a British-male
  JARVIS register when Windows offers one (Ryan/George/Daniel/Arthur,
  then David), at a measured rate (≈165). Spoken replies are kept to
  1–4 sentences; the full text is always on screen.
- 🌌 **A living background** — behind the panels, a slow 3D starfield
  with holographic rings drifts at low opacity. If the frame rate ever
  dips, the background sheds detail *first* so the interface itself
  never stutters — and rendering pauses entirely while hidden.

## Your existing setup carries over

JARVIS reads the **same config file as NOVA**:
`%APPDATA%\NovaAgent\config.json`. Your provider, API keys (Gemini /
Groq), model, fallback brain and protected list are already there — no
re-typing. JARVIS adds its own keys next to them:
`wake_word_enabled` (default **false**), `screen_watch_enabled`
(default **false**), `screen_watch_interval_sec` (default 90, min 30),
`voice_name_contains` (default "" — force a specific voice name) and
`voice_rate` (default 165). NOVA's older `screen_advisor_*` keys are
honoured as an alias.

## Turn the two headline features on

Both are **off by default** (your rule: nothing watches or listens
until you say so):

- **Wake word:** right-click the tray icon → *Wake word: On* — or set
  `"wake_word_enabled": true` in the config and restart.
- **Screen Watch:** click the **SCREEN WATCH** chip in the HUD's top
  bar, use the tray menu, or set `"screen_watch_enabled": true`. The
  chip/tray checkmark always shows the true state.
- **Quit:** closing or minimizing the window only hides JARVIS to the
  tray. *Quit JARVIS* in the tray menu is the only real exit.

## Downloads & installs — the honest limits

- Downloads come from the URL **you** give; prefer official sources
  (the maker's own site). The file name comes from the server/URL, an
  existing file is never overwritten (`name (1).ext` instead), and a
  protected destination is refused.
- Installs are **two-step by your rule**: the first request changes
  nothing — JARVIS states the plan (which installer, which silent
  flags, that system files/settings may change) and waits. Only after
  you say **"confirm"** does it run.
- Silent flags are chosen automatically: `.msi` →
  `msiexec /i … /qn /norestart`; Inno Setup → `/VERYSILENT …`;
  NSIS and most other `.exe` installers → `/S`. The real exit code is
  always reported honestly (0 = success, 3010 = success + restart
  needed, 1603 = usually a permissions problem…).
- **UAC:** if Windows shows the admin (UAC) prompt, it appears on the
  secure desktop — *no program can click it for you*. Approve it by
  hand (or it times out) and ask again.
- **GUI-only installers:** a few installers have no silent mode at
  all; they may open their window despite the flags. JARVIS reports
  what actually happened rather than pretending.

## Errors — you will not see them

Every service is wrapped: no tracebacks, no raw JSON error walls.
Failures are written to **`jarvis.log`** (in `%APPDATA%\NovaAgent\`)
and you get **one calm line** in the HUD log instead. Degradation is
graceful: no microphone → wake word turns itself off with one friendly
line and typing keeps working; no API key → one clear instruction;
brain busy/quota/network → the fallback brain or a skipped glance;
TTS engine dead → replies still appear as text; window engine dead →
the HUD opens in your browser while services keep running.
On startup, JARVIS types a **[SELF-CHECK]** report into the HUD log —
config, brain/key, protected list, mic, voice — each green, or with
the exact fix for whatever is missing. It makes **no** model call, so
it never burns quota.

## Files

| File | What it is |
|---|---|
| `jarvis.py` | Native launcher: HUD window, tray, wake listener, screen watcher, TTS, self-check, error log, BUILD 15 chat memory / calendar / neural voice / voice quality, BUILD 16 world-best voice, BUILD 17 camera natives + voice routing, BUILD 18 clap/gesture/HUD-mode natives + taskbar minimise (never tray-only) |
| `jarvis_build14.py` | BUILD 14 pure logic (stdlib only): voice FIFO queue, memory + reminder stores, reminder parsing, morning briefing, language detection, first-sentence streaming, app/type/click helpers |
| `jarvis_build15.py` | BUILD 15 pure logic (stdlib only): full chat history + rolling summary, Google Calendar + Gmail read-only clients (OAuth, lazy imports), neural voice picker, tone, filler strip, duplicate guard, VoiceQualityTracker, meeting alerts, daily summary, H: drive search, volume hook |
| `jarvis_build17.py` | BUILD 17 pure logic (stdlib only): camera state + probe/capture/photo/describe/recording (two-step), Kali VM focus/type/confirm + target authorisation + [KALI] logging, camera self-check line |
| `jarvis_build18.py` | BUILD 18 pure logic (stdlib only): double-clap detector (never speech), clap-wake state + sensitivity, gesture classification (MediaPipe landmarks + OpenCV finger-count fallback, cooldown), HUD-mode switch, taskbar+tray minimise/close/restore behaviour, 3D-printer hook (stub only, never invents a printer), BUILD 18 self-check lines |
| `jarvis_build19.py` | BUILD 19 pure logic (stdlib only): master autopilot + YouTube autopilot (both OFF by default, hard limits never overridden), channel niche analysis from real video data, caption + hashtags, site watcher (30-minute, read-only), multilingual voice (language detection per reply + matching native voice, ur-PK for Urdu, plain fallback), human-like speaking (strip robotic filler, never read code/URLs aloud, short natural sentences, warm tone, never claims to be human), BUILD 19 self-check lines |
| `backend.py` | The brain (from NOVA, JARVIS wake words added): chat + tools, protected-paths, downloads/installs, vision, quota/transient policies, BUILD 15 tools (`recall_last_chat`, `what_were_we_working_on`, `todays_schedule`, `next_meeting`, `calendar_status`, `daily_summary`, `learn_preference`, `search_h_drive`, `set_volume`, `read_gmail`, `gmail_status`) plus all BUILD 14 tools, BUILD 17 camera + Kali tools, BUILD 18 tools (`clap_wake_status`, `enable_clap_wake`, `gesture_status`, `enable_gestures`, `hud_mode_on`, `hud_mode_off`, `printer_status`), BUILD 19 tools (`autopilot_status`, `enable_autopilot`, `enable_youtube_autopilot`, `analyze_youtube_channel`, `make_youtube_caption`, `youtube_autopilot_post`, `watch_site`, `list_watched_sites`, `site_status`, `pronunciation_status`) — YouTube upload and installs skip their confirm only in autopilot, and only for official-source installers |
| `jarvis-hud.html` | The HUD face — BUILD 17 circular T.O.R.V.I.S. HUD (animated rings + scan arc + pulsing orb, camera chip + preview, on-demand drawers), BUILD 18 clap/gesture/HUD-mode chips + gesture indicator + Settings toggles (clap sensitivity, OctoPrint URL) + minimise-to-taskbar button, BUILD 19 autopilot chip + Settings toggles (master + YouTube autopilot, voice-per-language, watched sites, pronunciation check), multilingual voice picking per reply and human-like speaking cleanup, plus a native bridge that activates only inside this shell; BUILD 15: neural voice picker (Ryan/Guy/Aria Online Natural), natural rate/pitch + tone, voice-quality log, Settings voice picker + calendar/Gmail status |
| `tests/` | Run `python3 -m pytest tests/` — **514 passed, 0 failed** (2026-11-23). The 8 failures from BUILD 17/18 are fixed, not skipped: 7 were one real bug — `load_config()`/`save_config()` used a config path frozen at import time, so the full suite read a deleted temp folder; they now resolve `%APPDATA%` at call time. The 8th (`test_todays_schedule_with_test_hook`) used a hard-coded 2026-11-21 event date, which correctly stopped matching "today" after that day; the test now builds its event for today. No mic/screen/network needed. New: `tests/test_build19.py` (autopilot on/off, YouTube no-confirm, niche analysis, caption/hashtags, site watcher down/up/change, meeting alert no-confirm, language detection + voice picking, human-like speaking, JsApi natives, backend tools, HUD chips, BUILD 19 marker) |
| `requirements.txt` | pywebview, pystray, SpeechRecognition, pyaudio, pyttsx3, Pillow, pyinstaller, google-api-python-client, google-auth-oauthlib, google-auth-httplib2, pyautogui, opencv-python-headless (BUILD 17 camera, BUILD 18 gesture fallback — MediaPipe is optional, not listed) |
| `build.bat` / `.github/workflows/build-exe.yml` / `.gitlab-ci.yml` | Local / GitHub / GitLab builds of JARVIS.exe — all run the same PyInstaller command |
| `auto-py-to-exe-config.json` | auto-py-to-exe config for the same build: open it in auto-py-to-exe (Open Config from JSON), then CONVERT — One File, Windowed, icon.ico, all data files and hidden imports included |

## Honest notes

- Screen Watch sends each glance (a screenshot) to your **configured
  cloud brain** while ON — that's how it sees. A vision-capable local
  **Ollama** model keeps screenshots on your PC entirely.
- The wake word needs a **working microphone**; with none present it
  stays off and tells you once, plainly.
- Voice *recognition* uses the free Google speech service (via
  SpeechRecognition), so wake commands need internet; a fully offline
  recognizer is a possible future upgrade.
- Everything here is code-verified and unit-tested, but the real
  Windows test — your mic, your voices, WebView2, your screen — only
  happens on your PC. If anything misbehaves, `jarvis.log` has the
  details; send a screenshot as usual.

## BUILD 38 — arm re-cut option B + idle arms stay attached

Faizan (2026-12-04) reported two things: (1) during wave, the
black shirt part under the arm moved WITH the arm (left arm) and
separated from the shirt (right arm); (2) when he stands in one
place he keeps moving slightly and his arms separate from his
body — but he is ONE whole body, not separate parts.
Fixes: (1) BOTH arms re-cut to option B (Faizan picked B) — each
arm keeps only the white hand plus a black strip exactly
hand-width above it (narrow sleeve); the diagonal shoulder
triangle is removed from the arm parts and mirrored back into
the body part. Rest-pose composite is pixel-identical to before
(verified: 0 differing pixels). (2) The idle sway now moves the
WHOLE character (charG lean) instead of only bodyG, and the
breathing scale is applied to the arms too — the arms, legs and
body lean/breathe together, no gap at the shoulders. The
dance/sway itself is unchanged. Tests 987 + new (see
tests/test_build38.py).

## BUILD 39 — reply-box horizontal scrollbar removed

Faizan (2026-12-04) sent a screenshot of the mini text window
with a horizontal bar circled in blue between the title and the
"Type a command, Sir..." input, and asked to remove it. It was
the reply box's horizontal scrollbar: dextor-mini.html #reply
had `overflow: auto`, so a long line drew a white horizontal
scrollbar in WebView2. Fix (dextor-mini.html, #reply CSS only):
`overflow-x: hidden` (no horizontal scrollbar ever),
`overflow-y: auto` (vertical scroll still works),
`overflow-wrap: anywhere` + `word-break: break-word` (long
lines wrap instead of overflowing sideways), and a thin cyan
vertical scrollbar (6px) to match the theme. The reply text
itself is unchanged and still shows in the same box. Faizan
picked a separate build for this fix (2026-12-05), so it is
BUILD 39, not folded into BUILD 38. Tests 1009 + new (see
tests/test_build39.py).

## BUILD 40 — visible build marker

Faizan (2026-12-05) downloaded the BUILD 39 link but still saw
the white background and the old behaviour, and said the link
must have been wrong. The file size (136 MB) is the same for old
and new builds, and the Settings window's hardcoded build list
topped out at BUILD 32, so there was no way to tell which exe
was actually running. Fix: the mini text box title now reads
"D.E.X.T.O.R. BUILD 40" (gold + cyan tag), and the Settings
build-notes list starts with BUILD 40, BUILD 39 and BUILD 38 at
the top. If it does not say BUILD 40, it is an old exe — delete
all old exes and run only the fresh download. The BUILD 38
(arm re-cut + idle fix) and BUILD 39 (scrollbar fix) fixes are
unchanged and still in this build. Tests 1017 + new (see
tests/test_build40.py).

## BUILD 41 — cat window truly transparent + arms all-white

Faizan (2026-12-05) confirmed he IS running BUILD 40 (the mini
title says BUILD 40), yet the white background is still there,
the character still does not load fully, and the shirt still
moves with the arm. So this is NOT an old exe — the fixes
themselves do not work on his PC. Two root causes, both fixed
together in this build, and nothing is reported done until all
of it is verified.
(1) White background: verified from the pywebview 6.2.1 source —
with transparent=True, pywebview sets the WebView2 background
transparent but NEVER sets the Form's BackColor (it stays the
default light grey/white) and never calls
DwmEnableBlurBehindWindow, so the transparent WebView2 shows
the Form's opaque white BackColor = a white rectangle. The
BUILD 36 DWM thread cannot fix that (opaque white has no alpha
for DWM to compose). Fix (jarvis_build41.py, thread in _run_mini
now passes the cat Window object): set the cat Form's BackColor
to Transparent via the pywebview Window's native Form
(window.native), marshalled to the UI thread with form.Invoke
when InvokeRequired; the pythonnet import is lazy (the CLR
loads with webview.start()), and any .NET failure falls back to
the BUILD 36 DWM-only behaviour without raising. The BUILD 36
DWM calls are kept as well, and the cat window creation line is
unchanged (transparent=True, background_color="#000000").
(2) Arms all-white: the original character's arms are WHITE, but
both arm parts still carried black pixels from the BLACK SHIRT —
the BUILD 38 option-B strip, the hand's black outline and the
grey pixelised edge cells — which sat behind the white arm and
moved WITH it. Fix: BOTH arm parts now contain ONLY white
pixels (4,752 px removed from armL, 4,240 px from armR), and
every removed pixel was alpha-over composited back into
dextor-part-body.png at the same coordinates. Rest-pose
composite is pixel-identical (verified: 0 differing pixels).
Pre-cut PNGs are saved as tests/fixtures/build41-old-*.png. The
BUILD 38 idle fix (whole-character sway) is unchanged.
(3) Settings save + Add Brain (same build, Faizan 2026-12-05):
he changed the main brain (provider / base URL / model / API
key) in Settings, restarted, and the OLD settings came back —
and there were no per-brain lines for multiple brains. Root
causes: (a) native_get_settings blanks every rotation key
(keys are never shown back), and native_save_settings parsed
the blanked textarea straight into config — so merely opening
Settings and saving WIPED every saved rotation key, and that
brain then failed, which looked like "settings did not save".
Fix: merge_rotation_keys() in jarvis_build41.py — a blank key
on a line keeps the saved key when provider + base URL + model
match a saved brain; a typed key always wins (same blank =
keep rule the main/fallback keys already had). The main-brain
save/load path itself was verified by a round-trip repro to
preserve Faizan's exact OpenRouter values (provider openrouter,
base https://openrouter.ai/api/v1, model
nvidia/nemotron-3-ultra-550b-a55b:free) through save +
load_config — the load migration does not touch them — so a
main-brain "revert" on his PC means the save never reached
Python or a second, older DEXTOR.exe later rewrote config.json
from its stale in-memory config; the save message now echoes
the saved model + fallback-brain count, and the HUD shows it
for ~1.5 s before closing, so he can SEE the save took.
(b) The form had no Fallback Base URL input (the payload never
sent one) — added (id setFbBaseUrl), loaded and saved.
(c) ➕ ADD BRAIN button under Fallback brains: each click adds
one structured row (Provider, Base URL, Model, API Key + ✕
remove); rows are the source of truth and the textarea mirrors
them live; on load one row is rendered per saved rotation brain.
The mini title now says BUILD 41 and the Settings list tops at
BUILD 41. Tests 1021 + new (see tests/test_build41.py and
tests/test_build41_settings.py).

## BUILD 42 — cat window transparent via before_show + full arm

Faizan (2026-12-07) confirmed he IS running BUILD 41 (the mini
title says BUILD 41), yet the white background and the arm
separating are still there. So this is NOT an old exe — the
BUILD 41 fixes are in the exe but do not work on his PC.
Investigation (BUILD42-PLAN.md) ruled out old exe / missing
files / stale cache / page background and found the real causes.
(1) White background: BUILD 41's BackColor set runs on a
BACKGROUND thread via form.Invoke with a pythonnet Action
delegate, and if Invoke or the delegate throws it fails
SILENTLY — no log, no trace — and falls back to the BUILD 36
DWM-only path, which cannot fix an opaque Form. Fix
(jarvis_build42.py, wired in _run_mini): register a
before_show handler on the cat window. pywebview 6.2.1 sets
before_show = Event(self, True) (should_lock=True), so its
handlers run SYNCHRONOUSLY on the calling STA UI thread, and
create_window() calls before_show.set() AFTER BrowserForm(...)
returns (so cat.native is set and the handle exists) and
BEFORE the first Show. The handler sets DIRECTLY, NO
form.Invoke, NO delegate: cat.native.BackColor =
System.Drawing.Color.Transparent AND
cat.native.webview.DefaultBackgroundColor =
System.Drawing.Color.Transparent (native.webview IS the real
WebView2 control). Every step is LOGGED to jarvis.log (area
BUILD42 via log_error): whether native was found, whether the
handler ran, whether BackColor was set (and any exception
text), and the WebView2 DefaultBackgroundColor value if
readable — so if BUILD 42 still shows white, the log tells us
why instead of another blind guess. The BUILD 41 background
thread is KEPT as a fallback (it now logs when it starts and
what it returns). transparent=True and
background_color="#000000" are unchanged.
(2) Arms: the arm part was only a hand/forearm blob whose narrow
24 px neck sat just below the shoulder pivot, so when it rotated
it swung as a detached diagonal bar (renders prove it) — removing
black pixels could never fix that; it is geometric, not a colour
problem. Fix: re-cut the FULL arm (recut_arms.py) — a
rotation-invariant white shoulder cap (a disc centred on the
shoulder pivot, radius 26 px, the arm's own fur white) merged
with the hand blob, so the arm reads as ONE connected limb in
rest / talking / wave / portal (verified by renders, see
render_arms.py). The hand's pixels are unchanged, the arm stays
ALL WHITE (armL 5,111 px, armR 4,691 px, 0 non-white), the body
part is untouched, and the rest-pose composite is unchanged
outside the arm region (0 differing pixels vs the BUILD 41
composite; only the 3,082 px shoulder cap differs, inside the
arm region). Pre-cut PNGs are saved as
tests/fixtures/build42-old-*.png. dextor-cat.html was rebuilt
via build_inline_cat.py (new arm bytes embedded, old absent).
(3) Character not loading fully: the white background — the cat
is white, so on a white rectangle only its black parts show and
it looks half-loaded. Same fix as (1); no separate fix.
The mini title now says BUILD 42 and the Settings list tops at
BUILD 42. Tests 1078 + new (see tests/test_build42.py).

## BUILD 43 — white background: ARGB read-back + loaded-event re-set

Faizan (2026-12-07) confirmed he IS running BUILD 42 (the mini
title says BUILD 42), yet the white background is STILL there
(screenshot: a white rectangle behind the character; the shirt IS
black and DOES load, just with a delay). But the BUILD 42
jarvis.log proves the code path works: the before_show handler
ran, native BrowserForm was found, BackColor was set to
Transparent, webview WebView2 was found, DefaultBackgroundColor
was set to Transparent, the read-back returned a Color object,
and the b41 fallback thread returned True — NO errors anywhere.
And Faizan confirmed on his PC: WebView2 Runtime 158.0.4370.61
(recent — fully supports transparent background), Windows
"Transparency effects" already ON, DWM composition True. So the
code sets everything without error, the runtime supports it,
Windows transparency is on, DWM is on — yet the background is
still white. Two hypotheses remain, and BUILD 42's log cannot
distinguish them: (H1) the set operations succeed but the VALUES
are not actually Transparent — the log only shows the Color
object repr, never its ARGB, so a value silently staying White
(A=255) looks identical to Transparent (A=0); (H2) the set
happens too early, before the WebView2 Core is fully initialised,
and the value is reset to White afterwards.
Fix (jarvis_build43.py, wired in _run_mini): (1) read both
values back after setting them and log their ARGB explicitly —
"ARGB=(0,255,255,255)" is Transparent, "ARGB=(255,255,255,255)"
is opaque White, unambiguous; the before_show handler in
jarvis_build42.py now logs ARGB read-backs too (its old
object-repr line is kept). (2) Register a handler on the
pywebview Window's `loaded` event (fires after the page loads)
that re-sets BackColor + DefaultBackgroundColor to Transparent
and logs their ARGB before/after — the second attempt in case
the before_show set was too early. The loaded event runs on a
background thread, so the re-set is marshalled to the UI thread
with form.Invoke when InvokeRequired (same pattern as BUILD 41);
the before_show path stays Invoke-free. (3) Log the pywebview
version the exe actually uses (requirements.txt pins >=6.2.1,
but the Actions build may install a newer one). The b41 fallback
thread is kept. The mini title now says BUILD 43 and the
Settings list tops at BUILD 43. Tests 1110 + new (see
tests/test_build43.py).

## BUILD 44 — white background: UI-thread-only WebView2 access

Faizan (2026-12-07) confirmed he IS running BUILD 43 (the mini
title says BUILD 43), yet the white background is STILL there.
But the BUILD 43 jarvis.log revealed the EXACT failure point:
it has only five BUILD43 lines — pywebview version unknown;
loaded handler registered; handler ran; native BrowserForm
found; before re-set BackColor reads back ARGB=(0,255,255,255) —
and then NOTHING. No DefaultBackgroundColor line, no re-set
lines, no after re-set lines. So the BUILD 43 loaded handler
HUNG right after reading BackColor, when it tried to access
`native.webview` / `wv.DefaultBackgroundColor` from the
BACKGROUND thread. WinForms controls are not thread-safe:
touching them from a non-UI thread can hang/deadlock (the
before_show handler works because it runs synchronously on the
STA UI thread, while the `loaded` event runs its handlers on a
background thread). The BackColor read-back PROVES BackColor IS
Transparent (A=0) — the Form is fine. The WebView2's
DefaultBackgroundColor is still UNKNOWN (the read never
finished) and the re-set NEVER RAN. That is why the background
is still white: the WebView2 is (almost certainly) still opaque
white.
Fix (jarvis_build44.py, wired in _run_mini): the loaded handler
marshals the ENTIRE operation to the UI thread in ONE Invoke —
read both ARGBs (before), re-set BackColor +
DefaultBackgroundColor to Transparent, read both ARGBs back
(after) — all inside a single function passed to the UI thread.
The handler itself, running on the background thread, ONLY reads
`window.native` (a plain Python attribute — proven safe by the
BUILD 43 log reaching "native found") and then calls the single
UI-thread function; it NEVER touches `native.webview` or
`DefaultBackgroundColor` on the background thread. The ARGB /
UI-thread helpers are reused from jarvis_build43 (NOT duplicated
a third time). IMPORTANT: b43's `register_loaded` is NO LONGER
called — pywebview 6.2.1 `webview/event.py` runs `loaded`
handlers sequentially in ONE background thread, so the hanging
b43 handler would block b44's handler from ever running; b43's
module stays (helpers + version log), but only b44's loaded
handler is registered. The b42 before_show handler and the b41
fallback thread are kept. The mini title now says BUILD 44 and
the Settings list tops at BUILD 44. Tests 1139 + new (see
tests/test_build44.py).

## BUILD 45 — white background: DWM glass + opaque black BackColor

Faizan (2026-12-07) confirmed he IS running BUILD 44 (the mini
title says BUILD 44), yet the white background is STILL there
("same thing again"). But the BUILD 44 jarvis.log is COMPLETE —
the handler did NOT hang — and it PROVES both values are
Transparent: BackColor AND DefaultBackgroundColor both read back
ARGB=(0,255,255,255) before AND after the re-set. So the
BackColor/DefaultBackgroundColor approach is EXHAUSTED: a
top-level WinForms Form does NOT become see-through from
BackColor=Transparent (Microsoft's docs: it passes background
painting to the parent control, and a top-level Form has no
parent, so it paints opaque white); the WebView2's transparent
pixels show the Form's opaque white surface. The property values
were correct and irrelevant.
Fix (jarvis_build45.py, wired in _run_mini): DWM glass —
DwmExtendFrameIntoClientArea(hwnd, margins{-1,-1,-1,-1}) in the
before_show handler (UI thread, before first Show), re-applied
in the loaded handler — PLUS Form BackColor = opaque Black
ARGB=(255,0,0,0) (GDI black = transparent ARGB, the glass
recipe's "paint black" half); DefaultBackgroundColor stays
Transparent and the b36 empty-region blur-behind thread is KEPT
(it makes DWM honour the window's alpha — and now the alpha will
actually be 0). The b42 before_show handler is REPLACED (it set
BackColor to Transparent — the opposite of what BUILD 45 needs)
and the b41 fallback thread is NOT started (it would overwrite
the black); the b44 loaded handler is KEPT. Hygiene: shadow=False
on the cat window, WEBVIEW2_DEFAULT_BACKGROUND_COLOR=0 before
webview.start(), pywebview version via importlib.metadata (6.2.1
has no __version__ — that is why BUILD 43 logged "unknown").
One cosmetic caveat: glass shows the desktop slightly blurred
behind the 180x180 window. If glass is proven not to work (log
shows S_OK + black BackColor and the window is still white), the
next build is TransparencyKey (BUILD45-PLAN-TRANSPARENCYKEY.md)
— not another Transparent variant. The mini title now says
BUILD 45 and the Settings list tops at BUILD 45. Tests 1162 +
new (see tests/test_build45.py).

## BUILD 46 — white background: TransparencyKey (magenta #FF00FF) + env var removed

Faizan (2026-12-08) ran BUILD 45 (the mini title says BUILD 45)
and sent the BUILD45 log: the glass call SUCCEEDED — DWM
composition True, BackColor opaque Black ARGB=(255,0,0,0),
DefaultBackgroundColor Transparent ARGB=(0,255,255,255),
ExtendFrameIntoClientArea HRESULT=0x00000000 (S_OK) twice
(before_show + loaded re-apply) — yet the white background
PERSISTED, and the Settings page + chat box went GONE completely
(the cat WAS visible). So DWM glass is EXHAUSTED too, the same
way BackColor=Transparent was exhausted by the BUILD 44 log: the
white is painted below those properties, most likely by
WebView2's own DirectComposition surface. The missing
text/Settings windows' prime suspect is the
WEBVIEW2_DEFAULT_BACKGROUND_COLOR=0 env var — the ONLY BUILD 45
change affecting ALL WebView2 windows — so BUILD 46 REMOVES it
entirely; the text and Settings windows go back to exactly how
BUILD 44 created them.
Fix (jarvis_build46.py, wired in _run_mini): WinForms
TransparencyKey = BackColor = magenta #FF00FF (the
Microsoft/Telerik-documented mechanism for a top-level Form;
see BUILD45-PLAN-TRANSPARENCYKEY.md — 0 magenta-ish pixels in
all 6 part PNGs and none in the page source, so the character
cannot be keyed away; black is unusable as the key because the
sunglasses, shirt and 'dox' text are black). The before_show
handler (UI thread, before first Show) sets BackColor +
TransparencyKey to magenta and DefaultBackgroundColor to
Transparent, and logs all three ARGB read-backs + whether the
Form is a layered window (WS_EX_LAYERED — the key must set it)
to jarvis.log (area BUILD46); the loaded handler re-applies the
key through the single-Invoke pattern. NOT registered in
BUILD 46: the glass handlers (Black conflicts with the magenta
key), the BUILD 44 loaded handler (Transparent overwrites the
magenta key), the BUILD 42 handler, the BUILD 41 fallback
thread, and the BUILD 36 DWM thread (one variable at a time —
TransparencyKey alone). If the BUILD46 log shows the key IS
applied (layered True) but the box stays white, the colour key
is not reaching the WebView2 child surface and the next step is
a direct WebView2 host (plan §4 Option B) — not another
Transparent variant. The mini title now says BUILD 46 and the
Settings list tops at BUILD 46. Tests 1209 +
new (see tests/test_build46.py).

## BUILD 47 — flicker: candidate (a) — transparent=True removed + WS_EX_COMPOSITED, b46 key kept

Faizan (2026-12-09) ran BUILD 46 (the mini title says BUILD 46)
and confirmed the white background is GONE ("good now the
background is gone") and the chat box + Settings are BACK —
but the character FLICKERS heavily: parts load, then flicker,
then some disappear again, at pixel level (sometimes the tail
and half of the head vanish). BUILD47-PLAN.md §1 attributes this
to DWM compositing the Form's colour-keyed layered bitmap and
the WebView2 DirectComposition visual on different schedules —
a child HWND cannot participate in its parent's TransparencyKey.
The plan's primary fix was Option B (DirectComposition visual
hosting), gated on a mandatory Windows SPIKE
(spike_composition.py, NOT bundled in the exe). The spike ran on
the GitHub Actions Windows runner 2026-12-10 (run 48504289074)
and returned NO-GO — all six steps FAILED: Step 1 (WinRT
Compositor) could not be created — the `winrt` package is missing
(ModuleNotFoundError, its pip install failed silently), the
`webview2` package exposes no compositor factory, and ctypes
RoActivateInstance failed with HRESULT 0x80070005
(E_ACCESSDENIED, compositor class not activatable). Steps 2-6
were all blocked on step 1. WebView2 runtime 158.0.4370.61 WAS
present (Step 0). Per BUILD47-PLAN.md §3/§6, Option B does NOT
proceed — BUILD 47 falls back to candidate (a), which Faizan
approved 2026-12-10.
Fix (jarvis_build47.py, wired in _run_mini): (1) remove
`transparent=True` from the cat window's `create_window` call
(keep `background_color="#000000"`, `frameless=True`,
`on_top=True`, `shadow=False`). The b46 handler still sets
`DefaultBackgroundColor = Transparent` directly on
`native.webview`, so the end state is the same (magenta key,
transparent WebView2 background) — but reached without
`SupportsTransparentBackColor` and without pywebview's
Show()/Hide() hack. (2) Add `WS_EX_COMPOSITED` (0x02000000) to
the cat window in a new `before_show` handler (UI thread,
before first Show), logging the exstyle before/after to
jarvis.log (area BUILD47). The b46 before_show + loaded
handlers are UNCHANGED and still registered (the b47 handler
runs alongside them and touches NO colour property); the b46
TransparencyKey stays exactly as BUILD 46 set it. Honest
estimate (plan §2a/§2e): ~10-15% chance of fixing the flicker
— candidate (a) changes how the Form's own background is
painted (which sits behind the WebView2 and is keyed out
anyway), not the layered + DirectComposition combination the
plan blames. It is a hypothesis test, NOT a proven fix. Do NOT
claim the flicker is fixed — only Faizan's video on his PC
proves whether it changed. If it also fails, the next step is
NOT another colour/property variant — it is to revisit Option
B's interop path (e.g. a small prebuilt C# helper DLL) or
Option C (Form.Region), with Faizan's approval. The mini title
now says BUILD 47 and the Settings list tops at BUILD 47.
Tests 1265 + new (see tests/test_build47.py).

## BUILD 48 — revert candidate (a) + glow removed + immediate load

Faizan tested BUILD 47 (candidate (a)) on his PC on
2026-12-11 and it FAILED WORSE: the character still does not
load properly, now the HANDS vanish too, there is a glowing
effect around the character, the tail leaves an outline trail
behind it when it moves, and the character must load
immediately. Candidate (a) is therefore REVERTED, and all
four reported problems are fixed together:

1. WINDOW CONFIG REVERT (jarvis.py): the b47 before_show
   registration is REMOVED — WS_EX_COMPOSITED double-buffered
   painting fights the WebView2 DirectComposition child, so
   vacated regions are not repainted promptly (the tail
   outline trail, the vanishing hands) — and transparent=True
   is RESTORED on the cat window: the exact BUILD 46 window
   config, the known-best state (white background gone via
   the b46 TransparencyKey, chat + Settings back). The b46
   before_show + loaded handlers are untouched;
   jarvis_build47.py stays in the repo and stays bundled,
   simply no longer wired.
2. GLOW REMOVED (dextor-cat.src.html, rebuilt into
   dextor-cat.html): the canvas carried a CSS drop-shadow
   filter (cyan + gold aura, mood-coloured variants) — that
   WAS the glowing effect Faizan asked about, and it forced a
   full-canvas filter repaint every frame. Deleted. Plus the
   edge fringe: antialias:false, alphaTest:0.5 on the part
   (and mouth) materials, NearestFilter on the part textures
   with mipmaps off — no partial-alpha edge pixel can blend
   with the magenta form into a pinkish halo the colour key
   cannot remove (the key removes only exact #FF00FF). Hard
   pixel edges are the intended look: the character is
   Faizan's pixel-art image, used exactly as he made it. No
   animation, pivot, camera, size or character-image change.
3. IMMEDIATE LOAD (jarvis_build48.py + the cat page): the cat
   window is created hidden; the page preloads ALL 7 part
   textures (tail, legs, body, armL, armR, head, head-sleep),
   renders one full frame, starts the animation loop, then
   signals Python (JsApi.native_cat_ready) and only then is
   the window shown — the character appears complete
   instantly, no pop-in (the shirt-loading delay reported
   since BUILD 42). A 5-second fallback timer in the b48
   ready gate shows the window regardless, so the cat can
   NEVER stay invisible if the signal fails; the gate shows
   exactly once and logs to jarvis.log (area BUILD48).

Honest note: BUILD 48 does NOT claim the flicker is
eliminated. The flicker's root is the TransparencyKey +
DirectComposition combination (BUILD47-PLAN.md §1); removing
WS_EX_COMPOSITED returns to the BUILD 46 flicker level at
worst, and the hard edges + deleted CSS filter may reduce
its visibility — but only Faizan's video on his PC proves
what changed. No BackColor=Transparent setters (BUILD 44
exhausted), no DWM glass (BUILD 45 exhausted), no key-colour
switch, no animation throttling. If parts still vanish, the
next step is NOT another colour/property variant — it is
Option B's interop path (e.g. a small prebuilt C# helper
DLL) or Option C (Form.Region), with Faizan's approval. The
mini title now says BUILD 48 and the Settings list tops at
BUILD 48. Tests 1299 + new (see tests/test_build48.py).

## BUILD 49 — Dextor does it + hands blend + tail border trail root cause + black outline

Faizan tested BUILD 48 on his PC (2026-12-15): told to open
his own settings page, or to go to the top right corner,
Dextor said "I can't, I am stuck in this chat box"; his hands
looked broken/detached; "the tail border line stays behind
when the tail is in motion"; and he asked for black colour
around the character body hugging its shape (explicitly NOT a
box), size unchanged. All fixed together:

1. DEXTOR DOES IT (jarvis_build49.py + jarvis.py + backend.py):
   settings-open ("settings kholo", "open your settings") and
   move-to-spot ("top right corner mein jao", "neeche left
   mein betho", "center mein ao", all 9 spots, English +
   Roman Urdu) are parsed in Python in native_chat and the voice/full-HUD
   command path BEFORE the brain and actually done — native_open_settings shows the
   standalone Settings window; the cat window moves to the
   spot and the roam loop holds there 2 minutes. Root cause
   of the refusal: no handler/tool existed, so the free model
   improvised it. The full and fast brain prompts now also
   state he has a body on the desktop and must never claim
   he is stuck in a chat box. Windows' own settings and
   questions about settings are not hijacked.
2. HANDS BLEND (recut_build49.py): the BUILD 42 WHITE shoulder
   cap disc read as a detached white ball on the black shirt.
   It is now a BLACK sleeve disc (radius 30px) centred on the
   shoulder pivot — rotation-invariant, merges into the shirt
   like the sleeve in Faizan's drawing; the white forearm/hand
   outside the disc is pixel-unchanged and swings out of the
   sleeve as one limb in rest/talking/wave/coffee poses.
3. TAIL BORDER TRAIL — ROOT CAUSE FOUND in the part PNGs:
   dextor-part-body.png contained stray disconnected border
   pixels belonging to the tail (outline loop x>463), both
   arms and the cheeks. In the BODY part they never move with
   the tail/arm, so the border line literally stayed behind.
   The body part is now only its one main shirt component
   (2,956 stray opaque px removed, main 62,532 px untouched).
   Secondary hardening tried: opaque exact-magenta clear in
   the exe — it caused a solid magenta box on Faizan's PC
   (canvas pixels are not TransparencyKey-keyed) and was
   REVERTED in BUILD 50 (below). No exhausted
   approach retried (no BackColor setters, no DWM glass, no
   WS_EX_COMPOSITED, no key-colour switch). Trail elimination
   is NOT claimed — only Faizan's video on his PC proves it;
   if a trail remains, the next step is the C# helper DLL
   per-pixel alpha or Form.Region route, his decision.
4. BLACK OUTLINE (dextor-cat.src.html): per-part outline
   shader dilates each part's alpha (6 texels — Faizan picked
   the thinner #2 of four shown, half the first 12) and paints
   hard-edged black just outside it, behind all parts so only
   the outer silhouette outline shows — hugging the body, not
   a box, no glow colour, no pink fringe over the magenta key.
5. SIZE UNCHANGED: CHAR_H/CHAR_W, pivots, camera FOV/distance
   and window size untouched; outline grows outward only.

The mini title now says BUILD 49 and the Settings list tops
at BUILD 49. Tests: 1361 total (1340 before + 21 BUILD 49 tests);
older marker/arm/body assertions updated to the BUILD 49
invariants they supersede. NOT pushed/uploaded — Faizan must
approve the upload separately (HARD RULE).

## BUILD 50 — magenta box revert (transparent clear restored)

Faizan tested BUILD 49 on his PC (2026-12-15) and sent a
screenshot: a solid magenta rectangle around the character.
Cause: BUILD 49 changed the cat page clear in the exe
(file:// KEY_MODE) to alpha:false + opaque magenta clear,
assuming the WinForms TransparencyKey would remove canvas
magenta pixels. It does NOT — WebView2 canvas pixels are not
TransparencyKey-keyed. Transparency in BUILD 46-48 worked
because canvas alpha 0 let the form's magenta show through
and THAT was keyed. Opaque magenta canvas = visible magenta
box.

BUILD 50 reverts dextor-cat.src.html to the BUILD 48 clear
exactly: WebGLRenderer alpha:true always,
renderer.setClearColor(0x000000, 0), KEY_MODE removed
entirely, with an honest comment so the opaque key-colour
clear is never reintroduced. Everything else from BUILD 49
stays: brain settings/move commands, black sleeve hands
blend, stray border pixels removed from the body part (the
tail-trail root-cause fix; part PNGs untouched), black
silhouette outline 6 texels, antialias off / alphaTest /
NearestFilter / preload gate, size unchanged.

The mini title now says BUILD 50 and the Settings list tops
at BUILD 50 (the BUILD 49 entry's opaque-clear claim is
corrected there and above). Tests: see tests/test_build50.py;
the old opaque-clear assertions became regression guards
asserting the transparent clear and that KEY_MODE / opaque
magenta clear are ABSENT. Final transparency proof is
Faizan's PC screenshot. NOT pushed/uploaded — Faizan must
approve the upload separately (HARD RULE).
