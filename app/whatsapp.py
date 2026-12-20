"""
Satark on WhatsApp (WhatsApp Cloud API from Meta).

Forward a message, a screenshot or a voice note to Satark's WhatsApp number and the
same check as the website comes back. Most scams arrive on WhatsApp, and elders
already know how to forward.

Set these on the server (see docs/setup-new-features.md):
  WHATSAPP_TOKEN            access token (system user token, so it doesn't expire)
  WHATSAPP_PHONE_NUMBER_ID  the business phone number id
  WHATSAPP_VERIFY_TOKEN     any secret word, typed again in the Meta webhook settings
  WHATSAPP_APP_SECRET       App settings > Basic > App secret (to check that a message really came from Meta)
  GRAPH_API_VERSION         optional, default v25.0
"""
import hashlib
import hmac
import logging
import os
import re
import secrets
import threading
import time
from collections import OrderedDict, defaultdict, deque

import httpx

from app import asr, db, server_ocr
from app.advice import TYPE_NAMES

log = logging.getLogger("satark.whatsapp")

GRAPH = "https://graph.facebook.com"
SITE = os.environ.get("SITE_URL", "https://satark-c3vi.onrender.com")
MAX_IMAGE = 8 * 1024 * 1024
MAX_AUDIO = 16 * 1024 * 1024  # WhatsApp's own limit for audio
PER_MINUTE = 15


def cfg(name):
    return os.environ.get(name, "").strip()


def enabled():
    return all(cfg(k) for k in ("WHATSAPP_TOKEN", "WHATSAPP_PHONE_NUMBER_ID", "WHATSAPP_VERIFY_TOKEN", "WHATSAPP_APP_SECRET"))


def api_version():
    return cfg("GRAPH_API_VERSION") or "v25.0"


def signature_ok(body, header):
    """Meta signs every webhook with the app secret. Anything else is not from WhatsApp."""
    secret = cfg("WHATSAPP_APP_SECRET")
    if not secret or not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header[len("sha256="):])


# ---------- talking to the Graph API (tests replace `api`) ----------

class Api:
    def __init__(self):
        self.client = httpx.Client(timeout=30)

    def _auth(self):
        return {"Authorization": "Bearer " + cfg("WHATSAPP_TOKEN")}

    def post(self, payload):
        url = f"{GRAPH}/{api_version()}/{cfg('WHATSAPP_PHONE_NUMBER_ID')}/messages"
        r = self.client.post(url, headers=self._auth(), json=payload)
        if r.status_code >= 400:
            log.warning("whatsapp send failed %s: %s", r.status_code, r.text[:300])
        return r.status_code < 400

    def media(self, media_id, max_bytes):
        meta = self.client.get(f"{GRAPH}/{api_version()}/{media_id}", headers=self._auth())
        meta.raise_for_status()
        info = meta.json()
        if int(info.get("file_size") or 0) > max_bytes:
            raise ValueError("too big")
        r = self.client.get(info["url"], headers=self._auth())
        r.raise_for_status()
        if len(r.content) > max_bytes:
            raise ValueError("too big")
        return r.content, info.get("mime_type", "")


api = Api()


def send_text(to, body):
    return api.post({"messaging_product": "whatsapp", "recipient_type": "individual", "to": to,
                     "type": "text", "text": {"preview_url": False, "body": body[:4096]}})


def send_buttons(to, body, buttons):
    return api.post({
        "messaging_product": "whatsapp", "recipient_type": "individual", "to": to, "type": "interactive",
        "interactive": {"type": "button", "body": {"text": body[:1024]},
                        "action": {"buttons": [{"type": "reply", "reply": {"id": bid, "title": title[:20]}}
                                               for bid, title in buttons[:3]]}},
    })


def mark_read(message_id):
    api.post({"messaging_product": "whatsapp", "status": "read", "message_id": message_id})


# ---------- words the bot says ----------

T = {
    "flags": {"en": "Warning signs", "hinglish": "Khatre ke nishaan", "hi": "खतरे के संकेत", "kn": "ಎಚ್ಚರಿಕೆ ಸೂಚನೆಗಳು",
              "ta": "எச்சரிக்கை அறிகுறிகள்", "te": "హెచ్చరిక సంకేతాలు"},
    "links": {"en": "Link check", "hinglish": "Link check", "hi": "लिंक की जाँच", "kn": "ಲಿಂಕ್ ಪರಿಶೀಲನೆ",
              "ta": "இணைப்பு சோதனை", "te": "లింక్ తనిఖీ"},
    "steps": {"en": "What to do now", "hinglish": "Ab kya karein", "hi": "अब क्या करें", "kn": "ಈಗ ಏನು ಮಾಡಬೇಕು",
              "ta": "இப்போது என்ன செய்ய வேண்டும்", "te": "ఇప్పుడు ఏమి చేయాలి"},
    "type": {"en": "Type", "hinglish": "Type", "hi": "प्रकार", "kn": "ಪ್ರಕಾರ", "ta": "வகை", "te": "రకం"},
    "read_shot": {"en": "I read this from your screenshot", "hinglish": "Screenshot se maine ye padha",
                  "hi": "स्क्रीनशॉट से मैंने यह पढ़ा", "kn": "ನಿಮ್ಮ ಸ್ಕ್ರೀನ್‌ಶಾಟ್‌ನಿಂದ ನಾನು ಓದಿದ್ದು",
                  "ta": "உங்கள் ஸ்கிரீன்ஷாட்டில் நான் படித்தது", "te": "మీ స్క్రీన్‌షాట్ నుండి నేను చదివింది"},
    "heard": {"en": "I heard", "hinglish": "Maine suna", "hi": "मैंने सुना", "kn": "ನಾನು ಕೇಳಿದ್ದು", "ta": "நான் கேட்டது",
              "te": "నేను విన్నది"},
    "more": {"en": "Check any message, screenshot or voice note: {url}", "hinglish": "Koi bhi message check karein: {url}",
             "hi": "कोई भी संदेश जाँचें: {url}", "kn": "ಯಾವುದೇ ಸಂದೇಶ ಪರಿಶೀಲಿಸಿ: {url}", "ta": "எந்த செய்தியையும் சோதிக்க: {url}",
             "te": "ఏ సందేశాన్నైనా తనిఖీ చేయండి: {url}"},
    "was_right": {"en": "Was this right?", "hinglish": "Kya ye sahi tha?", "hi": "क्या यह सही था?", "kn": "ಇದು ಸರಿಯೇ?",
                  "ta": "இது சரியா?", "te": "ఇది సరైనదా?"},
    "yes": {"en": "Yes", "hinglish": "Haan", "hi": "हाँ", "kn": "ಹೌದು", "ta": "ஆம்", "te": "అవును"},
    "no": {"en": "No", "hinglish": "Nahi", "hi": "नहीं", "kn": "ಇಲ್ಲ", "ta": "இல்லை", "te": "కాదు"},
    "really": {"en": "What is it really?", "hinglish": "Asal mein ye kya hai?", "hi": "असल में यह क्या है?",
               "kn": "ನಿಜವಾಗಿ ಇದು ಏನು?", "ta": "உண்மையில் இது என்ன?", "te": "నిజానికి ఇది ఏమిటి?"},
    "is_scam": {"en": "It is a scam", "hinglish": "Ye scam hai", "hi": "यह धोखा है", "kn": "ಇದು ವಂಚನೆ", "ta": "இது மோசடி",
                "te": "ఇది మోసం"},
    "is_safe": {"en": "Not a scam", "hinglish": "Scam nahi hai", "hi": "धोखा नहीं है", "kn": "ವಂಚನೆ ಅಲ್ಲ",
                "ta": "மோசடி இல்லை", "te": "మోసం కాదు"},
    "consent": {"en": "Can Satark save this message to learn from it? Only the message is saved, not your number.",
                "hinglish": "Kya Satark ye message save kare taaki seekh sake? Sirf message save hoga, aapka number nahi.",
                "hi": "क्या सतर्क इस संदेश को सीखने के लिए सेव करे? सिर्फ संदेश सेव होगा, आपका नंबर नहीं।",
                "kn": "ಕಲಿಯಲು ಈ ಸಂದೇಶವನ್ನು ಸತರ್ಕ್ ಉಳಿಸಲೇ? ಸಂದೇಶ ಮಾತ್ರ ಉಳಿಯುತ್ತದೆ, ನಿಮ್ಮ ನಂಬರ್ ಅಲ್ಲ.",
                "ta": "கற்றுக்கொள்ள இந்த செய்தியை சதர்க் சேமிக்கலாமா? செய்தி மட்டும் சேமிக்கப்படும், உங்கள் எண் அல்ல.",
                "te": "నేర్చుకోవడానికి ఈ సందేశాన్ని సతర్క్ సేవ్ చేయాలా? సందేశం మాత్రమే సేవ్ అవుతుంది, మీ నంబర్ కాదు."},
    "save": {"en": "Yes, save it", "hinglish": "Haan, save karo", "hi": "हाँ, सेव करें", "kn": "ಹೌದು, ಉಳಿಸಿ",
             "ta": "ஆம், சேமி", "te": "అవును, సేవ్"},
    "dont_save": {"en": "Don't save", "hinglish": "Save mat karo", "hi": "सेव न करें", "kn": "ಉಳಿಸಬೇಡಿ",
                  "ta": "சேமிக்க வேண்டாம்", "te": "సేవ్ వద్దు"},
    "thanks": {"en": "Thank you! This helps Satark get better.", "hinglish": "Shukriya! Isse Satark aur behtar banega.",
               "hi": "धन्यवाद! इससे सतर्क और बेहतर बनेगा।", "kn": "ಧನ್ಯವಾದ! ಇದರಿಂದ ಸತರ್ಕ್ ಇನ್ನೂ ಉತ್ತಮವಾಗುತ್ತದೆ.",
               "ta": "நன்றி! இது சதர்க்கை மேம்படுத்த உதவும்.", "te": "ధన్యవాదాలు! దీంతో సతర్క్ ఇంకా మెరుగవుతుంది."},
}

WELCOME = ("Namaste! I am *Satark*. Send me any message you are not sure about: forward the SMS or WhatsApp text, "
           "send a screenshot, or a voice note. I will tell you if it is a scam, and what to do.\n\n"
           "नमस्ते! मैं *सतर्क* हूँ। जिस संदेश पर शक हो, उसे यहाँ भेजें: टेक्स्ट, स्क्रीनशॉट या वॉइस नोट। "
           "मैं बताऊँगा कि यह धोखा है या नहीं, और क्या करें।\n\n"
           "Type *TRENDS* to see which scams are rising this week.\n"
           "Lost money already? Call *1930* now and report on cybercrime.gov.in")
NOT_SUPPORTED = ("Please send the message as text, a screenshot or a voice note.\n"
                 "कृपया संदेश टेक्स्ट, स्क्रीनशॉट या वॉइस नोट में भेजें।")
READ_FAIL = ("I could not read any message in this image. Please send a clearer screenshot, or forward the text.\n"
             "इस फोटो में मैं कोई संदेश नहीं पढ़ पाया। साफ़ स्क्रीनशॉट भेजें, या टेक्स्ट फॉरवर्ड करें।")
VOICE_OFF = ("Voice notes are not switched on yet. Please type or forward the message as text.\n"
             "वॉइस नोट अभी चालू नहीं है। कृपया संदेश टेक्स्ट में भेजें।")
VOICE_FAIL = ("I could not understand this voice note. Please try again, or type what the caller said.\n"
              "यह वॉइस नोट समझ नहीं आया। फिर से भेजें, या कॉल करने वाले ने जो कहा वह लिखकर भेजें।")
BUSY = "Too many messages in a minute. Please wait a little.\nएक मिनट में बहुत संदेश आए। थोड़ा रुककर भेजें।"
TOO_BIG = "This file is too big. Please send a smaller one.\nयह फ़ाइल बहुत बड़ी है। छोटी फ़ाइल भेजें।"
STAMP = {"scam": "🚨 *SCAM*", "suspicious": "⚠️ *SUSPICIOUS*", "safe": "✅ *LOOKS SAFE*"}
HELLO = re.compile(r"^\W*(hi+|hello|hey|help|start|menu|namaste|namaskar|नमस्ते|हेलो)\W*$", re.I)
TRENDS = re.compile(r"^\W*(trends?|rising|ट्रेंड)\W*$", re.I)


def t(key, lang):
    return T[key].get(lang) or T[key]["en"]


def format_result(d):
    lang = d.get("lang", "en")
    stamp = STAMP[d["verdict"]]
    if lang not in ("en", "hinglish"):
        stamp += f" · {d['verdict_text']}"
    lines = [stamp]
    if d.get("type_name") and d["type_name"] not in (d.get("summary") or ""):
        lines.append(f"_{t('type', lang)}: {d['type_name']}_")
    lines.append(d["summary"])
    if d.get("flags"):
        lines += ["", f"*{t('flags', lang)}*"] + [f"• {f['title']}" for f in d["flags"]]
    if d.get("links"):
        lines += ["", f"*{t('links', lang)}*"]
        for link in d["links"]:
            lines.append(f"• {link['label']}: {link['host']}")
            lines += [f"   {r}" for r in link["reasons"]]
    if d.get("qr"):
        lines += ["", f"*{d.get('qr_title', 'QR')}*"] + [f"• {q['text']}" for q in d["qr"]]
    if d.get("tip"):
        lines += ["", "💡 " + d["tip"]]
    if d.get("steps"):
        lines += ["", f"*{t('steps', lang)}*"]
        for i, s in enumerate(d["steps"], 1):
            extra = [x for x in (s.get("link"), s.get("link2")) if x and x.startswith("http")]
            lines.append(f"{i}. {s['text']}" + ("".join(" " + x for x in extra)))
    lines += ["", t("more", lang).format(url=SITE)]
    return "\n".join(lines)[:4000]


def format_trends(tr):
    rows = tr.get("rising") or [r for r in tr.get("types", []) if r["this_week"] > 0][:5]
    if not rows:
        return ("Not enough data yet this week. Check back in a few days.\n"
                "इस हफ्ते अभी पूरा डेटा नहीं है। कुछ दिन बाद देखें।\n" + SITE + "/trends")
    lines = ["📈 *Scams seen on Satark this week*"]
    for i, r in enumerate(rows, 1):
        name = TYPE_NAMES.get(r["type"], {}).get("en", "Not sure which kind")
        lines.append(f"{i}. {name}: {r['this_week']} (last week {r['last_week']})")
    lines += ["", f"More: {SITE}/trends"]
    return "\n".join(lines)


# ---------- state (small, in memory) ----------

_seen = OrderedDict()          # message ids already handled (WhatsApp can send the same webhook twice)
_pending = OrderedDict()       # check id -> what we need for the feedback buttons
_rate = defaultdict(deque)
_lock = threading.Lock()


def _first_time(message_id):
    with _lock:
        if message_id in _seen:
            return False
        _seen[message_id] = time.time()
        while len(_seen) > 5000:
            _seen.popitem(last=False)
        return True


def _allowed(sender):
    now = time.time()
    with _lock:
        q = _rate[sender]
        while q and q[0] < now - 60:
            q.popleft()
        if len(q) >= PER_MINUTE:
            return False
        q.append(now)
        if len(_rate) > 5000:
            for k in [k for k, v in _rate.items() if not v]:
                del _rate[k]
        return True


def _remember(sender, text, data, source):
    cid = secrets.token_hex(4)
    with _lock:
        _pending[cid] = {"to": sender, "text": text, "lang": data["lang"], "verdict": data["verdict"],
                         "scam_type": data.get("scam_type"), "source": source, "label": None, "at": time.time()}
        while len(_pending) > 3000:
            _pending.popitem(last=False)
        for k in [k for k, v in _pending.items() if time.time() - v["at"] > 86400]:
            del _pending[k]
    return cid


# ---------- handling messages ----------

def process_payload(payload, checker):
    """Called in the background for every webhook. `checker` = main.run_check."""
    for entry in payload.get("entry", []) or []:
        for change in entry.get("changes", []) or []:
            value = change.get("value", {}) or {}
            phone_id = (value.get("metadata") or {}).get("phone_number_id")
            if phone_id and phone_id != cfg("WHATSAPP_PHONE_NUMBER_ID"):
                continue
            for msg in value.get("messages", []) or []:
                try:
                    handle_message(msg, checker)
                except Exception:
                    log.exception("whatsapp message failed")


def _check_and_reply(sender, text, checker, source, qr=None, said=None):
    """said = (emoji, key, words): what we read from the screenshot / heard in the voice note"""
    data = checker(text, qr=qr or [], source=source, channel="whatsapp", rate_key="wa:" + sender)
    body = format_result(data)
    if said:
        emoji, key, words = said
        body = f"{emoji} {t(key, data['lang'])}: {_quote(words)}\n\n" + body
    send_text(sender, body)
    cid = _remember(sender, data.get("text", text), data, source)
    lang = data["lang"]
    send_buttons(sender, t("was_right", lang), [(f"fb:y:{cid}", t("yes", lang)), (f"fb:n:{cid}", t("no", lang))])


def _quote(text, limit=300):
    text = re.sub(r"\s+", " ", text).strip()
    return "_" + (text if len(text) <= limit else text[:limit - 3] + "...") + "_"


def handle_message(msg, checker):
    mid, sender, kind = msg.get("id"), msg.get("from"), msg.get("type")
    if not sender or not mid or not _first_time(mid):
        return
    if kind != "interactive" and not _allowed(sender):
        send_text(sender, BUSY)
        return
    if kind != "interactive":
        mark_read(mid)

    if kind == "text":
        body = (msg.get("text") or {}).get("body", "").strip()
        if HELLO.match(body) or len(body) < 5:
            send_text(sender, WELCOME)
        elif TRENDS.match(body):
            send_text(sender, format_trends(db.trends(7)))
        else:
            _check_and_reply(sender, body, checker, "text")
        return

    if kind == "document":
        doc = msg.get("document") or {}
        mime = doc.get("mime_type", "")
        if mime.startswith("image/"):
            kind, msg = "image", {**msg, "image": doc}
        elif mime.startswith("audio/"):
            kind, msg = "audio", {**msg, "audio": doc}

    if kind == "image":
        image = msg.get("image") or {}
        try:
            data, _ = api.media(image["id"], MAX_IMAGE)
        except ValueError:
            send_text(sender, TOO_BIG)
            return
        read = server_ocr.read_image(data)
        text, qr = read["text"], read["qr"]
        caption = (image.get("caption") or "").strip()
        if len(text) < 10 and len(caption) >= 20:  # a forwarded image whose message is in the caption
            text = caption
        if len(text) < 10 and not qr:
            send_text(sender, READ_FAIL)
            return
        _check_and_reply(sender, text if len(text) >= 10 else "[QR code]", checker, "screenshot", qr=qr,
                         said=("📷", "read_shot", text) if len(text) >= 10 else None)
        return

    if kind in ("audio", "voice"):
        audio = msg.get("audio") or msg.get("voice") or {}
        if not asr.enabled():
            send_text(sender, VOICE_OFF)
            return
        try:
            data, mime = api.media(audio["id"], MAX_AUDIO)
            ext = "ogg" if "ogg" in mime or "opus" in mime else (mime.split("/")[-1].split(";")[0] or "ogg")
            heard = asr.transcribe(data, filename=f"voice.{ext}", mime=mime.split(";")[0] or "audio/ogg", lang="en")
        except ValueError:
            send_text(sender, TOO_BIG)
            return
        except asr.AsrError:
            send_text(sender, VOICE_FAIL)
            return
        if len(heard) < 5:
            send_text(sender, VOICE_FAIL)
            return
        _check_and_reply(sender, heard, checker, "voice", said=("🎤", "heard", heard))
        return

    if kind == "interactive":
        reply = (msg.get("interactive") or {}).get("button_reply") or {}
        handle_button(sender, reply.get("id", ""))
        return

    send_text(sender, NOT_SUPPORTED)


def handle_button(sender, button_id):
    m = re.match(r"^fb:([ynsocx]):([0-9a-f]{8})$", button_id or "")
    if not m:
        return
    what, cid = m.groups()
    with _lock:
        p = _pending.get(cid)
    if not p or p["to"] != sender:
        send_text(sender, T["thanks"]["en"])
        return
    lang = p["lang"]
    if what == "y":
        db.add_feedback("whatsapp", p["source"], lang, p["verdict"], p["scam_type"], correct=True)
        _pending.pop(cid, None)
        send_text(sender, t("thanks", lang))
    elif what == "n":
        send_buttons(sender, t("really", lang), [(f"fb:s:{cid}", t("is_scam", lang)), (f"fb:o:{cid}", t("is_safe", lang))])
    elif what in ("s", "o"):
        p["label"] = "scam" if what == "s" else "safe"
        send_buttons(sender, t("consent", lang), [(f"fb:c:{cid}", t("save", lang)), (f"fb:x:{cid}", t("dont_save", lang))])
    elif what in ("c", "x"):
        consent = what == "c"
        db.add_feedback("whatsapp", p["source"], lang, p["verdict"], p["scam_type"], correct=False,
                        label=p["label"], consent=consent, text=p["text"] if consent else None)
        _pending.pop(cid, None)
        send_text(sender, t("thanks", lang))
