"""
Voice notes and call recordings -> text, with Whisper Large v3 on Groq (free API key).

Needs GROQ_API_KEY. The audio is sent to Groq only to turn it into text; Satark does
not keep it. Groq takes files up to 25 MB (the web app first makes the audio small:
16 kHz mono, which is what Whisper uses anyway).
"""
import logging
import os

import httpx

log = logging.getLogger("satark.asr")

URL = "https://api.groq.com/openai/v1/audio/transcriptions"
MAX_BYTES = 24 * 1024 * 1024
# Whisper language codes for the languages Satark knows
LANG_CODES = {"hi": "hi", "kn": "kn", "ta": "ta", "te": "te"}


class AsrError(Exception):
    pass


def enabled():
    return bool(os.environ.get("GROQ_API_KEY", "").strip())


def _call(data, filename, mime, language, client):
    form = {"model": os.environ.get("GROQ_STT_MODEL", "whisper-large-v3"),
            "response_format": "verbose_json", "temperature": "0"}
    if language:
        form["language"] = language
    r = client.post(URL, headers={"Authorization": "Bearer " + os.environ["GROQ_API_KEY"].strip()},
                    data=form, files={"file": (filename, data, mime or "application/octet-stream")})
    if r.status_code == 429:
        raise AsrError("busy")
    if r.status_code >= 400:
        log.warning("groq said %s: %s", r.status_code, r.text[:300])
        raise AsrError("failed")
    out = r.json()
    return (out.get("text") or "").strip(), (out.get("language") or "").lower()


def transcribe(data, filename="audio.wav", mime="audio/wav", lang="en", client=None):
    """Returns the words in the audio. lang = what the user picked in the app (en, hi, kn, ta, te)."""
    if not enabled():
        raise AsrError("off")
    if len(data) > MAX_BYTES:
        raise AsrError("too_big")
    own = client is None
    client = client or httpx.Client(timeout=90)
    try:
        language = LANG_CODES.get(lang)
        text, detected = _call(data, filename, mime, language, client)
        # Hindi speech without a language hint sometimes comes back in Urdu script,
        # which our model can't read. Ask again as Hindi.
        if not language and detected in ("urdu", "ur"):
            text, _ = _call(data, filename, mime, "hi", client)
        return text
    except httpx.HTTPError as e:
        log.warning("groq request failed: %s", e)
        raise AsrError("failed") from e
    finally:
        if own:
            client.close()
