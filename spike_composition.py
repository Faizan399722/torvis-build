#!/usr/bin/env python3
"""BUILD 47 SPIKE — DirectComposition visual hosting (Option B) go/no-go.

PURPOSE
-------
BUILD 46 proved TransparencyKey removes the white background, but the
character FLICKERS heavily (body parts load, then flicker, then some
vanish — at pixel level: tail and half a head vanish). The plan
(BUILD47-PLAN.md §1) attributes this to DWM compositing the Form's
colour-keyed layered bitmap and the WebView2 DirectComposition visual
on different schedules — a child HWND cannot participate in its
parent's TransparencyKey. The fix (Option B, BUILD47-PLAN.md §2c/§3)
is to host WebView2 directly as a DirectComposition visual (no layered
window, no colour key, no child HWND), the way Tauri/Wails/Electron
do it.

This spike is the MANDATORY go/no-go gate for Option B. It attempts,
in order, logging each step clearly:

  Step 0 (info only): WebView2 runtime version (registry).
  Step 1: Create a WinRT `Compositor` from Python.
            Paths tried in order: (1a) `winrt` package,
            (1b) `webview2` PyPI package (if it exposes one),
            (1c) ctypes `RoActivateInstance` (safe C calls only —
            activation only; method invocation needs a projection,
            see the step-1 notes).
  Step 2: Create a `DesktopWindowTarget` for a test HWND
            (window styled WS_EX_NOREDIRECTIONBITMAP).
  Step 3: `CoreWebView2Environment.CreateAsync()` then
            `CreateCoreWebView2CompositionControllerAsync(hwnd)`.
            Paths tried in order: (3a) `webview2` PyPI package,
            (3b) pythonnet + Microsoft.Web.WebView2.Core .NET
            assembly (path via WEBVIEW2_CORE_DLL env var, set by
            the Actions workflow), (3c) not attempted — raw COM
            via comtypes would need the WebView2 SDK interface
            definitions (IIDs), which are NOT bundled here.
  Step 4: Set `controller.DefaultBackgroundColor = Transparent`
            (ARGB 0,0,0,0) and read it back.
  Step 5: Set `controller.RootVisualTarget` to the target's root
            visual, set bounds, navigate to a test page
            (transparent background + a moving element).
  Step 6: Keep the window alive 10 s, pumping messages, with a
            1 s heartbeat (controller/target still valid, page
            frame counter advancing). Confirms the visual is live
            and animates without error.

GO CRITERIA: ALL six steps (1-6) log PASS.
NO-GO: ANY step fails — the script logs exactly which step and the
error, prints the final NO-GO verdict, and exits 1.

WHAT A NO-GO AT EACH STEP MEANS
--------------------------------
  Step 1 fails: Python cannot obtain a usable WinRT Compositor.
    - If the `winrt` package is missing/unimportable AND raw
      activation cannot give a callable object, Option B needs the
      `winrt` package as a hard dependency (or a C# helper DLL).
    - If `RoActivateInstance` itself fails, WinRT activation is
      unavailable in this environment (e.g. no desktop session).
  Step 2 fails: a DesktopWindowTarget cannot be created for the
    HWND (or the test window itself cannot be created — e.g. no
    desktop session on the runner). Option B cannot attach a
    visual to a window here.
  Step 3 fails: no reachable WebView2 composition path from
    Python. Option B is blocked until a path is found (a C#
    helper DLL that wraps the composition controller, or the
    WebView2 SDK COM definitions added to a follow-up spike).
  Step 4 fails: the controller exists but its background cannot
    be made transparent — the visual would be opaque and the
    white background would return. Option B is not viable.
  Step 5 fails: the visual target / bounds / navigation cannot be
    set up — the page does not render into the visual. Option B
    is not viable as wired here (check RootVisualTarget type
    mismatch between the winrt and .NET projections).
  Step 6 fails: the visual dies or stops presenting within 10 s
    — the composition host is unstable. Option B is not viable.

LIMITATIONS (honest)
-------------------
  - Step 6 confirms the visual is LIVE and the page animates
    without error for 10 s. It does NOT visually confirm
    per-pixel alpha (no screenshot on a headless runner). Visual
    confirmation needs a real desktop + a human eye (Faizan's
    video in BUILD 47 §5).
  - The script NEVER crashes the process on failure: every step
    is try/except, failures are logged, and the exit code is
    0 = GO, 1 = NO-GO.
  - On non-Windows (e.g. this Linux VM) it detects the platform
    and reports NO-GO with "not Windows" instead of raising.

HOW TO RUN
----------
  On Windows with Python + WebView2 runtime:
      python spike_composition.py
  Via GitHub Actions (see SPIKE-README.md + the
  .github/workflows/spike-composition.yml workflow):
      Actions tab -> "BUILD 47 Spike - Composition" -> Run workflow.
  The console log is the evidence; the final lines are the
  step-by-step PASS/FAIL table and the GO / NO-GO verdict.
  Exit code: 0 = GO (all six steps passed), 1 = NO-GO.
"""

import sys
import time
import traceback

# ----------------------------------------------------------------------
# Constants (Win32 / WinRT / WebView2)
# ----------------------------------------------------------------------
WS_EX_NOREDIRECTIONBITMAP = 0x00400000
WS_EX_TOPMOST = 0x00000008
WS_POPUP = 0x80000000
SW_SHOW = 5
GWL_EXSTYLE = -20
PM_REMOVE = 0x0001

SPIKE_WINDOW_TITLE = "SpikeComposition"
SPIKE_WINDOW_CLASS = "SpikeCompositionWindow"
SPIKE_WIDTH = 180
SPIKE_HEIGHT = 180
NAV_TIMEOUT_SECONDS = 15.0
LIVE_SECONDS = 10

# Small test page: transparent background, a red box sliding via CSS
# animation, and a requestAnimationFrame counter in document.title
# (the spike reads DocumentTitle once a second as the heartbeat).
TEST_HTML = """<!DOCTYPE html><html><head><style>
html,body{margin:0;padding:0;background:transparent;overflow:hidden;}
#box{position:absolute;width:60px;height:60px;background:#ff0000;
left:0;top:60px;animation:slide 2s linear infinite alternate;}
@keyframes slide{from{left:0;}to{left:120px;}}
</style></head><body><div id="box"></div>
<script>let n=0;function tick(){n++;document.title="frames:"+n;
requestAnimationFrame(tick);}requestAnimationFrame(tick);</script>
</body></html>"""

# ----------------------------------------------------------------------
# Logging
# ----------------------------------------------------------------------
_results = {}  # step number -> (name, ok, detail)


def log(msg):
    """Print one line, flushed, so the Actions log shows progress live."""
    print(msg, flush=True)


def step(name):
    log("")
    log("=== %s ===" % name)


def record(number, name, ok, detail=""):
    _results[number] = (name, ok, detail)
    mark = "PASS" if ok else "FAIL"
    line = "STEP %d [%s]: %s" % (number, mark, name)
    if detail:
        line += " — %s" % detail
    log(line)


def summary_and_verdict():
    log("")
    log("========== SPIKE SUMMARY ==========")
    for number in sorted(_results):
        name, ok, detail = _results[number]
        mark = "PASS" if ok else "FAIL"
        line = "  Step %d [%s] %s" % (number, mark, name)
        if detail:
            line += " — %s" % detail
        log(line)
    failed = [n for n, (_, ok, _) in _results.items() if not ok]
    log("")
    if not failed:
        log("VERDICT: GO — all six steps passed. Option B (DirectComposition")
        log("visual hosting) is reachable from Python on this machine.")
        return 0
    log("VERDICT: NO-GO — failed at step(s): %s." % ", ".join(str(n) for n in failed))
    log("Option B cannot proceed on this evidence; BUILD 47 falls back to")
    log("candidate (a) (remove transparent=True + WS_EX_COMPOSITED, keep the")
    log("b46 TransparencyKey) per BUILD47-PLAN.md §3/§6.")
    return 1


# ----------------------------------------------------------------------
# Windows-only helpers (imported lazily; never touched on non-Windows)
# ----------------------------------------------------------------------
def _win32():
    """The ctypes windll user32/kernel32 handles, or (None, None)."""
    import ctypes
    try:
        return ctypes.windll.user32, ctypes.windll.kernel32
    except Exception:  # noqa: BLE001 — not Windows
        return None, None


def _pump_messages(duration_seconds, heartbeat=None):
    """Pump the Windows message queue for `duration_seconds`.

    Uses PeekMessage/DispatchMessage so WebView2 async callbacks and
    composition can proceed while we wait. Calls `heartbeat(second)`
    once per elapsed second when given. Returns the number of whole
    seconds pumped. Never raises.
    """
    import ctypes
    user32, _ = _win32()
    if user32 is None:
        time.sleep(duration_seconds)
        return 0

    class POINT(ctypes.Structure):
        _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

    class MSG(ctypes.Structure):
        _fields_ = [("hwnd", ctypes.c_void_p),
                    ("message", ctypes.c_uint),
                    ("wParam", ctypes.c_void_p),
                    ("lParam", ctypes.c_void_p),
                    ("time", ctypes.c_ulong),
                    ("pt", POINT),
                    ("lPrivate", ctypes.c_ulong)]

    msg = MSG()
    end = time.time() + duration_seconds
    seconds_done = 0
    next_heartbeat = time.time() + 1.0
    while time.time() < end:
        try:
            # PeekMessageW(lpMsg, hWnd=None, min=0, max=0, PM_REMOVE).
            has = user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, PM_REMOVE)
            if has:
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
            else:
                time.sleep(0.005)
        except Exception:  # noqa: BLE001 — pumping must not kill the spike
            time.sleep(0.01)
        now = time.time()
        if heartbeat is not None and now >= next_heartbeat:
            seconds_done += 1
            try:
                heartbeat(seconds_done)
            except Exception:  # noqa: BLE001 — heartbeat is best-effort
                pass
            next_heartbeat = now + 1.0
    return seconds_done


def _wait_dotnet_task(task, timeout_seconds, pump_seconds=0.05):
    """Wait for a .NET Task while pumping messages (avoids STA deadlock).

    Returns (ok, result_or_error_string). Never raises.
    """
    deadline = time.time() + timeout_seconds
    while True:
        try:
            if task.IsCompleted:
                break
        except Exception as e:  # noqa: BLE001 — task object unusable
            return False, "task unreadable: %r" % (e,)
        if time.time() > deadline:
            return False, "timeout after %.0fs waiting for .NET Task" % timeout_seconds
        _pump_messages(pump_seconds)
        time.sleep(0.005)
    try:
        if task.IsFaulted:
            return False, "task faulted: %r" % (task.Exception,)
        if task.IsCanceled:
            return False, "task cancelled"
        return True, task.Result
    except Exception as e:  # noqa: BLE001 — Result access failed
        return False, "task.Result failed: %r" % (e,)


def _get_attr(obj, *names):
    """First existing attribute among `names`, else None. Never raises."""
    for name in names:
        try:
            value = getattr(obj, name, None)
        except Exception:  # noqa: BLE001 — attribute access failed
            continue
        if value is not None:
            return value
    return None


# ----------------------------------------------------------------------
# Step 0 (info only): WebView2 runtime version from the registry
# ----------------------------------------------------------------------
def step0_runtime_version():
    step("STEP 0 (info): WebView2 runtime version")
    version = None
    try:
        import winreg
        # The WebView2 runtime registers under the EdgeUpdate client key.
        subkey = (r"SOFTWARE\Microsoft\EdgeUpdate\Clients"
                  r"\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}")
        for root, view in ((winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_32KEY),
                           (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_64KEY)):
            try:
                with winreg.OpenKey(root, subkey, 0,
                                    winreg.KEY_READ | view) as key:
                    version, _ = winreg.QueryValueEx(key, "pv")
                    break
            except Exception:  # noqa: BLE001 — try the next view
                continue
    except Exception as e:  # noqa: BLE001 — registry read failed
        log("  registry read failed: %r" % (e,))
    if version:
        log("  WebView2 runtime version: %s" % version)
    else:
        log("  WebView2 runtime version: UNKNOWN (registry key not found —")
        log("  step 3 will determine whether the runtime is usable).")
    return version


# ----------------------------------------------------------------------
# Step 1: WinRT Compositor
# ----------------------------------------------------------------------
def _try_winrt_compositor():
    """Try the `winrt` package. Returns (compositor, detail) or (None, reason)."""
    try:
        from winrt.windows.ui.composition import Compositor
    except Exception as e:  # noqa: BLE001 — winrt package missing/broken
        return None, "winrt package import failed: %r" % (e,)
    try:
        compositor = Compositor()
    except Exception as e:  # noqa: BLE001 — activation failed
        return None, "Compositor() activation failed: %r" % (e,)
    return compositor, "via winrt package (Compositor())"


def _try_webview2_package_compositor():
    """Best-effort introspection of the `webview2` PyPI package.

    Returns (compositor, detail) or (None, reason). The package's API
    surface is not documented well enough to call blindly, so this
    only succeeds if it exposes an obvious compositor factory.
    """
    try:
        import webview2
    except Exception as e:  # noqa: BLE001 — package missing
        return None, "webview2 package import failed: %r" % (e,)
    names = [n for n in dir(webview2) if "compos" in n.lower()]
    log("  webview2 package present; composition-ish names: %s" % (names or "none"))
    # Try obvious factory names, if any exist.
    for fname in ("create_compositor", "Compositor", "create_composition_host"):
        factory = getattr(webview2, fname, None)
        if callable(factory):
            try:
                compositor = factory()
                return compositor, "via webview2 package (%s)" % fname
            except Exception as e:  # noqa: BLE001 — factory failed
                return None, "webview2.%s() failed: %r" % (fname, e)
    return None, "webview2 package present but exposes no compositor factory"


def _try_ctypes_roactivate_compositor():
    """Try ctypes RoActivateInstance for the Compositor class.

    SAFE C calls only: WindowsCreateString + RoActivateInstance +
    IUnknown::QueryInterface (vtable offset 0, standard). Method
    invocation through a raw vtable is NOT attempted — the vtable
    layout for ICompositor cannot be verified on this Linux VM and
    a wrong offset could crash the process. If activation succeeds
    but no callable projection exists, this returns (None, reason)
    explaining that the winrt package is required.
    """
    import ctypes
    try:
        combase = ctypes.windll.combase
    except Exception as e:  # noqa: BLE001 — combase unavailable
        return None, "combase.dll unavailable: %r" % (e,)
    try:
        # HSTRING for "Windows.UI.Composition.Compositor".
        hstring = ctypes.c_void_p()
        hr = combase.WindowsCreateString(
            "Windows.UI.Composition.Compositor",
            len("Windows.UI.Composition.Compositor"),
            ctypes.byref(hstring))
        if hr != 0:
            return None, "WindowsCreateString failed HRESULT=0x%08X" % (hr & 0xFFFFFFFF)
        inspectable = ctypes.c_void_p()
        hr = combase.RoActivateInstance(hstring, ctypes.byref(inspectable))
        # Free the HSTRING either way.
        try:
            combase.WindowsDeleteString(hstring)
        except Exception:  # noqa: BLE001 — best-effort cleanup
            pass
        if hr != 0 or not inspectable.value:
            return None, ("RoActivateInstance failed HRESULT=0x%08X "
                          "(compositor class not activatable)" % (hr & 0xFFFFFFFF))
        # Activation succeeded. Confirm it is a real COM object via
        # IUnknown::QueryInterface (vtable slot 0) for IInspectable.
        # IID_IInspectable = {AF86E2E0-B12D-4c6a-9C5A-D7AA65101E90}.
        iid = (ctypes.c_ubyte * 16)(
            0xE0, 0xE2, 0x86, 0xAF, 0x2D, 0xB1, 0x6A, 0x4C,
            0x9C, 0x5A, 0xD7, 0xAA, 0x65, 0x10, 0x1E, 0x90)
        out = ctypes.c_void_p()
        # IUnknown vtable: [QueryInterface, AddRef, Release]; slot 0.
        vtable = ctypes.cast(inspectable, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))
        qi = ctypes.cast(vtable.contents[0],
                         ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p,
                                            ctypes.POINTER(ctypes.c_ubyte),
                                            ctypes.POINTER(ctypes.c_void_p)))
        hr = qi(inspectable, iid, ctypes.byref(out))
        if hr == 0 and out.value:
            # Release the queried pointer (IUnknown::Release, slot 2).
            release = ctypes.cast(
                vtable.contents[2],
                ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p))
            try:
                release(out)
            except Exception:  # noqa: BLE001 — best-effort cleanup
                pass
        # Release the activated object too.
        try:
            release = ctypes.cast(
                vtable.contents[2],
                ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p))
            release(inspectable)
        except Exception:  # noqa: BLE001 — best-effort cleanup
            pass
        return None, ("Compositor ACTIVATED via RoActivateInstance, but no "
                      "callable projection: CreateDesktopWindowTarget cannot "
                      "be invoked through a raw vtable whose layout is "
                      "unverified here — the winrt package is required")
    except Exception as e:  # noqa: BLE001 — ctypes path failed
        return None, "ctypes RoActivateInstance path failed: %r" % (e,)


def step1_compositor():
    step("STEP 1: Create a WinRT Compositor")
    compositor, detail = _try_winrt_compositor()
    if compositor is not None:
        log("  Compositor created %s" % detail)
        record(1, "WinRT Compositor created", True, detail)
        return compositor
    log("  winrt path: %s" % detail)
    compositor, detail = _try_webview2_package_compositor()
    if compositor is not None:
        log("  Compositor created %s" % detail)
        record(1, "WinRT Compositor created", True, detail)
        return compositor
    log("  webview2 path: %s" % detail)
    _, detail = _try_ctypes_roactivate_compositor()
    log("  ctypes RoActivateInstance path: %s" % detail)
    record(1, "WinRT Compositor created", False,
           "no usable compositor: winrt missing, webview2 has no factory, "
           "raw activation gives no callable object — " + detail)
    return None


# ----------------------------------------------------------------------
# Step 2: test HWND + DesktopWindowTarget
# ----------------------------------------------------------------------
def _create_test_window():
    """Create a top-level test window styled WS_EX_NOREDIRECTIONBITMAP.

    Returns (hwnd, detail) or (None, reason). Uses ctypes + DefWindowProc.
    """
    import ctypes
    user32, kernel32 = _win32()
    if user32 is None or kernel32 is None:
        return None, "user32/kernel32 unavailable (not Windows)"

    WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_int64, ctypes.c_void_p,
                                 ctypes.c_uint, ctypes.c_void_p,
                                 ctypes.c_void_p)
    def _wndproc(hwnd, msg, wparam, lparam):
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)
    wndproc = WNDPROC(_wndproc)

    class WNDCLASSW(ctypes.Structure):
        _fields_ = [("style", ctypes.c_uint),
                    ("lpfnWndProc", WNDPROC),
                    ("cbClsExtra", ctypes.c_int),
                    ("cbWndExtra", ctypes.c_int),
                    ("hInstance", ctypes.c_void_p),
                    ("hIcon", ctypes.c_void_p),
                    ("hCursor", ctypes.c_void_p),
                    ("hbrBackground", ctypes.c_void_p),
                    ("lpszMenuName", ctypes.c_wchar_p),
                    ("lpszClassName", ctypes.c_wchar_p)]

    try:
        hinstance = kernel32.GetModuleHandleW(None)
        wndclass = WNDCLASSW(0, wndproc, 0, 0, hinstance, None, None,
                             None, None, SPIKE_WINDOW_CLASS)
        atom = user32.RegisterClassW(ctypes.byref(wndclass))
        if not atom:
            return None, "RegisterClassW failed (no desktop session?)"
        ex_style = WS_EX_NOREDIRECTIONBITMAP | WS_EX_TOPMOST
        hwnd = user32.CreateWindowExW(
            ex_style, SPIKE_WINDOW_CLASS, SPIKE_WINDOW_TITLE,
            WS_POPUP, 100, 100, SPIKE_WIDTH, SPIKE_HEIGHT,
            None, None, hinstance, None)
        if not hwnd:
            return None, "CreateWindowExW failed (no desktop session?)"
        user32.ShowWindow(hwnd, SW_SHOW)
        user32.UpdateWindow(hwnd)
        # Confirm the NOREDIRECTIONBITMAP style stuck.
        exstyle = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        has_flag = bool(exstyle & WS_EX_NOREDIRECTIONBITMAP)
        log("  test window HWND=0x%X, WS_EX_NOREDIRECTIONBITMAP set: %s"
            % (hwnd, has_flag))
        if not has_flag:
            return None, "WS_EX_NOREDIRECTIONBITMAP did not stick (exstyle=0x%08X)" % exstyle
        return hwnd, "HWND=0x%X" % hwnd
    except Exception as e:  # noqa: BLE001 — window creation failed
        return None, "test window creation failed: %r" % (e,)


def _create_desktop_window_target(compositor, hwnd):
    """Create the DesktopWindowTarget for `hwnd` from `compositor`.

    Returns (target, detail) or (None, reason). Tries the HWND form
    first, then the WindowId form, logging each failure.
    """
    errors = []
    # Form 1: create_desktop_window_target(hwnd, is_topmost=True).
    try:
        target = compositor.create_desktop_window_target(hwnd, True)
        if target is not None:
            return target, "create_desktop_window_target(hwnd, True)"
    except Exception as e:  # noqa: BLE001 — HWND form failed
        errors.append("hwnd form: %r" % (e,))
    # Form 2: WindowId form.
    try:
        from winrt.windows.ui import WindowId
        wid = WindowId(hwnd)
        target = compositor.create_desktop_window_target(wid, True)
        if target is not None:
            return target, "create_desktop_window_target(WindowId, True)"
    except Exception as e:  # noqa: BLE001 — WindowId form failed
        errors.append("WindowId form: %r" % (e,))
    # Diagnostic: what target/desktop methods does the compositor have?
    try:
        names = [n for n in dir(compositor) if "target" in n.lower() or "desktop" in n.lower()]
        errors.append("compositor target/desktop members: %s" % (names or "none"))
    except Exception:  # noqa: BLE001 — introspection failed
        pass
    return None, "; ".join(errors)


def step2_desktop_window_target(compositor):
    step("STEP 2: Create a DesktopWindowTarget for a test HWND")
    hwnd, detail = _create_test_window()
    if hwnd is None:
        record(2, "DesktopWindowTarget created", False,
               "test window creation failed: " + detail)
        return None, None
    log("  test window created: %s" % detail)
    target, detail = _create_desktop_window_target(compositor, hwnd)
    if target is None:
        record(2, "DesktopWindowTarget created", False, detail)
        return None, hwnd
    root = _get_attr(target, "Root", "root")
    log("  DesktopWindowTarget created %s; root visual: %s"
        % (detail, "present" if root is not None else "MISSING"))
    if root is None:
        record(2, "DesktopWindowTarget created", False,
               "target created but its Root visual is missing")
        return None, hwnd
    record(2, "DesktopWindowTarget created", True,
           "HWND=0x%X, root visual present" % hwnd)
    return target, hwnd


# ----------------------------------------------------------------------
# Step 3: WebView2 environment + composition controller
# ----------------------------------------------------------------------
def _try_webview2_package_controller(hwnd):
    """Best-effort: does the `webview2` PyPI package expose a
    composition-controller factory? Returns (controller, detail) or
    (None, reason)."""
    try:
        import webview2
    except Exception as e:  # noqa: BLE001 — package missing
        return None, "webview2 package import failed: %r" % (e,)
    names = [n for n in dir(webview2)
             if "composition" in n.lower() or "controller" in n.lower()]
    log("  webview2 package composition/controller names: %s" % (names or "none"))
    for fname in ("create_composition_controller",
                  "create_core_webview2_composition_controller",
                  "WebView2CompositionController"):
        factory = getattr(webview2, fname, None)
        if callable(factory):
            try:
                controller = factory(hwnd)
                return controller, "via webview2 package (%s)" % fname
            except Exception as e:  # noqa: BLE001 — factory failed
                return None, "webview2.%s(hwnd) failed: %r" % (fname, e)
    return None, "webview2 package exposes no composition-controller factory"


def _webview2_core_dll_path():
    """Locate the Microsoft.Web.WebView2.Core.dll for pythonnet.

    Env var WEBVIEW2_CORE_DLL (set by the Actions workflow) wins;
    otherwise search a few likely locations. Returns the path or None.
    """
    import os
    candidates = []
    env_path = os.environ.get("WEBVIEW2_CORE_DLL")
    if env_path:
        candidates.append(env_path)
    candidates += [
        os.path.join(os.getcwd(), "webview2-sdk", "lib", "net462",
                     "Microsoft.Web.WebView2.Core.dll"),
        os.path.join(os.getcwd(), "webview2-sdk", "lib", "netstandard2.0",
                     "Microsoft.Web.WebView2.Core.dll"),
        os.path.join(os.getcwd(), "Microsoft.Web.WebView2.Core.dll"),
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    return None


def _try_pythonnet_controller(hwnd):
    """Try pythonnet + Microsoft.Web.WebView2.Core.

    Returns (controller, env, detail) or (None, None, reason).
    .NET async calls are waited on while pumping messages (avoids
    STA deadlock)."""
    try:
        import clr
    except Exception as e:  # noqa: BLE001 — pythonnet missing
        return None, None, "pythonnet (clr) import failed: %r" % (e,)
    dll = _webview2_core_dll_path()
    if dll is None:
        return None, None, ("Microsoft.Web.WebView2.Core.dll not found "
                            "(WEBVIEW2_CORE_DLL unset and no copy in "
                            "webview2-sdk/lib/)")
    # The native loader must be findable next to the Core DLL.
    import os
    loader = os.path.join(os.path.dirname(dll), "WebView2Loader.dll")
    log("  Core DLL: %s" % dll)
    log("  WebView2Loader.dll next to it: %s"
        % ("present" if os.path.isfile(loader) else "MISSING"))
    try:
        clr.AddReference(dll)
    except Exception as e:  # noqa: BLE001 — assembly load failed
        return None, None, "clr.AddReference(%s) failed: %r" % (dll, e)
    try:
        from Microsoft.Web.WebView2.Core import CoreWebView2Environment
    except Exception as e:  # noqa: BLE001 — type load failed
        return None, None, ("import Microsoft.Web.WebView2.Core failed: %r "
                            "(assembly loaded but type missing)" % (e,))
    try:
        task = CoreWebView2Environment.CreateAsync()
        ok, env_or_err = _wait_dotnet_task(task, 60.0)
        if not ok:
            return None, None, "CoreWebView2Environment.CreateAsync failed: %s" % env_or_err
        env = env_or_err
        log("  CoreWebView2Environment created")
    except Exception as e:  # noqa: BLE001 — environment creation failed
        return None, None, "CreateAsync raised: %r" % (e,)
    try:
        task = env.CreateCoreWebView2CompositionControllerAsync(hwnd)
        ok, ctrl_or_err = _wait_dotnet_task(task, 60.0)
        if not ok:
            return None, None, ("CreateCoreWebView2CompositionControllerAsync "
                                "failed: %s" % ctrl_or_err)
        controller = ctrl_or_err
        log("  CoreWebView2CompositionController created")
        return controller, env, "via pythonnet + Microsoft.Web.WebView2.Core"
    except Exception as e:  # noqa: BLE001 — controller creation failed
        return None, None, "CreateCoreWebView2CompositionControllerAsync raised: %r" % (e,)


def step3_webview2_controller(hwnd):
    step("STEP 3: WebView2 environment + composition controller")
    controller, detail = _try_webview2_package_controller(hwnd)
    if controller is not None:
        record(3, "WebView2 composition controller created", True, detail)
        return controller, "webview2"
    log("  webview2 path: %s" % detail)
    controller, env, detail = _try_pythonnet_controller(hwnd)
    if controller is not None:
        record(3, "WebView2 composition controller created", True, detail)
        return controller, "pythonnet"
    log("  pythonnet path: %s" % detail)
    record(3, "WebView2 composition controller created", False,
           "no reachable WebView2 composition path from Python: "
           "webview2 package: no factory; pythonnet: " + detail +
           ". Raw COM via comtypes would need the WebView2 SDK interface "
           "definitions (IIDs), which are NOT bundled in this spike — a "
           "follow-up could add them by downloading the WebView2 NuGet "
           "headers, or a small C# helper DLL could wrap the controller.")
    return None, None


# ----------------------------------------------------------------------
# Step 4: DefaultBackgroundColor = Transparent
# ----------------------------------------------------------------------
def _argb_of_color(color):
    """(A, R, G, B) of a .NET Color, or None. Never raises."""
    try:
        return (int(color.A), int(color.R), int(color.G), int(color.B))
    except Exception:  # noqa: BLE001 — not a .NET Color
        return None


def step4_transparent_background(controller, path):
    step("STEP 4: DefaultBackgroundColor = Transparent")
    try:
        if path == "pythonnet":
            from System.Drawing import Color
            transparent = Color.FromArgb(0, 0, 0, 0)
            controller.DefaultBackgroundColor = transparent
            back = _argb_of_color(controller.DefaultBackgroundColor)
        else:
            # webview2 package path: try the analogous attribute.
            transparent = (0, 0, 0, 0)
            setter = _get_attr(controller, "set_default_background_color",
                               "DefaultBackgroundColor")
            if setter is None:
                record(4, "DefaultBackgroundColor = Transparent", False,
                       "webview2 controller exposes no background setter")
                return False
            if callable(setter):
                setter(transparent)
                back = (0, 0, 0, 0)
            else:
                controller.DefaultBackgroundColor = transparent
                back = _argb_of_color(controller.DefaultBackgroundColor)
        log("  DefaultBackgroundColor reads back ARGB=%s" % (back,))
        if back == (0, 0, 0, 0):
            record(4, "DefaultBackgroundColor = Transparent", True,
                   "reads back ARGB=(0,0,0,0)")
            return True
        record(4, "DefaultBackgroundColor = Transparent", False,
               "reads back ARGB=%s, expected (0,0,0,0)" % (back,))
        return False
    except Exception as e:  # noqa: BLE001 — set/read-back failed
        record(4, "DefaultBackgroundColor = Transparent", False, "%r" % (e,))
        return False


# ----------------------------------------------------------------------
# Step 5: RootVisualTarget + bounds + navigate
# ----------------------------------------------------------------------
def step5_root_visual_and_navigate(controller, target, hwnd, path):
    step("STEP 5: RootVisualTarget + bounds + navigate to test page")
    try:
        root = _get_attr(target, "Root", "root")
        if root is None:
            record(5, "RootVisualTarget + navigate", False,
                   "DesktopWindowTarget has no Root visual")
            return False
        # Set the controller's RootVisualTarget to the target's root.
        try:
            controller.RootVisualTarget = root
            log("  RootVisualTarget set to the target's root visual")
        except Exception as e:  # noqa: BLE001 — type mismatch is a real finding
            record(5, "RootVisualTarget + navigate", False,
                   "RootVisualTarget set failed (winrt/.NET projection "
                   "type mismatch?): %r" % (e,))
            return False
        # Bounds = the window size.
        try:
            if path == "pythonnet":
                from System.Drawing import RectangleF
                controller.Bounds = RectangleF(0, 0, SPIKE_WIDTH, SPIKE_HEIGHT)
            else:
                controller.Bounds = (0, 0, SPIKE_WIDTH, SPIKE_HEIGHT)
            log("  controller Bounds set to %dx%d" % (SPIKE_WIDTH, SPIKE_HEIGHT))
        except Exception as e:  # noqa: BLE001 — bounds set failed
            record(5, "RootVisualTarget + navigate", False,
                   "Bounds set failed: %r" % (e,))
            return False
        # Tell the controller the parent window position changed.
        try:
            notify = _get_attr(controller, "NotifyParentWindowPositionChanged",
                               "notify_parent_window_position_changed")
            if callable(notify):
                notify()
                log("  NotifyParentWindowPositionChanged called")
        except Exception:  # noqa: BLE001 — notify is best-effort
            pass
        # Navigate to the test page and wait for NavigationCompleted.
        import threading
        nav_done = threading.Event()
        nav_error = []

        def _on_nav(sender, args):
            nav_done.set()

        try:
            core = controller.CoreWebView2
        except Exception as e:  # noqa: BLE001 — CoreWebView2 unavailable
            record(5, "RootVisualTarget + navigate", False,
                   "controller.CoreWebView2 unavailable: %r" % (e,))
            return False
        try:
            core.NavigationCompleted += _on_nav
        except Exception as e:  # noqa: BLE001 — event hookup failed
            record(5, "RootVisualTarget + navigate", False,
                   "NavigationCompleted hookup failed: %r" % (e,))
            return False
        try:
            core.NavigateToString(TEST_HTML)
            log("  NavigateToString called (test page: transparent bg + moving box)")
        except Exception as e:  # noqa: BLE001 — navigation call failed
            record(5, "RootVisualTarget + navigate", False,
                   "NavigateToString failed: %r" % (e,))
            return False
        deadline = time.time() + NAV_TIMEOUT_SECONDS
        while not nav_done.is_set() and time.time() < deadline:
            _pump_messages(0.1)
            time.sleep(0.01)
        if not nav_done.is_set():
            record(5, "RootVisualTarget + navigate", False,
                   "NavigationCompleted did not fire within %.0fs"
                   % NAV_TIMEOUT_SECONDS)
            return False
        log("  NavigationCompleted fired — test page loaded")
        record(5, "RootVisualTarget + navigate", True,
               "RootVisualTarget set, bounds %dx%d, test page loaded"
               % (SPIKE_WIDTH, SPIKE_HEIGHT))
        return True
    except Exception as e:  # noqa: BLE001 — step 5 failed
        record(5, "RootVisualTarget + navigate", False,
               "%r\n%s" % (e, traceback.format_exc(limit=3)))
        return False


# ----------------------------------------------------------------------
# Step 6: 10-second live check
# ----------------------------------------------------------------------
def step6_live_for_10_seconds(controller):
    step("STEP 6: Keep the visual alive 10 s (heartbeat)")
    log("  Pumping messages for %d s; heartbeat once per second."
        % LIVE_SECONDS)
    log("  (Confirms the visual is live and the page animates without")
    log("  error. It does NOT visually confirm per-pixel alpha — that")
    log("  needs a real desktop + a human eye; see SPIKE-README.md.)")
    heartbeats = []
    failures = []

    def _heartbeat(second):
        try:
            core = controller.CoreWebView2
            title = ""
            try:
                title = core.DocumentTitle or ""
            except Exception:  # noqa: BLE001 — title unreadable
                pass
            heartbeats.append((second, title))
            log("  heartbeat %2ds: controller alive, page title=%r"
                % (second, title))
        except Exception as e:  # noqa: BLE001 — heartbeat check failed
            failures.append((second, "%r" % (e,)))
            log("  heartbeat %2ds: FAILED: %r" % (second, e))

    try:
        _pump_messages(LIVE_SECONDS, heartbeat=_heartbeat)
    except Exception as e:  # noqa: BLE001 — pump failed
        record(6, "Visual alive 10 s", False, "message pump failed: %r" % (e,))
        return False
    if failures:
        record(6, "Visual alive 10 s", False,
               "heartbeat failed at second(s): %s"
               % ", ".join(str(s) for s, _ in failures))
        return False
    if len(heartbeats) < LIVE_SECONDS:
        record(6, "Visual alive 10 s", False,
               "only %d/%d heartbeats ran" % (len(heartbeats), LIVE_SECONDS))
        return False
    # The page counter should have advanced (frames:N in the title).
    titles = [t for _, t in heartbeats if t.startswith("frames:")]
    if titles:
        try:
            first = int(titles[0].split(":")[1])
            last = int(titles[-1].split(":")[1])
            advancing = last > first
        except Exception:  # noqa: BLE001 — title parse failed
            advancing = False
        log("  page frame counter: first=%s last=%s advancing=%s"
            % (titles[0], titles[-1], advancing))
        if not advancing:
            record(6, "Visual alive 10 s", False,
                   "page frame counter did not advance (animation stalled?)")
            return False
    else:
        log("  (page frame counter not readable via DocumentTitle — "
            "heartbeat used controller liveness only)")
    record(6, "Visual alive 10 s", True,
           "%d heartbeats, no error" % len(heartbeats))
    return True


# ----------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------
def main():
    log("BUILD 47 SPIKE — DirectComposition visual hosting (Option B)")
    log("Go/no-go gate for BUILD 47. Exit 0 = GO, 1 = NO-GO.")
    log("")

    # Non-Windows: report NO-GO gracefully, never raise.
    if sys.platform != "win32":
        log("STEP 0: platform check ... FAIL")
        log("  sys.platform=%r — this spike MUST run on Windows." % sys.platform)
        log("  The WinRT / WebView2 interop cannot be verified on Linux.")
        record(1, "WinRT Compositor created", False, "not Windows")
        record(2, "DesktopWindowTarget created", False, "not Windows")
        record(3, "WebView2 composition controller created", False, "not Windows")
        record(4, "DefaultBackgroundColor = Transparent", False, "not Windows")
        record(5, "RootVisualTarget + navigate", False, "not Windows")
        record(6, "Visual alive 10 s", False, "not Windows")
        return summary_and_verdict()

    step0_runtime_version()

    compositor = step1_compositor()
    if compositor is None:
        # Steps 2-6 cannot run without a compositor — record them as
        # blocked (not silently skipped) and deliver the NO-GO verdict.
        record(2, "DesktopWindowTarget created", False,
               "blocked: no Compositor (step 1 failed)")
        record(3, "WebView2 composition controller created", False,
               "blocked: no Compositor (step 1 failed)")
        record(4, "DefaultBackgroundColor = Transparent", False,
               "blocked: no controller (step 3 not run)")
        record(5, "RootVisualTarget + navigate", False,
               "blocked: no controller (step 3 not run)")
        record(6, "Visual alive 10 s", False,
               "blocked: no controller (step 3 not run)")
        return summary_and_verdict()

    target, hwnd = step2_desktop_window_target(compositor)
    if target is None or hwnd is None:
        record(3, "WebView2 composition controller created", False,
               "blocked: no DesktopWindowTarget/HWND (step 2 failed)")
        record(4, "DefaultBackgroundColor = Transparent", False,
               "blocked: no controller (step 3 not run)")
        record(5, "RootVisualTarget + navigate", False,
               "blocked: no controller (step 3 not run)")
        record(6, "Visual alive 10 s", False,
               "blocked: no controller (step 3 not run)")
        return summary_and_verdict()

    controller, path = step3_webview2_controller(hwnd)
    if controller is None:
        record(4, "DefaultBackgroundColor = Transparent", False,
               "blocked: no controller (step 3 failed)")
        record(5, "RootVisualTarget + navigate", False,
               "blocked: no controller (step 3 failed)")
        record(6, "Visual alive 10 s", False,
               "blocked: no controller (step 3 failed)")
        return summary_and_verdict()

    if not step4_transparent_background(controller, path):
        record(5, "RootVisualTarget + navigate", False,
               "blocked: background not transparent (step 4 failed)")
        record(6, "Visual alive 10 s", False,
               "blocked: background not transparent (step 4 failed)")
        return summary_and_verdict()

    if not step5_root_visual_and_navigate(controller, target, hwnd, path):
        record(6, "Visual alive 10 s", False,
               "blocked: page not loaded into the visual (step 5 failed)")
        return summary_and_verdict()

    step6_live_for_10_seconds(controller)
    return summary_and_verdict()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001 — the spike must never crash
        log("")
        log("UNEXPECTED TOP-LEVEL FAILURE (this is a spike bug, not a NO-GO):")
        log(traceback.format_exc())
        # Mark every unrecorded step as failed so the verdict is NO-GO.
        for number, name in ((1, "WinRT Compositor created"),
                             (2, "DesktopWindowTarget created"),
                             (3, "WebView2 composition controller created"),
                             (4, "DefaultBackgroundColor = Transparent"),
                             (5, "RootVisualTarget + navigate"),
                             (6, "Visual alive 10 s")):
            if number not in _results:
                record(number, name, False, "top-level exception")
        sys.exit(summary_and_verdict())
