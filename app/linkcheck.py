"""
Link check: looks at every link in a message and says in simple words
why it looks fake. No internet calls, it only reads the link text.

Order of checks for one link:
  chat link     wa.me, t.me, WhatsApp group invite      -> risky
  real site     amazon.in, fkrt.it, *.gov.in, *.bank.in -> official
  ip address    http://103.21.58.77/login               -> fake
  punycode      xn--... (letters from other alphabets)   -> fake
  brand misuse  sbi-kyc-update.live (has 'sbi', not SBI) -> fake
  look-alike    amaz0n, flipkrat, phonpe                 -> fake
  short link    bit.ly, tinyurl                          -> risky
  apk file      something.apk                            -> risky
  cheap ending  .top .live .shop .click ...              -> risky
  scam words    kyc / reward / claim ... in the name     -> risky
  anything else                                          -> unknown
"""
import re

from app.domains import (BANK_BRANDS, BRANDS, CHAT_LINKS, RISKY_ENDINGS, SCAM_WORDS, SHORT_BRANDS,
                         SHORTENERS, brand_site, host_of, is_known, matches, registered_domain)
from app.textutils import URL_RE

# brands where a 1-letter typo is a clear trick. Left out: zomato (tomato),, kotak (kodak), google (goggle), canara (canary)
# myntra (mantra), kotak (kodak), google (goggle), canara (canary), delhivery (delivery)
TYPO_BRANDS = ("amazon", "flipkart", "paytm", "phonepe", "swiggy", "irctc", "icici", "airtel",
               "bluedart", "indiapost", "incometax", "parivahan", "whatsapp", "youtube")

IP_RE = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")


def edit_distance(a, b):
    """Levenshtein distance, but swapping two letters next to each other costs 1 (flipkrat)."""
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        d[i][0] = i
    for j in range(len(b) + 1):
        d[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[len(a)][len(b)]


def unmask(word):
    """amaz0n -> amazon, paytrn -> paytm, sb1 -> sbi. Returns a few guesses."""
    base = word.replace("rn", "m").replace("vv", "w")
    swaps = {"0": "o", "3": "e", "4": "a", "5": "s", "7": "t", "8": "b", "@": "a"}
    for k, v in swaps.items():
        base = base.replace(k, v)
    return {base.replace("1", "i"), base.replace("1", "l")}


def has_brand(word, key):
    if key in SHORT_BRANDS:
        return word.startswith(key) or word.endswith(key)
    return key in word


def find_brand(host):
    """Which brand name does this link use? -> (key, how, word) or None"""
    words = [w for w in re.split(r"[.\-_]", host) if w]
    for w in words:
        for key in BRANDS:
            if has_brand(w, key):
                return key, "name", w
    for w in words:
        if not re.search(r"\d|rn|vv", w):
            continue
        for guess in unmask(w):
            for key in BRANDS:
                if has_brand(guess, key):
                    return key, "lookalike", w
    for w in words:
        if len(w) < 5:
            continue
        for key in TYPO_BRANDS:
            if w != key and abs(len(w) - len(key)) <= 1 and edit_distance(w, key) == 1:
                return key, "lookalike", w
    return None


def real_site(key):
    # first real domain that looks like a normal web address (skip the bare ".sbi" entry)
    return next(d for d in BRANDS[key][1] if "." in d)


# company sms links often carry the sender code (header) in the path:
# nms.care/NTMED/..., acl.cc/BLUDRT/..., 0kb.in/PWALLA/... In all my real sms every link
# like this was from a real company, and no scam link had it. Not a proof, so the link
# stays "unknown", it just doesn't count as a warning sign.
CODE_RE = re.compile(r"^[A-Z]{5,6}$")


def sender_code(url):
    path = re.sub(r"^(?i:https?://)", "", url).split("/")[1:]
    return next((p for p in path if CODE_RE.match(p)), None)


def check_link(url):
    host = host_of(url)
    low = url.lower()
    out = {"url": url, "host": host, "status": "unknown", "reasons": [], "brand": None}

    def add(status, reason, **params):
        rank = {"official": 0, "unknown": 1, "risky": 2, "fake": 3}
        if rank[status] > rank[out["status"]] or out["status"] == "official":
            out["status"] = status
        out["reasons"].append([reason, params])

    if any(matches(host, c) for c in CHAT_LINKS):
        add("risky", "chat_link")
        return out

    if is_known(host) and ".apk" not in low:
        key = brand_site(host)
        out["status"] = "official"
        if key:
            out["brand"] = BRANDS[key][0]
            out["reasons"].append(["official", {"brand": BRANDS[key][0]}])
        elif host.endswith(".gov.in") or host.endswith(".nic.in"):
            out["reasons"].append(["government", {}])
        elif host.endswith(".bank.in"):
            out["reasons"].append(["real_bank", {}])
        else:
            out["reasons"].append(["known", {"site": registered_domain(host)}])
        return out

    if IP_RE.match(host):
        add("fake", "ip_address")
    if "xn--" in host:
        add("fake", "punycode")

    found = find_brand(host)
    if found:
        key, how, word = found
        name = BRANDS[key][0]
        out["brand"] = name
        if how == "lookalike":
            add("fake", "lookalike", brand=name, word=word, real=real_site(key))
        else:
            add("fake", "brand_misuse", brand=name, real=real_site(key), site=registered_domain(host))
        if key in BANK_BRANDS:
            add("fake", "bank_domain")

    if any(matches(host, s) for s in SHORTENERS):
        add("risky", "short_link")
    if ".apk" in low:
        add("risky", "apk_file")
    ending = host.rsplit(".", 1)[-1]
    if ending in RISKY_ENDINGS:
        add("risky", "cheap_ending", ending="." + ending)
    if not out["reasons"]:
        # only the name part, not the ending (nms.care is not a "customer care" scam)
        name_words = re.split(r"[.\-_]", registered_domain(host).rsplit(".", 1)[0])
        hits = [w for w in name_words if w in SCAM_WORDS]
        if hits:
            add("risky", "scam_words", words=", ".join(hits[:2]))
    if not out["reasons"]:
        code = sender_code(url)
        if code:
            out["code"] = code
            out["reasons"].append(["sender_code", {"code": code}])
        else:
            out["reasons"].append(["unknown", {}])
    return out


def check_links(text):
    """All links in the message with their position, for highlighting."""
    found = []
    for m in URL_RE.finditer(text):
        url = m.group(0).rstrip(".,;:!)'\"")
        if not url:
            continue
        item = check_link(url)
        item["span"] = [m.start(), m.start() + len(url)]
        found.append(item)
    return found


# ---------- text shown to the user (fixed, never from the AI) ----------

STATUS = {
    "official": {"en": "Real website", "hinglish": "Asli website", "hi": "असली वेबसाइट",
                 "kn": "ನಿಜವಾದ ವೆಬ್‌ಸೈಟ್", "ta": "உண்மையான இணையதளம்", "te": "అసలైన వెబ్‌సైట్"},
    "fake": {"en": "Fake link", "hinglish": "Nakli link", "hi": "नकली लिंक",
             "kn": "ನಕಲಿ ಲಿಂಕ್", "ta": "போலி இணைப்பு", "te": "నకిలీ లింక్"},
    "risky": {"en": "Risky link", "hinglish": "Khatre wala link", "hi": "खतरनाक लिंक",
              "kn": "ಅಪಾಯಕಾರಿ ಲಿಂಕ್", "ta": "ஆபத்தான இணைப்பு", "te": "ప్రమాదకరమైన లింక్"},
    "unknown": {"en": "Unknown website", "hinglish": "Anjaan website", "hi": "अनजान वेबसाइट",
                "kn": "ಅಪರಿಚಿತ ವೆಬ್‌ಸೈಟ್", "ta": "தெரியாத இணையதளம்", "te": "తెలియని వెబ్‌సైట్"},
}

REASONS = {
    "official": {
        "en": "This is {brand}'s real website.",
        "hinglish": "Ye {brand} ki asli website hai.",
        "hi": "यह {brand} की असली वेबसाइट है।",
        "kn": "ಇದು {brand} ನ ನಿಜವಾದ ವೆಬ್‌ಸೈಟ್.",
        "ta": "இது {brand}-இன் உண்மையான இணையதளம்.",
        "te": "ఇది {brand} అసలైన వెబ్‌సైట్.",
    },
    "government": {
        "en": "Government website (.gov.in).",
        "hinglish": "Sarkari website (.gov.in).",
        "hi": "सरकारी वेबसाइट (.gov.in)।",
        "kn": "ಸರ್ಕಾರಿ ವೆಬ್‌ಸೈಟ್ (.gov.in).",
        "ta": "அரசு இணையதளம் (.gov.in).",
        "te": "ప్రభుత్వ వెబ్‌సైట్ (.gov.in).",
    },
    "real_bank": {
        "en": "A real Indian bank website (.bank.in).",
        "hinglish": "Asli Indian bank ki website (.bank.in).",
        "hi": "असली भारतीय बैंक की वेबसाइट (.bank.in)।",
        "kn": "ನಿಜವಾದ ಭಾರತೀಯ ಬ್ಯಾಂಕ್ ವೆಬ್‌ಸೈಟ್ (.bank.in).",
        "ta": "உண்மையான இந்திய வங்கி இணையதளம் (.bank.in).",
        "te": "అసలైన భారతీయ బ్యాంక్ వెబ్‌సైట్ (.bank.in).",
    },
    "known": {
        "en": "A well known website ({site}).",
        "hinglish": "Jaani-maani website hai ({site}).",
        "hi": "जानी-मानी वेबसाइट ({site})।",
        "kn": "ಪರಿಚಿತ ವೆಬ್‌ಸೈಟ್ ({site}).",
        "ta": "பிரபலமான இணையதளம் ({site}).",
        "te": "పేరున్న వెబ్‌సైట్ ({site}).",
    },
    "brand_misuse": {
        "en": "Uses the name {brand}, but the site is {site}. {brand}'s real website is {real}.",
        "hinglish": "Isme {brand} ka naam hai, par website {site} hai. {brand} ki asli website {real} hai.",
        "hi": "इसमें {brand} का नाम है, पर वेबसाइट {site} है। {brand} की असली वेबसाइट {real} है।",
        "kn": "ಇದರಲ್ಲಿ {brand} ಹೆಸರಿದೆ, ಆದರೆ ವೆಬ್‌ಸೈಟ್ {site}. {brand} ನ ನಿಜವಾದ ವೆಬ್‌ಸೈಟ್ {real}.",
        "ta": "இதில் {brand} பெயர் உள்ளது, ஆனால் இணையதளம் {site}. {brand}-இன் உண்மையான இணையதளம் {real}.",
        "te": "ఇందులో {brand} పేరు ఉంది, కానీ వెబ్‌సైట్ {site}. {brand} అసలైన వెబ్‌సైట్ {real}.",
    },
    "lookalike": {
        "en": "'{word}' is spelled to look like {brand}. The real website is {real}.",
        "hinglish": "'{word}' ko {brand} jaisa dikhane ke liye likha hai. Asli website {real} hai.",
        "hi": "'{word}' को {brand} जैसा दिखाने के लिए लिखा गया है। असली वेबसाइट {real} है।",
        "kn": "'{word}' ಅನ್ನು {brand} ತರಹ ಕಾಣುವಂತೆ ಬರೆಯಲಾಗಿದೆ. ನಿಜವಾದ ವೆಬ್‌ಸೈಟ್ {real}.",
        "ta": "'{word}' என்பது {brand} போல தெரிய எழுதப்பட்டுள்ளது. உண்மையான இணையதளம் {real}.",
        "te": "'{word}' ను {brand} లా కనిపించేలా రాశారు. అసలైన వెబ్‌సైట్ {real}.",
    },
    "bank_domain": {
        "en": "Tip: Indian banks now use web addresses ending in .bank.in (RBI rule, 2025).",
        "hinglish": "Tip: Indian banks ab .bank.in wale web address use karte hain (RBI ka niyam, 2025).",
        "hi": "ध्यान दें: भारतीय बैंक अब .bank.in वाले वेब पते इस्तेमाल करते हैं (RBI नियम, 2025)।",
        "kn": "ಗಮನಿಸಿ: ಭಾರತೀಯ ಬ್ಯಾಂಕ್‌ಗಳು ಈಗ .bank.in ನಲ್ಲಿ ಕೊನೆಯಾಗುವ ವೆಬ್ ವಿಳಾಸ ಬಳಸುತ್ತವೆ (RBI ನಿಯಮ, 2025).",
        "ta": "குறிப்பு: இந்திய வங்கிகள் இப்போது .bank.in என முடியும் இணைய முகவரிகளைப் பயன்படுத்துகின்றன (RBI விதி, 2025).",
        "te": "గమనిక: భారతీయ బ్యాంకులు ఇప్పుడు .bank.in తో ముగిసే వెబ్ చిరునామాలు వాడుతున్నాయి (RBI నియమం, 2025).",
    },
    "ip_address": {
        "en": "Uses numbers instead of a name. Real companies don't do this.",
        "hinglish": "Naam ki jagah number hai. Asli companies aisa nahi karti.",
        "hi": "नाम की जगह नंबर है। असली कंपनियाँ ऐसा नहीं करतीं।",
        "kn": "ಹೆಸರಿನ ಬದಲು ಸಂಖ್ಯೆಗಳಿವೆ. ನಿಜವಾದ ಕಂಪನಿಗಳು ಹೀಗೆ ಮಾಡುವುದಿಲ್ಲ.",
        "ta": "பெயருக்குப் பதில் எண்கள் உள்ளன. உண்மையான நிறுவனங்கள் இப்படிச் செய்யாது.",
        "te": "పేరుకు బదులు అంకెలు ఉన్నాయి. అసలైన కంపెనీలు ఇలా చేయవు.",
    },
    "punycode": {
        "en": "Uses look-alike letters from another alphabet to copy a real name.",
        "hinglish": "Asli naam copy karne ke liye dusri lipi ke milte-julte akshar use kiye hain.",
        "hi": "असली नाम की नकल के लिए दूसरी लिपि के मिलते-जुलते अक्षर इस्तेमाल किए हैं।",
        "kn": "ನಿಜವಾದ ಹೆಸರನ್ನು ನಕಲಿಸಲು ಬೇರೆ ಲಿಪಿಯ ಒಂದೇ ತರಹ ಕಾಣುವ ಅಕ್ಷರಗಳನ್ನು ಬಳಸಿದೆ.",
        "ta": "உண்மையான பெயரைப் போல காட்ட வேறு எழுத்துமுறையின் ஒத்த எழுத்துகளைப் பயன்படுத்துகிறது.",
        "te": "అసలు పేరును కాపీ చేయడానికి వేరే లిపిలోని ఒకేలా కనిపించే అక్షరాలు వాడారు.",
    },
    "short_link": {
        "en": "Short link. It hides the real website.",
        "hinglish": "Short link hai. Asli website chhupa deta hai.",
        "hi": "छोटा लिंक है। असली वेबसाइट छिपा देता है।",
        "kn": "ಚಿಕ್ಕ ಲಿಂಕ್. ನಿಜವಾದ ವೆಬ್‌ಸೈಟ್ ಅನ್ನು ಮರೆಮಾಡುತ್ತದೆ.",
        "ta": "சுருக்கப்பட்ட இணைப்பு. உண்மையான இணையதளத்தை மறைக்கிறது.",
        "te": "చిన్న లింక్. అసలు వెబ్‌సైట్‌ను దాచిపెడుతుంది.",
    },
    "apk_file": {
        "en": "Downloads an app file (.apk). Install apps only from the Play Store.",
        "hinglish": "Ye app file (.apk) download karta hai. App sirf Play Store se install karo.",
        "hi": "यह ऐप फ़ाइल (.apk) डाउनलोड करता है। ऐप सिर्फ Play Store से इंस्टॉल करें।",
        "kn": "ಇದು ಆ್ಯಪ್ ಫೈಲ್ (.apk) ಡೌನ್‌ಲೋಡ್ ಮಾಡುತ್ತದೆ. ಆ್ಯಪ್‌ಗಳನ್ನು Play Store ನಿಂದ ಮಾತ್ರ ಹಾಕಿ.",
        "ta": "இது ஆப் கோப்பை (.apk) பதிவிறக்குகிறது. ஆப்களை Play Store-இல் மட்டும் நிறுவுங்கள்.",
        "te": "ఇది యాప్ ఫైల్ (.apk) డౌన్‌లోడ్ చేస్తుంది. యాప్‌లను Play Store నుండే ఇన్‌స్టాల్ చేయండి.",
    },
    "chat_link": {
        "en": "Opens a chat or group with unknown people on WhatsApp or Telegram.",
        "hinglish": "WhatsApp ya Telegram par anjaan logon ke saath chat ya group kholta hai.",
        "hi": "WhatsApp या Telegram पर अनजान लोगों के साथ चैट या ग्रुप खोलता है।",
        "kn": "WhatsApp ಅಥವಾ Telegram ನಲ್ಲಿ ಅಪರಿಚಿತರ ಜೊತೆ ಚಾಟ್ ಅಥವಾ ಗ್ರೂಪ್ ತೆರೆಯುತ್ತದೆ.",
        "ta": "WhatsApp அல்லது Telegram-இல் தெரியாதவர்களுடன் சாட் அல்லது குழுவைத் திறக்கிறது.",
        "te": "WhatsApp లేదా Telegram లో తెలియని వ్యక్తులతో చాట్ లేదా గ్రూప్ తెరుస్తుంది.",
    },
    "cheap_ending": {
        "en": "Ends in {ending}, a cheap web address that scammers use a lot.",
        "hinglish": "{ending} par khatam hota hai, ye sasta address scammers bahut use karte hain.",
        "hi": "{ending} पर खत्म होता है, यह सस्ता पता ठग बहुत इस्तेमाल करते हैं।",
        "kn": "{ending} ನಲ್ಲಿ ಕೊನೆಯಾಗುತ್ತದೆ, ವಂಚಕರು ಹೆಚ್ಚು ಬಳಸುವ ಅಗ್ಗದ ವಿಳಾಸ.",
        "ta": "{ending} என முடிகிறது, மோசடிக்காரர்கள் அதிகம் பயன்படுத்தும் மலிவான முகவரி.",
        "te": "{ending} తో ముగుస్తుంది, మోసగాళ్లు ఎక్కువగా వాడే చౌక చిరునామా.",
    },
    "scam_words": {
        "en": "Unknown website with words like '{words}' that scam links use.",
        "hinglish": "Anjaan website, jisme '{words}' jaise shabd hain jo scam links me hote hain.",
        "hi": "अनजान वेबसाइट, जिसमें '{words}' जैसे शब्द हैं जो धोखे वाले लिंक में होते हैं।",
        "kn": "ವಂಚನೆ ಲಿಂಕ್‌ಗಳಲ್ಲಿ ಇರುವ '{words}' ತರಹದ ಪದಗಳಿರುವ ಅಪರಿಚಿತ ವೆಬ್‌ಸೈಟ್.",
        "ta": "மோசடி இணைப்புகளில் வரும் '{words}' போன்ற சொற்கள் உள்ள தெரியாத இணையதளம்.",
        "te": "మోసం లింక్‌లలో ఉండే '{words}' లాంటి పదాలు ఉన్న తెలియని వెబ్‌సైట్.",
    },
    # from app/reputation.py (asks the internet, only on the live server)
    "phish_list": {
        "en": "This link is on a public list of phishing websites ({source}).",
        "hinglish": "Ye link phishing websites ki public list mein hai ({source}).",
        "hi": "यह लिंक फ़िशिंग (धोखे वाली) वेबसाइटों की सार्वजनिक सूची में है ({source})।",
        "kn": "ಈ ಲಿಂಕ್ ಫಿಶಿಂಗ್ (ವಂಚನೆ) ವೆಬ್‌ಸೈಟ್‌ಗಳ ಸಾರ್ವಜನಿಕ ಪಟ್ಟಿಯಲ್ಲಿದೆ ({source}).",
        "ta": "இந்த இணைப்பு ஃபிஷிங் (மோசடி) இணையதளங்களின் பொதுப் பட்டியலில் உள்ளது ({source}).",
        "te": "ఈ లింక్ ఫిషింగ్ (మోసం) వెబ్‌సైట్ల పబ్లిక్ జాబితాలో ఉంది ({source}).",
    },
    "new_site": {
        "en": "This website is only {days} day(s) old. Scam websites are often new.",
        "hinglish": "Ye website sirf {days} din purani hai. Scam websites aksar nayi hoti hain.",
        "hi": "यह वेबसाइट सिर्फ {days} दिन पुरानी है। धोखे वाली वेबसाइटें अक्सर नई होती हैं।",
        "kn": "ಈ ವೆಬ್‌ಸೈಟ್ ಕೇವಲ {days} ದಿನ ಹಳೆಯದು. ವಂಚನೆ ವೆಬ್‌ಸೈಟ್‌ಗಳು ಹೆಚ್ಚಾಗಿ ಹೊಸದಾಗಿರುತ್ತವೆ.",
        "ta": "இந்த இணையதளம் {days} நாட்கள் மட்டுமே பழையது. மோசடி இணையதளங்கள் பெரும்பாலும் புதியவை.",
        "te": "ఈ వెబ్‌సైట్ కేవలం {days} రోజుల పాతది. మోసం వెబ్‌సైట్లు తరచుగా కొత్తవి.",
    },
    "safe_browsing": {
        "en": "Google Safe Browsing lists this link as dangerous.",
        "hinglish": "Google Safe Browsing ke hisaab se ye link khatarnak hai.",
        "hi": "Google Safe Browsing के अनुसार यह लिंक खतरनाक है।",
        "kn": "Google Safe Browsing ಪ್ರಕಾರ ಈ ಲಿಂಕ್ ಅಪಾಯಕಾರಿ.",
        "ta": "Google Safe Browsing இந்த இணைப்பை ஆபத்தானது என்று குறிக்கிறது.",
        "te": "Google Safe Browsing ప్రకారం ఈ లింక్ ప్రమాదకరం.",
    },
    "unknown": {
        "en": "We don't know this website. Open it only if you trust the sender.",
        "hinglish": "Ye website hum nahi jaante. Bhejne wale par bharosa ho tabhi kholo.",
        "hi": "हम इस वेबसाइट को नहीं जानते। भेजने वाले पर भरोसा हो तभी खोलें।",
        "kn": "ಈ ವೆಬ್‌ಸೈಟ್ ನಮಗೆ ಗೊತ್ತಿಲ್ಲ. ಕಳುಹಿಸಿದವರ ಮೇಲೆ ನಂಬಿಕೆ ಇದ್ದರೆ ಮಾತ್ರ ತೆರೆಯಿರಿ.",
        "ta": "இந்த இணையதளம் எங்களுக்குத் தெரியாது. அனுப்பியவரை நம்பினால் மட்டும் திறக்கவும்.",
        "te": "ఈ వెబ్‌సైట్ మాకు తెలియదు. పంపినవారిని నమ్మితేనే తెరవండి.",
    },
    "sender_code": {
        "en": "We don't know this website, but the link has a company SMS code ({code}), like most real company SMS. Still check who sent it.",
        "hinglish": "Ye website hum nahi jaante, par link mein company ka SMS code ({code}) hai, jaise asli company SMS mein hota hai. Phir bhi sender check karo.",
        "hi": "हम इस वेबसाइट को नहीं जानते, पर लिंक में कंपनी का SMS कोड ({code}) है, जैसा असली कंपनी SMS में होता है। फिर भी भेजने वाले को जाँचें।",
        "kn": "ಈ ವೆಬ್‌ಸೈಟ್ ನಮಗೆ ಗೊತ್ತಿಲ್ಲ, ಆದರೆ ಲಿಂಕ್‌ನಲ್ಲಿ ಕಂಪನಿಯ SMS ಕೋಡ್ ({code}) ಇದೆ. ಆದರೂ ಕಳುಹಿಸಿದವರನ್ನು ಪರಿಶೀಲಿಸಿ.",
        "ta": "இந்த இணையதளம் எங்களுக்குத் தெரியாது, ஆனால் இணைப்பில் நிறுவனத்தின் SMS குறியீடு ({code}) உள்ளது. இருந்தாலும் அனுப்பியவரைச் சரிபார்க்கவும்.",
        "te": "ఈ వెబ్‌సైట్ మాకు తెలియదు, కానీ లింక్‌లో కంపెనీ SMS కోడ్ ({code}) ఉంది. అయినా పంపినవారిని తనిఖీ చేయండి.",
    },
}


def describe(link, lang):
    """One link -> what the frontend shows, in the user's language."""
    def pick(table):
        return table.get(lang) or table["en"]
    return {
        "url": link["url"],
        "host": link["host"],
        "status": link["status"],
        "label": pick(STATUS[link["status"]]),
        "reasons": [pick(REASONS[r]).format(**params) for r, params in link["reasons"]],
    }
