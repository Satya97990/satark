"""
QR codes found in a screenshot.

The QR trick seen most in India: "scan this QR to RECEIVE your refund / prize / payment".
A UPI QR can only SEND money from the person who scans it. So we read what is inside
the QR and say it in plain words: who gets the money, and how much.

The QR is read on the phone (web app) or on our server (WhatsApp bot); this file only
looks at the text that was inside it.
"""
import re
from urllib.parse import parse_qs, unquote_plus, urlparse

from app.domains import host_of
from app.textutils import URL_RE

# words that say "you will get money" in the message around the QR
RECEIVE = (r"\b(receive|received|refund|cash ?back|prize|reward|lottery|won|winner|winning|claim|"
           r"get (your |the )?(money|amount|payment|refund)|credited|paise milenge|paisa milega|paise wapas|wapas milenge)\b"
           r"|पाने|मिलेंगे|प्राप्त|रिफंड|इनाम|ಪಡೆ|ರಿಫಂಡ್|ಬಹುಮಾನ|பெற|ரீஃபண்ட்|பரிசு|పొంద|రీఫండ్|బహుమతి")

TEXTS = {
    "title": {"en": "QR code in the screenshot", "hinglish": "Screenshot mein QR code", "hi": "स्क्रीनशॉट में QR कोड",
              "kn": "ಸ್ಕ್ರೀನ್‌ಶಾಟ್‌ನಲ್ಲಿ QR ಕೋಡ್", "ta": "ஸ்கிரீன்ஷாட்டில் QR குறியீடு", "te": "స్క్రీన్‌షాట్‌లో QR కోడ్"},
    "upi": {
        "en": "This QR code is for PAYING money{amount} to {who}. Scanning a QR code never gives you money. Scan it only if you want to pay this person.",
        "hinglish": "Ye QR code {who} ko paise BHEJNE ke liye hai{amount}. QR scan karne se kabhi paise nahi milte. Sirf tabhi scan karo jab inhe pay karna ho.",
        "hi": "यह QR कोड {who} को पैसे भेजने के लिए है{amount}। QR स्कैन करने से कभी पैसे नहीं मिलते। तभी स्कैन करें जब आपको इन्हें पैसे देने हों।",
        "kn": "ಈ QR ಕೋಡ್ {who} ಅವರಿಗೆ ಹಣ ಕಳುಹಿಸಲು{amount}. QR ಸ್ಕ್ಯಾನ್ ಮಾಡಿದರೆ ಎಂದಿಗೂ ಹಣ ಸಿಗುವುದಿಲ್ಲ. ಅವರಿಗೆ ಹಣ ಕೊಡಬೇಕಿದ್ದರೆ ಮಾತ್ರ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ.",
        "ta": "இந்த QR குறியீடு {who} அவர்களுக்கு பணம் அனுப்புவதற்கானது{amount}. QR ஸ்கேன் செய்தால் ஒருபோதும் பணம் கிடைக்காது. அவருக்கு பணம் செலுத்த வேண்டுமென்றால் மட்டும் ஸ்கேன் செய்யுங்கள்.",
        "te": "ఈ QR కోడ్ {who} కి డబ్బు పంపడానికి{amount}. QR స్కాన్ చేస్తే ఎప్పుడూ డబ్బు రాదు. వారికి డబ్బు చెల్లించాలనుకుంటేనే స్కాన్ చేయండి.",
    },
    "url": {
        "en": "This QR code opens a website: {host}. See the link check above.",
        "hinglish": "Ye QR code ek website kholta hai: {host}. Upar link check dekho.",
        "hi": "यह QR कोड एक वेबसाइट खोलता है: {host}। ऊपर लिंक की जाँच देखें।",
        "kn": "ಈ QR ಕೋಡ್ ಒಂದು ವೆಬ್‌ಸೈಟ್ ತೆರೆಯುತ್ತದೆ: {host}. ಮೇಲಿನ ಲಿಂಕ್ ಪರಿಶೀಲನೆ ನೋಡಿ.",
        "ta": "இந்த QR குறியீடு ஒரு இணையதளத்தைத் திறக்கும்: {host}. மேலே உள்ள இணைப்பு சோதனையைப் பாருங்கள்.",
        "te": "ఈ QR కోడ్ ఒక వెబ్‌సైట్ తెరుస్తుంది: {host}. పైన లింక్ తనిఖీ చూడండి.",
    },
    "text": {
        "en": "This QR code has this text: \"{text}\"",
        "hinglish": "Is QR code mein ye likha hai: \"{text}\"",
        "hi": "इस QR कोड में यह लिखा है: \"{text}\"",
        "kn": "ಈ QR ಕೋಡ್‌ನಲ್ಲಿ ಇದು ಇದೆ: \"{text}\"",
        "ta": "இந்த QR குறியீட்டில் இது உள்ளது: \"{text}\"",
        "te": "ఈ QR కోడ్‌లో ఇది ఉంది: \"{text}\"",
    },
}


def _t(key, lang):
    table = TEXTS[key]
    return table.get(lang) or table["en"]


def parse_upi(payload):
    """upi://pay?pa=someone@ybl&pn=Name&am=500&tn=note -> dict, or None if it is not a UPI QR."""
    if not payload.lower().startswith("upi:"):
        return None
    u = urlparse(payload)
    q = {k.lower(): unquote_plus(v[0]).strip() for k, v in parse_qs(u.query).items() if v}
    return {"pa": q.get("pa", "")[:80], "pn": q.get("pn", "")[:80], "am": q.get("am", "")[:15],
            "tn": q.get("tn", "")[:120], "mc": q.get("mc", "")}


def _amount(am):
    try:
        val = float(am)
    except (TypeError, ValueError):
        return ""
    return f"{val:,.0f}" if val == int(val) else f"{val:,.2f}"


def analyze(payloads, text, lang):
    """QR payloads -> (items to show, extra warning signs for the score)."""
    items, flags = [], []
    seen = set()
    for raw in (payloads or [])[:5]:
        p = str(raw).strip()[:1000]
        if not p or p in seen:
            continue
        seen.add(p)
        upi = parse_upi(p)
        if upi and upi["pa"]:
            who = f"{upi['pn']} ({upi['pa']})" if upi["pn"] else upi["pa"]
            amount = _amount(upi["am"])
            amount_txt = f" (Rs {amount})" if amount and lang in ("en", "hinglish") else (f" (₹{amount})" if amount else "")
            items.append({"kind": "upi", "payee": upi["pn"], "upi_id": upi["pa"], "amount": amount, "note": upi["tn"],
                          "text": _t("upi", lang).format(who=who, amount=amount_txt)})
        elif URL_RE.fullmatch(p) or re.match(r"^https?://", p, re.I):
            items.append({"kind": "url", "url": p, "host": host_of(p), "text": _t("url", lang).format(host=host_of(p))})
        else:
            short = p if len(p) <= 120 else p[:117] + "..."
            items.append({"kind": "text", "text": _t("text", lang).format(text=short)})

    has_upi = any(i["kind"] == "upi" for i in items)
    context = " ".join([text or ""] + [i.get("note", "") + " " + i.get("payee", "") for i in items if i["kind"] == "upi"])
    if has_upi and re.search(RECEIVE, context, re.I):
        spans = [[m.start(), m.end()] for m in re.finditer(RECEIVE, text or "", re.I) if m.end() > m.start()]
        flags.append({"id": "qr_receive", "weight": 0.55, "spans": spans})
    return items, flags


def qr_title(lang):
    return _t("title", lang)


def links_text(items):
    """QR links are added to the message text, so the normal link check looks at them too."""
    return "".join(f"\n[QR] {i['url']}" for i in items if i["kind"] == "url")
