import hmac
import json
import os
import threading
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool


ROOT = Path(__file__).resolve().parent.parent


def load_env_file():
    # read .env when running on a laptop (on Render the keys come from the dashboard)
    env = ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_env_file()

from app import asr, db, qrcheck, reputation, whatsapp  # noqa: E402
from app.advice import LANGS, TYPE_NAMES, build_advice  # noqa: E402
from app.explainer import explain, llm_enabled  # noqa: E402
from app.linkcheck import describe  # noqa: E402
from app.model import Satark  # noqa: E402
from app.textutils import detect_lang  # noqa: E402
STATIC = Path(__file__).resolve().parent / "static"
MAX_LEN = 2000
APP_VERSION = "1.3"  # 1.0 = hackathon (13 Dec), 1.1 = semi-final (17 Dec), 1.2 = fixes from real sms (17 Dec evening)
                     # 1.3 = WhatsApp bot, voice notes, QR check, link reputation, complaint helper, feedback, trends (20 Dec)

# limits so one person (or a script) can't use up our Adaption / Groq credits.
# normal use is one check every few seconds, so these are never hit by real users
CHECKS_PER_MIN = int(os.environ.get("CHECKS_PER_MIN", "30"))
AI_PER_MIN = int(os.environ.get("AI_PER_MIN", "8"))
AI_PER_DAY = int(os.environ.get("AI_PER_DAY", "1500"))     # whole app, all users together
ASR_PER_MIN = int(os.environ.get("ASR_PER_MIN", "6"))      # voice notes per person
ASR_PER_DAY = int(os.environ.get("ASR_PER_DAY", "300"))    # whole app

app = FastAPI(title="Satark - Sach ya scam?")
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.middleware("http")
async def always_check_for_new_files(request, call_next):
    # without this, browsers kept the old style.css for hours after a deploy
    # (lab PC showed a giant black camera icon with the new page)
    response = await call_next(request)
    if request.url.path in ("/", "/trends", "/privacy") or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache"
    return response

# loads the newest model/satark_vN.joblib (or MODEL_VERSION from env).
# online: also ask the internet about links (phishing lists, how old the website is)
model = Satark(online=reputation.enabled())
reputation.start()  # downloads the phishing lists in the background, then every few hours

lock = threading.Lock()
hits = defaultdict(deque)  # (what, who) -> times of recent requests
day_count = {}             # (what, day) -> count, for the daily limits


def allowed(key, limit, window=60):
    now = time.time()
    with lock:
        q = hits[key]
        while q and q[0] < now - window:
            q.popleft()
        if len(q) >= limit:
            return False
        q.append(now)
        if len(hits) > 5000:  # don't let the dict grow forever
            for k in [k for k, v in hits.items() if not v]:
                del hits[k]
        return True


def daily_budget_left(what, limit):
    key = (what, time.strftime("%Y-%m-%d"))
    with lock:
        for k in [k for k in day_count if k[0] == what and k != key]:
            del day_count[k]
        if day_count.get(key, 0) >= limit:
            return False
        day_count[key] = day_count.get(key, 0) + 1
        return True


def client_ip(request):
    # Render sits behind a proxy, the real address is the first one in x-forwarded-for
    fwd = request.headers.get("x-forwarded-for", "")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def admin_ok(token):
    admin = os.environ.get("ADMIN_TOKEN", "")
    return bool(admin) and hmac.compare_digest(token or "", admin)


# ---------- the check (website and WhatsApp use the same code) ----------

def run_check(text, lang="auto", qr=None, source="text", channel="web", rate_key="anon"):
    text = (text or "").strip()[:MAX_LEN]
    if not text:
        raise HTTPException(400, "empty message")
    t0 = time.time()
    lang = lang if lang in LANGS else detect_lang(text)

    # QR codes from a screenshot: UPI QRs are explained, QR links go through the link check
    qr_items, qr_flags = qrcheck.analyze(qr or [], text, lang)
    for item in qr_items:
        if item["kind"] == "url" and item["url"] not in text:
            text += "\n[QR] " + item["url"]

    result = model.predict(text, lang=lang, extra_flags=qr_flags)
    advice = build_advice(result["verdict"], result["scam_type"], lang)

    explained_by = "rules"
    summary = advice["summary"]
    extra_spans = []
    # the AI explanation is only for risky messages, and only within the limits
    if result["verdict"] != "safe" and allowed(("ai", rate_key), AI_PER_MIN) and daily_budget_left("ai", AI_PER_DAY):
        llm = explain(text, result["verdict"], result["scam_type"], lang)
        if llm:
            summary = llm["summary"]
            extra_spans = llm["spans"]
            explained_by = "adaption"

    # only counts for the trends page, never the message itself
    db.log_check(channel, source, lang, result["verdict"], result["scam_type"])

    return {
        "verdict": result["verdict"],
        "verdict_text": advice["verdict_text"],
        "score": result["score"],
        "scam_type": result["scam_type"],
        "type_name": advice["type_name"],
        "type_name_en": TYPE_NAMES[result["scam_type"]]["en"] if result["scam_type"] in TYPE_NAMES else None,
        "summary": summary,
        "tip": advice["tip"],
        "steps": advice["steps"],
        "flags": [{"id": f["id"], "title": f["title"], "spans": f["spans"]} for f in result["flags"]],
        "links": [describe(link, lang) for link in result["links"]],
        "qr": qr_items,
        "qr_title": qrcheck.qr_title(lang) if qr_items else None,
        "ai_spans": extra_spans,
        "text": text,
        "lang": lang,
        "explained_by": explained_by,
        "model_version": result["model_version"],
        "ms": round((time.time() - t0) * 1000),
    }


def bot_check(text, qr=None, source="text", channel="whatsapp", rate_key="wa"):
    return run_check(text, "auto", qr, source, channel, rate_key)


# ---------- pages ----------

class CheckIn(BaseModel):
    text: str = ""
    lang: str = "auto"
    qr: list[str] = []
    source: str = "text"


class ReportIn(BaseModel):
    text: str
    scam_type: str = ""
    note: str = ""
    consent: bool = False


class FeedbackIn(BaseModel):
    correct: bool
    verdict: str = ""
    scam_type: str | None = None
    lang: str = ""
    label: str | None = None   # what the user says it really is: scam / safe
    consent: bool = False
    text: str = ""
    source: str = "text"


@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")


@app.get("/trends")
def trends_page():
    return FileResponse(STATIC / "trends.html")


@app.get("/privacy")
def privacy_page():
    # also the privacy policy URL for the Meta app (WhatsApp bot)
    return FileResponse(STATIC / "privacy.html")


@app.get("/sw.js")
def service_worker():
    # has to be served from / so it can control the whole site
    return FileResponse(STATIC / "sw.js", media_type="application/javascript")


@app.get("/share")
def share_target(text: str = "", title: str = "", url: str = ""):
    # android "share to Satark" lands here (see manifest.json)
    shared = " ".join(x for x in [title, text, url] if x).strip()
    from urllib.parse import quote
    return RedirectResponse("/?text=" + quote(shared[:MAX_LEN]))


@app.get("/health")
def health():
    return {"ok": True, "app": APP_VERSION, "model": model.version, "llm": llm_enabled(), "db": db.kind(),
            "voice_notes": asr.enabled(), "whatsapp": whatsapp.enabled(), "links": reputation.status()}


@app.get("/api/features")
def features():
    # what the page should show (voice note button, WhatsApp number)
    number = "".join(c for c in os.environ.get("WHATSAPP_DISPLAY_NUMBER", "") if c.isdigit())
    return {"voice_notes": asr.enabled(), "whatsapp_number": number if whatsapp.enabled() else ""}


@app.post("/api/check")
def check(body: CheckIn, request: Request):
    qr = [str(q)[:1000] for q in body.qr[:5] if str(q).strip()]
    if not body.text.strip() and not qr:
        raise HTTPException(400, "empty message")
    ip = client_ip(request)
    if not allowed(("check", ip), CHECKS_PER_MIN):
        raise HTTPException(429, "too many checks, please wait a minute")
    source = body.source if body.source in ("text", "screenshot", "voice") else "text"
    return run_check(body.text.strip() or "[QR code]", body.lang, qr, source, "web", ip)


@app.post("/api/transcribe")
async def transcribe(request: Request, file: UploadFile = File(...), lang: str = Form("en")):
    """Voice note or call recording -> text (Whisper on Groq). The audio is not kept."""
    if not asr.enabled():
        raise HTTPException(503, "voice notes are not switched on")
    ip = client_ip(request)
    if not allowed(("asr", ip), ASR_PER_MIN):
        raise HTTPException(429, "too many voice notes, please wait a minute")
    data = await file.read(asr.MAX_BYTES + 1)
    if len(data) > asr.MAX_BYTES:
        raise HTTPException(413, "audio too big")
    if len(data) < 1000:
        raise HTTPException(400, "empty audio")
    if not daily_budget_left("asr", ASR_PER_DAY):
        raise HTTPException(429, "daily limit for voice notes reached")
    try:
        text = await run_in_threadpool(asr.transcribe, data, file.filename or "audio.wav",
                                       file.content_type or "audio/wav", lang)
    except asr.AsrError as e:
        code = {"busy": 429, "too_big": 413, "off": 503}.get(str(e), 502)
        raise HTTPException(code, "could not read the audio") from e
    return {"text": text[:MAX_LEN]}


@app.post("/api/report")
def report(body: ReportIn, request: Request):
    if not body.consent:
        raise HTTPException(400, "consent needed to save the message")
    if not allowed(("report", client_ip(request)), 5):
        raise HTTPException(429, "too many reports, please wait a minute")
    text = body.text.strip()[:MAX_LEN]
    if len(text) < 10:
        raise HTTPException(400, "message too short")
    db.add_report("web", detect_lang(text), body.scam_type[:40], body.note[:300], text)
    return {"ok": True}


@app.post("/api/feedback")
def feedback(body: FeedbackIn, request: Request):
    """'Was this right?' The message is saved only when the user ticked the box."""
    if not allowed(("feedback", client_ip(request)), 10):
        raise HTTPException(429, "too many, please wait a minute")
    text = body.text.strip()[:MAX_LEN] if body.consent else ""
    db.add_feedback(
        "web",
        body.source if body.source in ("text", "screenshot", "voice") else "text",
        body.lang if body.lang in LANGS else "",
        body.verdict if body.verdict in ("scam", "suspicious", "safe") else "",
        (body.scam_type or "")[:40] or None,
        body.correct,
        label=body.label if body.label in ("scam", "safe") else None,
        consent=bool(text) and len(text) >= 10,
        text=text if len(text) >= 10 else None,
    )
    return {"ok": True}


@app.get("/api/stats")
def get_stats():
    try:
        counts = db.counts()
    except Exception:
        counts = {"checked": 0, "flagged": 0, "reports": 0}
    return {**counts, "model_version": model.version}


OTHER_TYPES = {"unclear": "Type not clear", "other": "Something new"}


@app.get("/api/trends")
def get_trends(days: int = Query(7, ge=1, le=30)):
    out = db.trends(days)
    for row in out["types"] + out["rising"]:
        names = TYPE_NAMES.get(row["type"])
        row["name"] = names["en"] if names else OTHER_TYPES.get(row["type"], row["type"])
    out["since"] = db.counts()["since"]
    return out


# ---------- for retraining (needs ADMIN_TOKEN) ----------

@app.get("/api/reports", response_class=PlainTextResponse)
def download_reports(token: str = Query("")):
    # used by pipeline/adapt_reports.py to pull new reports for retraining
    if not admin_ok(token):
        raise HTTPException(403, "forbidden")
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in db.export_reports())


@app.get("/api/feedback/export", response_class=PlainTextResponse)
def export_feedback(token: str = Query(""), unreviewed: bool = Query(False)):
    # used by pipeline/retrain_from_feedback.py. Only rows where the user agreed to save the text.
    if not admin_ok(token):
        raise HTTPException(403, "forbidden")
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in db.export_feedback(unreviewed))


class ReviewedIn(BaseModel):
    ids: list[int]


@app.post("/api/feedback/reviewed")
def feedback_reviewed(body: ReviewedIn, token: str = Query("")):
    if not admin_ok(token):
        raise HTTPException(403, "forbidden")
    db.mark_reviewed(body.ids[:5000])
    return {"ok": True}


# ---------- WhatsApp bot ----------

@app.get("/webhook/whatsapp", response_class=PlainTextResponse)
def whatsapp_verify(mode: str = Query("", alias="hub.mode"), token: str = Query("", alias="hub.verify_token"),
                    challenge: str = Query("", alias="hub.challenge")):
    # Meta calls this once when you save the webhook URL in the app dashboard
    expected = os.environ.get("WHATSAPP_VERIFY_TOKEN", "")
    if mode == "subscribe" and expected and hmac.compare_digest(token, expected):
        return challenge
    raise HTTPException(403, "forbidden")


@app.post("/webhook/whatsapp")
async def whatsapp_incoming(request: Request, background: BackgroundTasks):
    body = await request.body()
    if not whatsapp.enabled():
        raise HTTPException(503, "whatsapp bot is not set up")
    if not whatsapp.signature_ok(body, request.headers.get("x-hub-signature-256", "")):
        raise HTTPException(403, "bad signature")
    try:
        payload = json.loads(body)
    except ValueError:
        raise HTTPException(400, "bad json")
    # answer Meta at once (it retries if we are slow), do the work in the background
    background.add_task(whatsapp.process_payload, payload, bot_check)
    return {"ok": True}
