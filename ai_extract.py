"""
AI order extraction for Bhejo.

The seller's real input is messy: a forwarded WhatsApp voice note transcribed to
Hinglish, or a screenshot of an Instagram DM. This module turns that into a
structured order.

Design goals:
  * **Demo-safe offline.** With no API key configured, text extraction falls back
    to the rule-based regex parser (`parser.parse_order`) so the app ALWAYS works.
  * **Real AI with one env var.** Set a key (Anthropic / Gemini / OpenAI-compatible
    like xAI Grok) and the same functions use an LLM — no code change. The LLM
    handles code-switched Hindi-English, typos, and free-form phrasing the regex
    can't, and unlocks photo/screenshot capture (vision).
  * **Zero extra installs.** Uses only the Python standard library (urllib).

Enable live AI (PowerShell), e.g. with a Claude key:
    $env:ANTHROPIC_API_KEY = "sk-ant-..."
or Gemini:
    $env:GEMINI_API_KEY = "..."
or an OpenAI-compatible endpoint (xAI Grok):
    $env:OPENAI_API_KEY = "xai-..."; $env:OPENAI_BASE_URL = "https://api.x.ai/v1"; $env:OPENAI_MODEL = "grok-2-latest"
"""

import base64
import json
import os
import urllib.request
import urllib.error

from parser import parse_order  # regex fallback — always available

# ---- fields we extract ------------------------------------------------------
FIELDS = ("customer_name", "customer_phone", "cod_amount", "prepaid",
          "drop_pincode", "item_desc", "drop_address")

_SYSTEM = (
    "You extract a structured courier order from a messy Indian social-commerce "
    "message (WhatsApp/Instagram DM), which may be a transcribed voice note in "
    "code-switched Hindi-English (Hinglish), with typos and no fixed format. "
    "Return ONLY a compact JSON object with exactly these keys: "
    "customer_name (string), customer_phone (10-digit string, no +91), "
    "cod_amount (number; 0 if prepaid/paid/advance), prepaid (boolean), "
    "drop_pincode (6-digit string or ''), item_desc (short string, e.g. "
    "'2 cotton kurtis'), drop_address (string). "
    "Hindi cues: 'naam'/'na),naam'=name, 'number'/'no'=phone, 'pata'/'address'=address, "
    "'COD'/'cash'/'paise'=cash on delivery, 'prepaid'/'paid'/'ho gaya'=prepaid. "
    "If a field is unknown use '' (or 0 for cod_amount, false for prepaid). "
    "No prose, no markdown fences — JSON only."
)


# ---- provider detection -----------------------------------------------------
def _provider():
    """Return (provider, key, model) based on which env var is set, else None."""
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("CLAUDE_API_KEY"):
        key = os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("CLAUDE_API_KEY")
        return ("anthropic", key, os.environ.get("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022"))
    if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
        key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        return ("gemini", key, os.environ.get("GEMINI_MODEL", "gemini-1.5-flash"))
    if os.environ.get("OPENAI_API_KEY") or os.environ.get("XAI_API_KEY") or os.environ.get("GROK_API_KEY"):
        key = (os.environ.get("OPENAI_API_KEY") or os.environ.get("XAI_API_KEY")
               or os.environ.get("GROK_API_KEY"))
        return ("openai", key, os.environ.get("OPENAI_MODEL", "gpt-4o-mini"))
    return None


def ai_enabled() -> bool:
    return _provider() is not None


def provider_name() -> str:
    p = _provider()
    return {"anthropic": "Claude", "gemini": "Gemini", "openai": "LLM"}.get(p[0], "AI") if p else ""


# ---- public API -------------------------------------------------------------
def extract_order(text: str) -> dict:
    """Text -> order dict. LLM if a key is set, else regex fallback."""
    text = (text or "").strip()
    if not text:
        return _blank()
    p = _provider()
    if not p:
        d = parse_order(text)
        d["_engine"] = "rules"
        return d
    try:
        data = _call_llm_text(p, text)
        d = _coerce(data, raw=text)
        d["_engine"] = provider_name()
        return d
    except Exception as e:  # never break the app on an API hiccup
        d = parse_order(text)
        d["_engine"] = "rules"
        d["_ai_error"] = str(e)[:160]
        return d


def extract_order_from_image(image_bytes: bytes, mime: str = "image/png") -> dict:
    """Screenshot/photo -> order dict. Requires a vision-capable key."""
    p = _provider()
    if not p:
        raise RuntimeError("Photo capture needs an AI key (Claude or Gemini). "
                           "Set ANTHROPIC_API_KEY or GEMINI_API_KEY.")
    data = _call_llm_image(p, image_bytes, mime)
    d = _coerce(data, raw="[image]")
    d["_engine"] = provider_name()
    return d


# ---- helpers ----------------------------------------------------------------
def _blank() -> dict:
    return {"customer_name": "", "customer_phone": "", "cod_amount": 0.0,
            "prepaid": False, "drop_pincode": "", "item_desc": "",
            "drop_address": "", "raw": "", "_engine": "rules"}


def _coerce(data: dict, raw: str) -> dict:
    out = _blank()
    out["raw"] = raw
    for k in FIELDS:
        if k in data and data[k] is not None:
            out[k] = data[k]
    # type hygiene
    try:
        out["cod_amount"] = float(str(out["cod_amount"]).replace(",", "") or 0)
    except (ValueError, TypeError):
        out["cod_amount"] = 0.0
    out["prepaid"] = bool(out["prepaid"])
    out["customer_phone"] = "".join(ch for ch in str(out["customer_phone"]) if ch.isdigit())[-10:]
    out["drop_pincode"] = "".join(ch for ch in str(out["drop_pincode"]) if ch.isdigit())[:6]
    if out["prepaid"]:
        out["cod_amount"] = 0.0
    return out


def _extract_json(s: str) -> dict:
    s = s.strip()
    if s.startswith("```"):
        s = s.strip("`")
        s = s[s.find("{"):]
    start, end = s.find("{"), s.rfind("}")
    if start != -1 and end != -1:
        return json.loads(s[start:end + 1])
    raise ValueError("no JSON in model response")


def _post(url: str, headers: dict, payload: dict, timeout: int = 30) -> dict:
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


# ---- provider calls ---------------------------------------------------------
def _call_llm_text(p, text):
    provider, key, model = p
    if provider == "anthropic":
        body = _post(
            "https://api.anthropic.com/v1/messages",
            {"x-api-key": key, "anthropic-version": "2023-06-01"},
            {"model": model, "max_tokens": 400, "system": _SYSTEM,
             "messages": [{"role": "user", "content": text}]})
        return _extract_json(body["content"][0]["text"])
    if provider == "gemini":
        url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
               f"{model}:generateContent?key={key}")
        body = _post(url, {}, {
            "systemInstruction": {"parts": [{"text": _SYSTEM}]},
            "contents": [{"parts": [{"text": text}]}],
            "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}})
        return _extract_json(body["candidates"][0]["content"]["parts"][0]["text"])
    # openai-compatible (incl. xAI Grok)
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    body = _post(f"{base}/chat/completions", {"Authorization": f"Bearer {key}"},
                 {"model": model, "temperature": 0,
                  "messages": [{"role": "system", "content": _SYSTEM},
                               {"role": "user", "content": text}]})
    return _extract_json(body["choices"][0]["message"]["content"])


def _call_llm_image(p, image_bytes, mime):
    provider, key, model = p
    b64 = base64.b64encode(image_bytes).decode("ascii")
    prompt = "Extract the order from this screenshot/photo."
    if provider == "anthropic":
        body = _post(
            "https://api.anthropic.com/v1/messages",
            {"x-api-key": key, "anthropic-version": "2023-06-01"},
            {"model": model, "max_tokens": 400, "system": _SYSTEM,
             "messages": [{"role": "user", "content": [
                 {"type": "image", "source": {"type": "base64", "media_type": mime, "data": b64}},
                 {"type": "text", "text": prompt}]}]})
        return _extract_json(body["content"][0]["text"])
    if provider == "gemini":
        url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
               f"{model}:generateContent?key={key}")
        body = _post(url, {}, {
            "systemInstruction": {"parts": [{"text": _SYSTEM}]},
            "contents": [{"parts": [
                {"inline_data": {"mime_type": mime, "data": b64}},
                {"text": prompt}]}],
            "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}})
        return _extract_json(body["candidates"][0]["content"]["parts"][0]["text"])
    # openai-compatible vision
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    body = _post(f"{base}/chat/completions", {"Authorization": f"Bearer {key}"},
                 {"model": model, "temperature": 0,
                  "messages": [{"role": "system", "content": _SYSTEM},
                               {"role": "user", "content": [
                                   {"type": "text", "text": prompt},
                                   {"type": "image_url",
                                    "image_url": {"url": f"data:{mime};base64,{b64}"}}]}]})
    return _extract_json(body["choices"][0]["message"]["content"])
