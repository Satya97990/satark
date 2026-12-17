import re

from app.domains import host_of, is_known

# Text cleaning shared by train.py and the server.
# Numbers, links and phone numbers change in every scam message, so we replace
# them with fixed tokens. Otherwise the model just memorises the numbers.

# links with http/www, or bare names like sbi-kyc.live. The ending has to be lower case,
# so "Hi.In the morning" is not taken as a link. More endings added on 17 Dec
# (.live .shop .click ... were missed before, and real short links like fkrt.it, youtu.be)
# (?<!@): "pureit@aosmith.com" is an email address, not a link to aosmith.com
URL_RE = re.compile(r"((?i:https?://\S+|www\.\S+)|(?<!@)\b[\w-]+(?:\.[\w-]+)*\.(?:com|in|co|net|org|xyz|top|info|online|site|apk|me|ly|gov"
                    r"|live|shop|click|icu|vip|buzz|cc|link|club|rest|cfd|sbs|work|app|io|biz|store|tech|sbi|gy|it|to|be|gl|gle)\b(?:/\S*)?)")
PHONE_RE = re.compile(r"(?:\+?91[\s-]?)?\b[6-9][0-9X]{4}[\s-]?[0-9X]{5}\b", re.I)
TOLLFREE_RE = re.compile(r"\b1800[\s-]?[0-9X]{3}[\s-]?[0-9X]{3,4}\b", re.I)
MASKED_AC_RE = re.compile(r"\bX{2,}\d{3,4}\b", re.I)
UPI_RE = re.compile(r"\b[\w.\-]+@(?:ybl|okaxis|oksbi|okicici|okhdfcbank|paytm|upi|icici|axl|ibl|apl)\b", re.I)
MONEY_RE = re.compile(r"(₹|\brs\.?|\binr\b|rupees?|rupay|रुपये|रुपए|ರೂಪಾಯಿ|ரூபாய்|రూపాయలు)", re.I)
DIGITS_RE = re.compile(r"\d+")

SHORTENERS = ("bit.ly", "tinyurl", "t.me", "wa.me", "cutt.ly", "is.gd", "rb.gy")


def link_tokens(url):
    original = url
    url = url.lower()
    host = host_of(url)
    # real websites (amazon.in, irctc.co.in, *.gov.in ...) get their own token.
    # v1 had no normal messages with links, so it learned "any link = scam"
    if is_known(host) and ".apk" not in url:
        words = " officiallink "
    else:
        from app.linkcheck import check_link  # not at the top: linkcheck imports this file
        link = check_link(original)
        # company sms link with the sender code in it (nms.care/NTMED/...), nothing else wrong with it
        words = " smscode " if link["status"] == "unknown" and link.get("code") else " linktoken "
    if any(s in url for s in SHORTENERS):
        words += " shortlink "
    if ".apk" in url:
        words += " apkfile "
    # keep the domain words, they matter (sbi-kyc-update vs amazon)
    words += " " + re.sub(r"[.\-_]", " ", host) + " "
    return words


def normalize(text):
    text = str(text)
    text = URL_RE.sub(lambda m: link_tokens(m.group(0)), text)
    text = UPI_RE.sub(" upiid ", text)
    text = TOLLFREE_RE.sub(" tollfree ", text)
    text = PHONE_RE.sub(" phonenum ", text)
    text = MASKED_AC_RE.sub(" maskedac ", text)
    text = MONEY_RE.sub(" money ", text)
    text = re.sub(r"(?<=\d),(?=\d)", "", text)  # 25,000 -> 25000
    text = text.lower()
    text = DIGITS_RE.sub("0", text)
    # keep letters of any script (incl. hindi/kannada/tamil/telugu marks), drop punctuation
    text = re.sub(r"[^\w\s\u0900-\u0DFF%]", " ", text)
    text = re.sub(r"[\u0964\u0965]", " ", text)  # hindi full stop (danda)
    text = re.sub(r"\s+", " ", text).strip()
    return text


# ---- language detection (simple, based on script) ----

HINGLISH_WORDS = set("""
hai hain ho hoga hogi kar karo kare karna kijiye kiya mat nahi nahin aapka aapke aapki
aap tum tera mera meri mere bhai bhaiya didi yaar jaldi abhi turant paisa paise wapas
bhejo bhej bata batao dijiye liye ke ki ka se me mein pe par raha rahi gaya gayi jayega
jayegi naya kal aaj raat ghar ghante baje tak kab kaisa ji le de dunga aaya hun
""".split())


def detect_lang(text):
    counts = {"hi": 0, "bn": 0, "kn": 0, "ta": 0, "te": 0, "latin": 0}
    for ch in str(text):
        o = ord(ch)
        if 0x0900 <= o <= 0x097F:
            counts["hi"] += 1
        elif 0x0980 <= o <= 0x09FF:
            counts["bn"] += 1
        elif 0x0C80 <= o <= 0x0CFF:
            counts["kn"] += 1
        elif 0x0B80 <= o <= 0x0BFF:
            counts["ta"] += 1
        elif 0x0C00 <= o <= 0x0C7F:
            counts["te"] += 1
        elif ch.isascii() and ch.isalpha():
            counts["latin"] += 1

    best = max(counts, key=counts.get)
    if best != "latin" and counts[best] > 0:
        return best

    words = re.findall(r"[a-z]+", str(text).lower())
    if words:
        hits = sum(1 for w in words if w in HINGLISH_WORDS)
        if hits >= 2 and hits / len(words) > 0.12:
            return "hinglish"
    return "en"


LANG_NAMES = {
    "en": "English",
    "hinglish": "Hinglish (Hindi in Roman script)",
    "hi": "Hindi",
    "kn": "Kannada",
    "ta": "Tamil",
    "te": "Telugu",
    "bn": "Bengali",
}
