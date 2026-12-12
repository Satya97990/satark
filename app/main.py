import json
import os
import threading
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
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
from app.model import Satark  # noqa: E402
from app.textutils import detect_lang  # noqa: E402
STATIC = Path(__file__).resolve().parent / "static"
DATA = ROOT / "data"
STATS_FILE = DATA / "stats.json"
REPORTS_FILE = DATA / "reports.jsonl"
MAX_LEN = 2000

app = FastAPI(title="Satark - Sach ya scam?")
app.mount("/static", StaticFiles(directory=STATIC), name="static")

model = Satark()  # loads the newest model/satark_vN.joblib (or MODEL_VERSION from env)

lock = threading.Lock()


def load_stats():
    try:
        return json.loads(STATS_FILE.read_text())
    except Exception:
        return {"checked": 0, "flagged": 0, "reports": 0, "since": time.strftime("%Y-%m-%d %H:%M")}


stats = load_stats()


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
    return {"ok": True, "model": model.version, "llm": llm_enabled()}


@app.post("/api/check")
def check(body: CheckIn):
    text = body.text.strip()
    if not text:
        raise HTTPException(400, "empty message")
    text = text[:MAX_LEN]
    t0 = time.time()

    lang = body.lang if body.lang in LANGS else detect_lang(text)
    result = model.predict(text, lang=lang)
    advice = build_advice(result["verdict"], result["scam_type"], lang)

    explained_by = "rules"
    summary = advice["summary"]
    llm = explain(text, result["verdict"], result["scam_type"], lang)
    extra_spans = []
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
        "ai_spans": extra_spans,
        "lang": lang,
        "explained_by": explained_by,
        "model_version": result["model_version"],
        "ms": round((time.time() - t0) * 1000),
    }


@app.post("/api/report")
def report(body: ReportIn):
    if not body.consent:
        raise HTTPException(400, "consent needed to save the message")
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
