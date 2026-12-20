"""
Link reputation: things we can only know by asking the internet.

  1. public phishing lists      OpenPhish community feed + phishunt.io, downloaded
                                every few hours and kept in memory
  2. how old the website is     RDAP (the new WHOIS). Scam sites are often a few days old.
  3. Google Safe Browsing       only when GSB_API_KEY is set

We never open the suspicious link itself, we only ask about its name.
Switched off with LINK_REPUTATION=0 (tests, evaluate.py and train.py run offline).
"""
import logging
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import datetime, timezone

import httpx

from app.domains import CHAT_LINKS, SHORTENERS, host_of, is_known, matches, registered_domain

log = logging.getLogger("satark.reputation")

# OpenPhish community feed is free for non-commercial use (Satark is a free student project).
# phishunt.io data is CC0.
FEEDS = [
    ("OpenPhish", "https://openphish.com/feed.txt"),
    ("phishunt.io", "https://phishunt.io/feed.txt"),
    ("phishunt.io", "https://phishunt.io/blocklist/domains.txt"),
]
REFRESH_HOURS = float(os.environ.get("PHISH_REFRESH_HOURS", "6"))
NEW_SITE_DAYS = int(os.environ.get("NEW_SITE_DAYS", "30"))
TIME_BUDGET = 3.0  # seconds we may spend on the internet for one check

# big sites where scammers host pages (a Google Form, a Drive file). One bad page there
# must not mark the whole site, so for these only the exact link counts.
SHARED_HOSTS = ("docs.google.com", "drive.google.com", "sites.google.com", "forms.gle", "storage.googleapis.com",
                "firebasestorage.googleapis.com", "onedrive.live.com", "1drv.ms", "dropbox.com", "github.com",
                "raw.githubusercontent.com", "notion.so", "notion.site", "canva.com", "linktr.ee", "t.co")
# website makers: anyone gets name.web.app for free, so the age of web.app means nothing
FREE_HOSTS = ("web.app", "firebaseapp.com", "github.io", "blogspot.com", "vercel.app", "netlify.app", "pages.dev",
              "glitch.me", "herokuapp.com", "wixsite.com", "weebly.com", "000webhostapp.com", "ngrok-free.app",
              "ngrok.io", "onrender.com", "replit.app", "workers.dev", "azurewebsites.net", "appspot.com",
              "godaddysites.com", "square.site", "webflow.io", "framer.app", "mystrikingly.com", "wordpress.com")

_hosts = {}      # host -> list name
_urls = {}       # normalised url -> list name
_loaded = {"at": None, "count": 0, "errors": []}
_age_cache = {}  # domain -> (time looked up, days or None)
_started = False
_lock = threading.Lock()
_pool = ThreadPoolExecutor(max_workers=6)
_client = None


def http():
    """One shared client (keeps connections open between checks)."""
    global _client
    if _client is None:
        _client = httpx.Client(timeout=TIME_BUDGET, follow_redirects=True,
                               headers={"User-Agent": "Satark/1.3 (scam checker, student project)"})
    return _client


def enabled():
    return os.environ.get("LINK_REPUTATION", "1") != "0"


def gsb_key():
    return os.environ.get("GSB_API_KEY", "").strip()


def norm_url(url):
    u = url.strip().lower()
    u = re.sub(r"^[a-z]+://", "", u)
    if u.startswith("www."):
        u = u[4:]
    return u.rstrip("/")


def _shared(host):
    return any(matches(host, s) for s in SHARED_HOSTS) or is_known(host)


# ---------- 1. phishing lists ----------

def parse_feed(text, name):
    """One url or domain per line. Returns (hosts, urls)."""
    hosts, urls = {}, {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "!", ";")):
            continue
        line = line.split()[-1]  # "0.0.0.0 bad.example" hosts-file style
        host = host_of(line)
        if not host or "." not in host:
            continue
        if "/" in re.sub(r"^[a-z]+://", "", line.lower()).rstrip("/"):
            urls[norm_url(line)] = name
            if not _shared(host):
                hosts[host] = name
        elif not _shared(host):
            hosts[host] = name
    return hosts, urls


def refresh_feeds(client=None):
    own = client is None
    client = client or httpx.Client(timeout=20, follow_redirects=True, headers={"User-Agent": "Satark/1.3 (student project)"})
    hosts, urls, errors = {}, {}, []
    for name, url in FEEDS:
        try:
            r = client.get(url)
            r.raise_for_status()
            h, u = parse_feed(r.text, name)
            hosts.update(h)
            urls.update(u)
        except Exception as e:
            errors.append(f"{name}: {type(e).__name__}")
            log.warning("phishing feed %s failed: %s", url, e)
    if own:
        client.close()
    if hosts or urls:
        with _lock:
            _hosts.clear()
            _hosts.update(hosts)
            _urls.clear()
            _urls.update(urls)
            _loaded.update(at=datetime.now(timezone.utc).isoformat(timespec="minutes"), count=len(hosts) + len(urls))
    _loaded["errors"] = errors
    return len(hosts) + len(urls)


def _feed_loop():
    while True:
        try:
            refresh_feeds()
        except Exception as e:  # pragma: no cover
            log.warning("feed refresh crashed: %s", e)
        time.sleep(REFRESH_HOURS * 3600)


def start():
    """Download the lists in the background (called once when the server starts)."""
    global _started
    if _started or not enabled():
        return
    _started = True
    threading.Thread(target=_feed_loop, daemon=True, name="phish-feeds").start()


def status():
    return {"on": enabled(), "phishing_list": _loaded["count"], "list_updated": _loaded["at"],
            "safe_browsing": bool(gsb_key())}


def on_list(url):
    host = host_of(url)
    with _lock:
        name = _urls.get(norm_url(url))
        if name:
            return name
        if not _shared(host):
            # the exact host, or a parent like bad.example for x.bad.example
            parts = host.split(".")
            for i in range(len(parts) - 1):
                name = _hosts.get(".".join(parts[i:]))
                if name:
                    return name
    return None


# ---------- 2. website age (RDAP) ----------

def _registration_date(data):
    for ev in data.get("events", []) or []:
        if ev.get("eventAction") == "registration" and ev.get("eventDate"):
            try:
                return datetime.fromisoformat(ev["eventDate"].replace("Z", "+00:00"))
            except ValueError:
                return None
    return None


def site_age_days(domain, client=None):
    cached = _age_cache.get(domain)
    if cached and time.time() - cached[0] < (86400 if cached[1] is not None else 3600):
        return cached[1]
    days = None
    try:
        c = client or http()
        r = c.get(f"https://rdap.org/domain/{domain}", headers={"Accept": "application/rdap+json"})
        if r.status_code == 200:
            reg = _registration_date(r.json())
            if reg:
                if reg.tzinfo is None:
                    reg = reg.replace(tzinfo=timezone.utc)
                days = max(0, (datetime.now(timezone.utc) - reg).days)
    except Exception as e:
        log.info("rdap %s: %s", domain, e)
    if len(_age_cache) > 5000:
        _age_cache.clear()
    _age_cache[domain] = (time.time(), days)
    return days


def _age_worth_asking(host):
    if not host or re.match(r"^\d{1,3}(\.\d{1,3}){3}$", host) or "." not in host:
        return False
    if is_known(host) or any(matches(host, s) for s in SHORTENERS + CHAT_LINKS + SHARED_HOSTS + FREE_HOSTS):
        return False
    return True


# ---------- 3. Google Safe Browsing ----------

def safe_browsing(urls, client=None):
    key = gsb_key()
    if not key or not urls:
        return set()
    entries = [{"url": u if re.match(r"^[a-z]+://", u, re.I) else "http://" + u} for u in urls]
    body = {
        "client": {"clientId": "satark", "clientVersion": "1.3"},
        "threatInfo": {
            "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE", "POTENTIALLY_HARMFUL_APPLICATION"],
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": entries,
        },
    }
    try:
        c = client or http()
        r = c.post("https://safebrowsing.googleapis.com/v4/threatMatches:find", params={"key": key}, json=body)
        r.raise_for_status()
        bad = {m.get("threat", {}).get("url", "") for m in r.json().get("matches", [])}
        return {norm_url(u) for u in bad if u}
    except Exception as e:
        log.info("safe browsing: %s", e)
        return set()


# ---------- put it together ----------

def _raise(link, status, reason, **params):
    rank = {"official": 0, "unknown": 1, "risky": 2, "fake": 3}
    if rank[status] > rank.get(link["status"], 1):
        link["status"] = status
    # "we don't know this website" is no longer true once we know something
    link["reasons"] = [r for r in link["reasons"] if r[0] not in ("unknown", "sender_code")]
    link["reasons"].append([reason, params])


def enrich(links):
    """Adds what the internet knows to the links found by linkcheck.check_links (changes them in place)."""
    if not enabled() or not links:
        return links
    todo = [l for l in links if l["status"] != "official" and not any(matches(l["host"], c) for c in CHAT_LINKS)]
    if not todo:
        return links

    for link in todo:
        name = on_list(link["url"])
        if name:
            _raise(link, "fake", "phish_list", source=name)

    # website age and Safe Browsing, at the same time, within the time budget
    domains = {}
    for link in todo:
        if link["status"] != "fake" and _age_worth_asking(link["host"]):
            domains.setdefault(registered_domain(link["host"]), []).append(link)
    jobs = {_pool.submit(site_age_days, d): d for d in domains}
    gsb_job = _pool.submit(safe_browsing, [l["url"] for l in todo]) if gsb_key() else None
    all_jobs = list(jobs) + ([gsb_job] if gsb_job else [])
    done, _ = wait(all_jobs, timeout=TIME_BUDGET + 0.5)

    for job, domain in jobs.items():
        if job not in done:
            continue
        days = job.result()
        if days is not None and days < NEW_SITE_DAYS:
            for link in domains[domain]:
                _raise(link, "risky", "new_site", days=days)
    if gsb_job and gsb_job in done:
        bad = gsb_job.result()
        for link in todo:
            if norm_url(link["url"]) in bad:
                _raise(link, "fake", "safe_browsing")
    return links
