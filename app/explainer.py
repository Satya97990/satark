"""
Short explanation of WHY a message is a scam, written by an LLM through Adaption.

Only called when our classifier already says scam/suspicious (saves credits).
If there is no API key, or the call fails / is slow, we fall back to the
rule based explanation, so the app always works.

The LLM is never allowed to give phone numbers or links - those come from
app/advice.py (fixed, checked by hand).
"""
import json
import os
import re
from functools import lru_cache

from app.textutils import LANG_NAMES, PHONE_RE, TOLLFREE_RE

MODEL = os.environ.get("ADAPTION_MODEL", "gemma-4-26b-a4b-it")
TIMEOUT = float(os.environ.get("ADAPTION_TIMEOUT", "12"))

_client = None


def get_client():
    global _client
    if _client is None and os.environ.get("ADAPTION_API_KEY"):
        from adaption import Adaption
        _client = Adaption(timeout=TIMEOUT, max_retries=1)
    return _client


def llm_enabled():
    return bool(os.environ.get("ADAPTION_API_KEY"))


SYSTEM_PROMPT = """You help people in India check if a message is a scam.
You get a message and the result of our scam classifier.
Reply ONLY with JSON like this:
{"summary": "...", "red_flags": ["...", "..."]}

Rules:
- summary: 1-2 short, simple sentences explaining why it is (or may be) a scam. Write it in {lang}.
- red_flags: up to 4 short phrases copied EXACTLY from the message that show the scam (same words, same script).
- Do not write any phone number, link or website. Do not tell the user to call anyone.
- Use simple words, like you are explaining to your parents."""


def _clean(s):
    # just in case: remove links and phone numbers from model output
    s = re.sub(r"https?://\S+|www\.\S+|\b\S+\.(com|in|co|net|org|xyz)\b\S*", "", s)
    s = PHONE_RE.sub("", s)
    s = TOLLFREE_RE.sub("", s)
    s = re.sub(r"\+?\d[\d\s-]{7,}\d", "", s)
    return re.sub(r"\s{2,}", " ", s).strip()


def _parse_json(text):
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        return None
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None


@lru_cache(maxsize=512)
def _ask(text, verdict, scam_type, lang):
    client = get_client()
    user_msg = (f"Message:\n{text}\n\nClassifier says: {verdict}"
                + (f", type: {scam_type}" if scam_type else "")
                + f"\nAnswer language: {LANG_NAMES.get(lang, 'English')}")
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT.replace("{lang}", LANG_NAMES.get(lang, "English"))},
            {"role": "user", "content": user_msg},
        ],
        temperature=0.2,
        max_tokens=400,
        response_format={"type": "json_object"},
    )
    return resp.choices[0].message.content or ""


def explain(text, verdict, scam_type, lang):
    """Returns dict(summary, red_flag_spans) or None if the LLM is not available."""
    if not llm_enabled() or verdict == "safe":
        return None
    try:
        raw = _ask(text, verdict, scam_type or "", lang)
    except Exception as e:  # network error, timeout, no credits...
        print("adaption explain failed:", repr(e)[:200])
        return None

    data = _parse_json(raw)
    if not data or not isinstance(data.get("summary"), str):
        return None

    # keep only red flag quotes that really appear in the message, so we can highlight them
    spans = []
    low = text.lower()
    for quote in data.get("red_flags", [])[:4]:
        if not isinstance(quote, str) or len(quote.strip()) < 3:
            continue
        i = low.find(quote.strip().lower())
        if i >= 0:
            spans.append([i, i + len(quote.strip())])

    return {"summary": _clean(data["summary"])[:400], "spans": spans}


def llm_verdict(text):
    """Plain zero-shot LLM, only used in evaluate.py --llm as a baseline."""
    client = get_client()
    if client is None:
        raise RuntimeError("set ADAPTION_API_KEY to run the LLM baseline")
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": "Is this message a scam? Answer with one word: scam, suspicious or safe."},
            {"role": "user", "content": text},
        ],
        temperature=0,
        max_tokens=5,
    )
    ans = (resp.choices[0].message.content or "").strip().lower()
    for v in ("scam", "suspicious", "safe"):
        if v in ans:
            return v
    return "safe"
