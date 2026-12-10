# BUILD 47 SPIKE — how to run it and read the verdict

## What this is

BUILD 46 fixed the white background (TransparencyKey) but the
character **flickers heavily** — body parts load, then flicker, then
some vanish at pixel level (tail, half a head). The plan
(`BUILD47-PLAN.md` §1) attributes this to DWM compositing the
Form's colour-keyed layered bitmap and the WebView2
DirectComposition visual on different schedules. The fix (Option B,
§2c/§3) is to host WebView2 directly as a DirectComposition visual
(no layered window, no colour key, no child HWND).

`spike_composition.py` is the **mandatory go/no-go gate** for that
fix. It attempts the WinRT + WebView2 interop from Python on a
Windows machine and logs a PASS/FAIL per step plus a final
GO / NO-GO verdict. It is a **standalone script, NOT bundled in the
exe** (it is in no PyInstaller add-data list) and it does not touch
any app code.

## How to trigger it (GitHub Actions)

1. Go to the repo **Actions** tab → workflow
   **"BUILD 47 Spike - Composition (manual)"**.
2. Click **Run workflow** → branch **main** → **Run workflow**.
3. Wait for the run to finish (a few minutes). The job is marked
   **success** on GO and **failed** on NO-GO — that is the signal.
4. Download the **`spike-composition-log`** artifact from the run
   (it is uploaded either way). The console log in the run shows
   the same text.

## How to run it on a Windows PC directly

```
python spike_composition.py
```

Requirements: Python 3.12 + WebView2 runtime. The script tries, in
order: the `winrt` package (`pip install winrt`), the `webview2`
package (`pip install webview2`), and pythonnet
(`pip install pythonnet`) with the WebView2 .NET Core assembly
(path via the `WEBVIEW2_CORE_DLL` env var). If a package is
missing, the script logs that and uses its fallback path — it
never crashes on a missing package.

## How to read the verdict

The end of the log has a step-by-step table and the verdict:

```
========== SPIKE SUMMARY ==========
  Step 1 [PASS] WinRT Compositor created — via winrt package (Compositor())
  Step 2 [PASS] DesktopWindowTarget created — HWND=0x..., root visual present
  Step 3 [PASS] WebView2 composition controller created — via pythonnet + Microsoft.Web.WebView2.Core
  Step 4 [PASS] DefaultBackgroundColor = Transparent — reads back ARGB=(0,0,0,0)
  Step 5 [PASS] RootVisualTarget + navigate — RootVisualTarget set, bounds 180x180, test page loaded
  Step 6 [PASS] Visual alive 10 s — 10 heartbeats, no error

VERDICT: GO — all six steps passed. ...
```

- **GO** (exit code 0): all six steps passed. BUILD 47 may proceed
  to implement Option B (`jarvis_build47.py` + wiring, per
  `BUILD47-PLAN.md` §4).
- **NO-GO** (exit code 1): at least one step failed. The summary
  says which step(s). BUILD 47 does **not** attempt the
  composition host.

## What a NO-GO at each step means

| Step | Fails | It means |
|------|-------|----------|
| 1 — WinRT Compositor | No usable Compositor object | Python cannot obtain a WinRT Compositor here. If the `winrt` package is missing and raw activation gives no callable object, Option B needs the `winrt` package as a hard dependency (or a C# helper DLL). If `RoActivateInstance` itself fails, WinRT activation is unavailable in this environment (e.g. no desktop session). |
| 2 — DesktopWindowTarget | No target, or the test window cannot be created | A visual cannot be attached to a window here (or there is no desktop session on the runner). Option B cannot attach a visual to a window here. |
| 3 — WebView2 controller | No composition controller from any path | No reachable WebView2 composition path from Python. Blocked until a path is found (a C# helper DLL wrapping the controller, or the WebView2 SDK COM definitions added to a follow-up spike). |
| 4 — Transparent background | Background cannot be set/read back as ARGB (0,0,0,0) | The visual would be opaque and the white background would return. Option B is not viable. |
| 5 — RootVisualTarget / navigate | Target, bounds, or navigation fails | The page does not render into the visual. Check for a RootVisualTarget type mismatch between the winrt and .NET projections. Option B is not viable as wired here. |
| 6 — 10 s live | Visual dies or stops presenting within 10 s | The composition host is unstable. Option B is not viable. |

## What happens next

- **GO:** implement BUILD 47 per `BUILD47-PLAN.md` §4 (new
  `jarvis_build47.py`, wiring in `jarvis.py` `_run_mini` with a
  fallback to the BUILD 46 pywebview cat window, tests, then
  push/build/deliver — with Faizan's approval for the upload
  itself).
- **NO-GO:** BUILD 47 falls back to candidate (a) — remove
  `transparent=True` for the cat window + add `WS_EX_COMPOSITED`
  in the `before_show` handler, keeping the b46 TransparencyKey
  (a 2-line change; see `BUILD47-PLAN.md` §3/§6). Do NOT force
  the composition host after a failed spike.

## Limitations (honest)

- Step 6 confirms the visual is **live** and the page animates
  without error for 10 s. It does **not** visually confirm
  per-pixel alpha (no screenshot on a headless runner). Visual
  confirmation needs a real desktop + a human eye (Faizan's
  video in BUILD 47 §5).
- If the spike cannot run in Actions at all (e.g. no desktop
  session / no WebView2 runtime on the runner), that itself is a
  no-go finding — the log will say so, and BUILD 47 falls back
  to candidate (a).
- On non-Windows (e.g. a Linux VM) the script detects the
  platform and reports NO-GO with "not Windows" instead of
  raising. That is the expected dry-run result, not a spike
  failure.
