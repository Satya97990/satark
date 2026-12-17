import json
import os
import threading
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel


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

from app.advice import LANGS, build_advice  # noqa: E402
from app.explainer import explain, llm_enabled  # noqa: E402
from app.linkcheck import describe  # noqa: E402
from app.model import Satark  # noqa: E402
from app.textutils import detect_lang  # noqa: E402
STATIC = Path(__file__).resolve().parent / "static"
DATA = ROOT / "data"
STATS_FILE = DATA / "stats.json"
REPORTS_FILE = DATA / "reports.jsonl"
MAX_LEN = 2000
APP_VERSION = "1.2"  # 1.0 = hackathon (13 Dec), 1.1 = semi-final (17 Dec), 1.2 = fixes from real sms (17 Dec evening)

# limits so one person (or a script) can't use up our Adaption credits.
# normal use is one check every few seconds, so these are never hit by real users
CHECKS_PER_MIN = int(os.environ.get("CHECKS_PER_MIN", "30"))
AI_PER_MIN = int(os.environ.get("AI_PER_MIN", "8"))
AI_PER_DAY = int(os.environ.get("AI_PER_DAY", "1500"))  # whole app, all users together

app = FastAPI(title="Satark - Sach ya scam?")
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.middleware("http")
async def always_check_for_new_files(request, call_next):
    # without this, browsers kept the old style.css for hours after a deploy
    # (lab PC showed a giant black camera icon with the new page)
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache"
    return response

model = Satark()  # loads the newest model/satark_vN.joblib (or MODEL_VERSION from env)

lock = threading.Lock()


def load_stats():
    try:
        return json.loads(STATS_FILE.read_text())
    except Exception:
        return {"checked": 0, "flagged": 0, "reports": 0, "since": time.strftime("%Y-%m-%d %H:%M")}


stats = load_stats()

hits = defaultdict(deque)  # (what, ip) -> times of recent requests
ai_day = {"day": "", "count": 0}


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


def ai_budget_left():
    today = time.strftime("%Y-%m-%d")
    with lock:
        if ai_day["day"] != today:
            ai_day["day"], ai_day["count"] = today, 0
        if ai_day["count"] >= AI_PER_DAY:
            return False
        ai_day["count"] += 1
        return True


def client_ip(request):
    # Render sits behind a proxy, the real address is the first one in x-forwarded-for
    fwd = request.headers.get("x-forwarded-for", "")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def bump(**kw):
    with lock:
        for k, v in kw.items():
            stats[k] = stats.get(k, 0) + v
        try:
            STATS_FILE.write_text(json.dumps(stats))
        except OSError:
            pass  # read only disk on some hosts, counter just stays in memory


class CheckIn(BaseModel):
    text: str
    lang: str = "auto"


class ReportIn(BaseModel):
    text: str
    scam_type: str = ""
    note: str = ""
    consent: bool = False


@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")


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
    return {"ok": True, "app": APP_VERSION, "model": model.version, "llm": llm_enabled()}


@app.post("/api/check")
def check(body: CheckIn, request: Request):
    text = body.text.strip()
    if not text:
        raise HTTPException(400, "empty message")
    ip = client_ip(request)
    if not allowed(("check", ip), CHECKS_PER_MIN):
        raise HTTPException(429, "too many checks, please wait a minute")
    text = text[:MAX_LEN]
    t0 = time.time()

    lang = body.lang if body.lang in LANGS else detect_lang(text)
    result = model.predict(text, lang=lang)
    advice = build_advice(result["verdict"], result["scam_type"], lang)

    explained_by = "rules"
    summary = advice["summary"]
    extra_spans = []
    # the AI explanation is only for risky messages, and only within the limits
    if result["verdict"] != "safe" and allowed(("ai", ip), AI_PER_MIN) and ai_budget_left():
        llm = explain(text, result["verdict"], result["scam_type"], lang)
        if llm:
            summary = llm["summary"]
            extra_spans = llm["spans"]
            explained_by = "adaption"

    bump(checked=1, flagged=int(result["verdict"] != "safe"))

    return {
        "verdict": result["verdict"],
        "verdict_text": advice["verdict_text"],
        "score": result["score"],
        "scam_type": result["scam_type"],
        "type_name": advice["type_name"],
        "summary": summary,
        "tip": advice["tip"],
        "steps": advice["steps"],
        "flags": [{"id": f["id"], "title": f["title"], "spans": f["spans"]} for f in result["flags"]],
        "links": [describe(link, lang) for link in result["links"]],
        "ai_spans": extra_spans,
        "lang": lang,
        "explained_by": explained_by,
        "model_version": result["model_version"],
        "ms": round((time.time() - t0) * 1000),
    }


@app.post("/api/report")
def report(body: ReportIn, request: Request):
    if not body.consent:
        raise HTTPException(400, "consent needed to save the message")
    if not allowed(("report", client_ip(request)), 5):
        raise HTTPException(429, "too many reports, please wait a minute")
    text = body.text.strip()[:MAX_LEN]
    if len(text) < 10:
        raise HTTPException(400, "message too short")
    row = {
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "text": text,
        "scam_type": body.scam_type[:40],
        "note": body.note[:300],
        "lang": detect_lang(text),
    }
    with lock:
        with open(REPORTS_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    bump(reports=1)
    return {"ok": True}


@app.get("/api/stats")
def get_stats():
    return {**stats, "model_version": model.version}


@app.get("/api/reports", response_class=PlainTextResponse)
def download_reports(token: str = Query("")):
    # used by pipeline/adapt_reports.py to pull new reports for retraining
    admin = os.environ.get("ADMIN_TOKEN")
    if not admin or token != admin:
        raise HTTPException(403, "forbidden")
    if not REPORTS_FILE.exists():
        return ""
    return REPORTS_FILE.read_text(encoding="utf-8")
