"""
Where Satark saves things.

DATABASE_URL set (free Neon Postgres)  -> data stays after a restart
DATABASE_URL not set                   -> a local SQLite file (fine on a laptop;
                                          on Render's free plan it is wiped on every deploy)

What we save:
  checks    one row per check, but NOT the message: only date, channel, language,
            verdict and scam type. This is what the trends page counts.
  feedback  "Was this right?" answers. The message text only if the user ticked the box.
  reports   "Report this message", always with the user's consent.
"""
import logging
import os
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import (Boolean, Column, DateTime, Integer, MetaData, String, Table, Text, create_engine,
                        func, insert, select, update)

log = logging.getLogger("satark.db")
ROOT = Path(__file__).resolve().parent.parent

meta = MetaData()

checks = Table(
    "checks", meta,
    Column("id", Integer, primary_key=True),
    Column("created", DateTime(timezone=True), index=True),
    Column("channel", String(16)),    # web / whatsapp
    Column("source", String(16)),     # text / screenshot / voice / qr
    Column("lang", String(12)),
    Column("verdict", String(12)),
    Column("scam_type", String(40)),
)

feedback = Table(
    "feedback", meta,
    Column("id", Integer, primary_key=True),
    Column("created", DateTime(timezone=True), index=True),
    Column("channel", String(16)),
    Column("source", String(16)),
    Column("lang", String(12)),
    Column("verdict", String(12)),    # what Satark said
    Column("scam_type", String(40)),
    Column("correct", Boolean),       # was Satark right?
    Column("label", String(12)),      # if not: what the user says it is (scam / safe)
    Column("consent", Boolean),
    Column("text", Text),             # only when consent is true
    Column("reviewed", Boolean, default=False),
)

reports = Table(
    "reports", meta,
    Column("id", Integer, primary_key=True),
    Column("created", DateTime(timezone=True), index=True),
    Column("channel", String(16)),
    Column("lang", String(12)),
    Column("scam_type", String(40)),
    Column("note", String(300)),
    Column("text", Text),
)

_lock = threading.Lock()
_engine = None
_kind = None
_problem = ""
_retry_at = 0.0
RETRY_SECONDS = 300


def _database_url():
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        path = os.environ.get("SQLITE_PATH") or str(ROOT / "data" / "satark.db")
        return "sqlite:///" + path, "sqlite"
    # Neon / Render give postgres:// or postgresql:// ; SQLAlchemy wants the driver name too
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url, "postgres"


def engine():
    """The database. If Postgres (Neon) can't be reached we use a local SQLite file,
    and try Postgres again every few minutes, so one bad start doesn't lose the data for days."""
    global _engine, _kind, _problem, _retry_at
    if _engine is not None and not (_problem and time.time() > _retry_at):
        return _engine
    with _lock:
        if _engine is not None and not (_problem and time.time() > _retry_at):
            return _engine
        url, kind = _database_url()
        try:
            if kind == "sqlite":
                eng = create_engine(url, connect_args={"check_same_thread": False})
            else:
                # Neon sleeps after a few idle minutes, pre_ping reconnects quietly
                eng = create_engine(url, pool_pre_ping=True, pool_size=3, max_overflow=2, pool_recycle=280,
                                    connect_args={"connect_timeout": 10})
            meta.create_all(eng)
            _problem = ""
        except Exception as e:  # wrong URL, Neon down... keep the app working on SQLite
            log.error("database problem, using local SQLite for now: %s", e)
            _problem = f"{kind} failed: {type(e).__name__}"
            _retry_at = time.time() + RETRY_SECONDS
            if _engine is not None:
                return _engine
            url, kind = "sqlite:///" + str(ROOT / "data" / "satark.db"), "sqlite"
            eng = create_engine(url, connect_args={"check_same_thread": False})
            meta.create_all(eng)
        _engine, _kind = eng, kind
        return _engine


def kind():
    engine()
    return _kind + (f" ({_problem})" if _problem else "")


def now():
    return datetime.now(timezone.utc)


def _run(stmt):
    with engine().begin() as conn:
        return conn.execute(stmt)


# ---------- writes ----------

def log_check(channel, source, lang, verdict, scam_type):
    try:
        _run(insert(checks).values(created=now(), channel=channel[:16], source=(source or "text")[:16],
                                   lang=(lang or "")[:12], verdict=verdict[:12], scam_type=((scam_type or '')[:40] or None)))
    except Exception as e:  # never let a counter break a check
        log.warning("could not log check: %s", e)


def add_feedback(channel, source, lang, verdict, scam_type, correct, label=None, consent=False, text=None):
    res = _run(insert(feedback).values(
        created=now(), channel=channel[:16], source=(source or "text")[:16], lang=(lang or "")[:12],
        verdict=(verdict or "")[:12], scam_type=((scam_type or '')[:40] or None), correct=bool(correct),
        label=((label or '')[:12] or None), consent=bool(consent), text=(text if consent and text else None), reviewed=False))
    return res.inserted_primary_key[0]


def add_report(channel, lang, scam_type, note, text):
    res = _run(insert(reports).values(created=now(), channel=channel[:16], lang=(lang or "")[:12],
                                      scam_type=((scam_type or '')[:40] or None), note=(note or "")[:300], text=text))
    return res.inserted_primary_key[0]


def mark_reviewed(ids):
    if ids:
        _run(update(feedback).where(feedback.c.id.in_(list(ids))).values(reviewed=True))


# ---------- reads ----------

def _aware(dt):
    # SQLite gives back naive datetimes
    return dt if dt is None or dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def export_feedback(only_unreviewed=False):
    q = select(feedback).where(feedback.c.consent.is_(True), feedback.c.text.is_not(None)).order_by(feedback.c.id)
    if only_unreviewed:
        q = q.where(feedback.c.reviewed.is_not(True))
    with engine().begin() as conn:
        rows = conn.execute(q).mappings().all()
    return [{**dict(r), "created": _aware(r["created"]).isoformat(timespec="seconds")} for r in rows]


def export_reports():
    with engine().begin() as conn:
        rows = conn.execute(select(reports).order_by(reports.c.id)).mappings().all()
    return [{"time": _aware(r["created"]).strftime("%Y-%m-%d %H:%M:%S"), "text": r["text"],
             "scam_type": r["scam_type"] or "", "note": r["note"] or "", "lang": r["lang"] or "",
             "channel": r["channel"]} for r in rows]


def counts():
    with engine().begin() as conn:
        total = conn.execute(select(func.count()).select_from(checks)).scalar() or 0
        flagged = conn.execute(select(func.count()).select_from(checks).where(checks.c.verdict != "safe")).scalar() or 0
        reps = conn.execute(select(func.count()).select_from(reports)).scalar() or 0
        first = conn.execute(select(func.min(checks.c.created))).scalar()
    since = _aware(first).strftime("%Y-%m-%d") if first else now().strftime("%Y-%m-%d")
    return {"checked": total, "flagged": flagged, "reports": reps, "since": since}


IST = timezone(timedelta(hours=5, minutes=30))


def trends(days=7, at=None):
    """Scam types this week vs the week before, from checks + user reports."""
    at = at or now()
    start = at - timedelta(days=2 * days)
    mid = at - timedelta(days=days)
    with engine().begin() as conn:
        rows = conn.execute(select(checks.c.created, checks.c.verdict, checks.c.scam_type, checks.c.lang,
                                   checks.c.channel, checks.c.source)
                            .where(checks.c.created >= start)).all()
        reps = conn.execute(select(reports.c.created, reports.c.scam_type).where(reports.c.created >= start)).all()

    this, last = {}, {}
    this_reports = {}
    total = flagged = total_before = flagged_before = 0
    by_lang, by_channel, by_source = {}, {}, {}
    daily = {}
    for created, verdict, stype, lang, channel, source in rows:
        created = _aware(created)
        recent = created >= mid
        if recent:
            total += 1
            by_channel[channel] = by_channel.get(channel, 0) + 1
            by_source[source] = by_source.get(source, 0) + 1
        else:
            total_before += 1
        if verdict == "safe":
            continue
        day = created.astimezone(IST).strftime("%Y-%m-%d")  # days as people in India count them
        daily[day] = daily.get(day, 0) + 1
        key = stype or "unclear"
        if recent:
            flagged += 1
            this[key] = this.get(key, 0) + 1
            by_lang[lang] = by_lang.get(lang, 0) + 1
        else:
            flagged_before += 1
            last[key] = last.get(key, 0) + 1
    for created, stype in reps:
        if _aware(created) >= mid:
            key = stype or "unclear"
            this_reports[key] = this_reports.get(key, 0) + 1

    types = sorted(set(this) | set(last) | set(this_reports))
    table = []
    for t in types:
        now_n, before = this.get(t, 0), last.get(t, 0)
        table.append({"type": t, "this_week": now_n, "last_week": before, "change": now_n - before,
                      "reports": this_reports.get(t, 0)})
    table.sort(key=lambda r: (-r["this_week"], -r["change"], r["type"]))
    rising = [r for r in table if r["change"] > 0 and r["this_week"] >= 2 and r["type"] != "unclear"]
    rising.sort(key=lambda r: (-r["change"], -r["this_week"]))

    series = []
    for i in range(2 * days - 1, -1, -1):
        d = (at.astimezone(IST) - timedelta(days=i)).strftime("%Y-%m-%d")
        series.append({"day": d, "flagged": daily.get(d, 0)})

    return {
        "days": days,
        "updated": at.isoformat(timespec="minutes"),
        "checks_this_week": total,
        "flagged_this_week": flagged,
        "checks_last_week": total_before,
        "flagged_last_week": flagged_before,
        "types": table,
        "rising": rising[:5],
        "by_lang": by_lang,
        "by_channel": by_channel,
        "by_source": by_source,
        "daily": series,
    }
