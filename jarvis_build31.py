"""BUILD 31 pure logic — multi-fallback model rotation.

Faizan, 2026-12-02: "ok to kro is ko add ke mai settings mai
different fallback brains add kr sku" — he wants to add DIFFERENT
fallback brains in Settings, and Dextor must try them one after
another when one fails or its quota finishes. He also asked whether
all the free models could work together, a different one answering
each question — so the rotation is round-robin too: each question
starts on the next brain in the list.

How it works:
- Faizan adds fallback brains in Settings, one per line:
  provider | base_url | model | api_key
  (a blank key means that brain has NO key — its calls fail plainly;
  keys are never shown back, same as the main/fallback key fields).
- The rotation is: main brain first, then each Settings brain in
  order, then the single fallback brain. Duplicates (same provider
  + base URL + model) are kept only once, first occurrence wins.
- Each question starts on the next brain in the rotation
  (round-robin), so the load spreads across all the brains instead
  of hammering one until its quota dies.
- When the brain answering a question fails with a quota error, an
  unreachable API, or a transient overload (429/500/503), Dextor
  walks to the next brain in the rotation and retries there — same
  silent-fallback rule as BUILD 20 (the switch is recorded on the
  Agent and via the on_tool hook, NEVER prepended to the reply).
- When every brain fails, the reply is the same plain kind of
  message as before (quota / overload / "both brains failed" for
  two brains, "none of the brains" for more), never a raw dump.

What rotation does NOT do (Faizan asked this too): it does NOT
raise OpenRouter's shared free cap. OpenRouter counts 50 free
requests a day (1,000 after $10 of credits) across ALL its `:free`
models together — rotating models there changes which brain
answers, not how many free requests the account gets. Rotation
raises the total only where each model has its OWN quota — Google
Gemini (each Flash model gets its own 1,500 free requests a day)
and Groq (each chat model gets its own 1,000 free requests a day).

Suggested free rotation (documentation only — NOT auto-applied;
Faizan pastes what he wants into Settings with his own keys):
Gemini gemini-2.5-flash, gemini-2.5-flash-lite, gemini-2.0-flash
(base URL https://generativelanguage.googleapis.com/v1beta/openai/),
plus Groq openai/gpt-oss-120b and openai/gpt-oss-20b
(base URL https://api.groq.com/openai/v1).

Stdlib only — no audio, no network — unit-testable.
"""

BUILD31_MARKER = ("BUILD 31 — MULTI-FALLBACK MODEL ROTATION: FAIZAN ADDS "
                  "FALLBACK BRAINS IN SETTINGS, ONE PER LINE "
                  "(PROVIDER | BASE_URL | MODEL | API_KEY), DEXTOR TRIES "
                  "THEM IN ORDER WHEN ONE FAILS OR ITS QUOTA FINISHES "
                  "AND STARTS EACH QUESTION ON THE NEXT BRAIN "
                  "(ROUND-ROBIN), SILENT FALLBACK NOTES, MISTRAL MAIN, "
                  "GEMINI LITE FALLBACK")

# Recommended free rotation — documentation only, never applied
# automatically. Faizan pastes the lines he wants into Settings
# with his own keys.
DEFAULT_ROTATION_NOTE = (
    "Suggested free rotation (paste into Fallback brains, one per "
    "line, with your own keys): Gemini gemini-2.5-flash, "
    "gemini-2.5-flash-lite and gemini-2.0-flash (each 1,500 free "
    "requests a day, separate quotas), plus Groq openai/gpt-oss-120b "
    "and openai/gpt-oss-20b (each 1,000 free requests a day). Note: "
    "OpenRouter's free models share one 50-a-day allowance, so "
    "rotating there does not raise the cap — rotation helps most on "
    "Gemini and Groq, where each model has its own quota.")

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"


def spec_key(spec):
    """Identify a brain the BUILD 11 way: provider (lower-cased),
    base URL, model. Provider name alone is NOT enough — Groq main
    and Gemini fallback are both "openai" as a provider string."""
    spec = spec or {}
    return (str(spec.get("provider") or "").strip().lower(),
            str(spec.get("base_url") or "").strip(),
            str(spec.get("model") or "").strip())


def _norm_spec(spec):
    """A spec dict with stripped strings and a defaulted provider.
    Blank provider means "openai" (the OpenAI-compatible default).
    The api_key is kept as given (blank stays blank)."""
    spec = spec or {}
    return {"provider": str(spec.get("provider") or "openai").strip() or "openai",
            "base_url": str(spec.get("base_url") or "").strip(),
            "model": str(spec.get("model") or "").strip(),
            "api_key": str(spec.get("api_key") or "").strip()}


def parse_rotation_line(line):
    """Parse one Settings line: provider | base_url | model | api_key.
    The api_key may be missing or blank (blank = no key for that
    brain). A blank provider defaults to "openai". Returns the spec
    dict, or None for blank lines, "#" comments, and malformed lines
    (fewer than 3 parts, or an empty base_url / model). Never raises
    on bad input."""
    if not isinstance(line, str):
        return None
    text = line.strip()
    if not text or text.startswith("#"):
        return None
    parts = [p.strip() for p in text.split("|")]
    if len(parts) < 3:
        return None
    provider, base_url, model = parts[0], parts[1], parts[2]
    api_key = parts[3] if len(parts) > 3 else ""
    if not base_url or not model:
        return None
    return {"provider": provider or "openai",
            "base_url": base_url,
            "model": model,
            "api_key": api_key}


def parse_rotation_text(text):
    """Parse the whole Settings textarea: one brain per line, in
    order. Bad lines are skipped, never fatal. Returns a list of
    spec dicts (possibly empty)."""
    if not isinstance(text, str):
        return []
    return [spec for spec in (parse_rotation_line(ln) for ln in text.splitlines())
            if spec is not None]


def format_rotation_text(specs):
    """Format specs back to Settings lines: provider | base_url |
    model | api_key ("" for an empty key — keys are never shown
    back). parse_rotation_text(format_rotation_text(specs)) gives
    the same specs back for valid entries."""
    lines = []
    for spec in specs or []:
        if not isinstance(spec, dict):
            continue
        lines.append("%s | %s | %s | %s" % (
            spec.get("provider") or "openai",
            spec.get("base_url") or "",
            spec.get("model") or "",
            spec.get("api_key") or ""))
    return "\n".join(lines)


def dedupe_specs(specs):
    """Keep the first occurrence of each spec_key, preserve order.
    Normalises each spec first, so a blank provider and "openai"
    with the same base URL + model count as the same brain."""
    seen = set()
    out = []
    for spec in specs or []:
        if not isinstance(spec, dict):
            continue
        norm = _norm_spec(spec)
        key = spec_key(norm)
        if key in seen:
            continue
        seen.add(key)
        out.append(norm)
    return out


def coerce_rotation_models(value):
    """Coerce a saved rotation value into a clean spec list. Accepts
    the textarea text (parsed line by line) or a list of spec dicts
    / lines. Anything else gives []. Entries without both a model
    and a base URL are dropped; duplicates are removed."""
    if isinstance(value, str):
        return dedupe_specs(parse_rotation_text(value))
    if isinstance(value, (list, tuple)):
        out = []
        for raw in value:
            spec = None
            if isinstance(raw, dict):
                spec = _norm_spec(raw)
                if not spec["model"] or not spec["base_url"]:
                    spec = None
            elif isinstance(raw, str):
                spec = parse_rotation_line(raw)
            if spec is not None:
                out.append(spec)
        return dedupe_specs(out)
    return []


def build_rotation_specs(primary, fallback, extra_models=None):
    """The full ordered rotation: the main brain first, then each
    extra brain (Faizan's Settings list), then the single fallback
    brain when it is enabled. Duplicates are removed (first wins).
    The main brain is always first even when its model/base URL are
    blank (the provider call defaults them, as before); extras and
    the fallback need both a model and a base URL to join."""
    specs = []
    if isinstance(primary, dict):
        specs.append(_norm_spec(primary))
    specs.extend(coerce_rotation_models(extra_models))
    if isinstance(fallback, dict) and fallback.get("enabled", True):
        fb = _norm_spec(fallback)
        if fb["model"] and fb["base_url"]:
            specs.append(fb)
    return dedupe_specs(specs)


class ModelRotator:
    """Round-robin over the rotation brains. The pointer is the
    brain the NEXT question starts on. try_order() lists the brains
    starting at the pointer and wrapping around, so a failure walk
    tries every brain exactly once. advance_after_success() moves
    the pointer past the brain that just answered, so the next
    question starts on the next brain."""

    def __init__(self, specs):
        self._specs = dedupe_specs(specs)
        self._pointer = 0

    def __len__(self):
        return len(self._specs)

    def specs(self):
        """A copy of the rotation list, in order."""
        return list(self._specs)

    def current(self):
        """The brain the next question starts on, or None when the
        list is empty."""
        if not self._specs:
            return None
        return self._specs[self._pointer % len(self._specs)]

    def try_order(self):
        """The brains in try order: starting at the pointer,
        wrapping around. Empty list when there are no brains."""
        if not self._specs:
            return []
        n = len(self._specs)
        return [self._specs[(self._pointer + i) % n] for i in range(n)]

    def advance_after_success(self, spec):
        """Move the pointer past the brain that just answered, so
        the next question starts on the next brain. A spec that is
        not in the list (or None) leaves the pointer alone. The
        incoming spec is normalised first, so a bare {"model": "a"}
        still matches the stored spec."""
        if not self._specs or spec is None:
            return
        key = spec_key(_norm_spec(spec))
        for i, s in enumerate(self._specs):
            if spec_key(s) == key:
                self._pointer = (i + 1) % len(self._specs)
                return
