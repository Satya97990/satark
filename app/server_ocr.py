"""
Reading screenshots on the server. Only used by the WhatsApp bot: on the website the
screenshot is read on the phone (tesseract.js) and never uploaded.

Same engine as the web app (Tesseract), same clean-up of phone screen text
(a Python copy of cleanOcrText in static/app.js), plus QR codes with zxing-cpp.
"""
import io
import logging
import re
import threading

from PIL import Image, ImageDraw, ImageOps

log = logging.getLogger("satark.ocr")

# Tesseract's script detection -> languages to read with
SCRIPT_LANGS = {"Devanagari": ["hin", "eng"], "Kannada": ["kan", "eng"], "Tamil": ["tam", "eng"],
                "Telugu": ["tel", "eng"], "Latin": ["eng", "hin"]}
_one_at_a_time = threading.Semaphore(1)  # the free server has little memory

# keep in step with PHONE_UI in app/static/app.js
PHONE_UI = [
    r"sender can.?t accept replies|contact them directly|learn more$",
    r"tap to load preview|results? found|rcs for business|^unread\b|^sending with\b",
    r"\b(jio|airtel|vi|bsnl)\s*\W?\s*(text|rcs) ?message",
    r"^\W*(airtel|jio|vi|bsnl)\W*$",
    r"^\W*((mon|tues|wednes|thurs|fri|satur|sun)day|yesterday|today)\b[\s,]*(\d{1,2}\s+[a-z]{3,9}\.?)?[\s\d,]*\W*(\d{1,2}[:.]\d{2})?\s*$",
    r"^\W*\d{1,2}:\d{2}\b.{0,12}$",
    r"(?-i:\b[A-Z]{2}-[A-Z0-9]{5,6}(-[SPTG])?\b)",
    r"(?-i:^\W*[A-Z]{6,9}\W*$)",
    r"^\W*report suspected spam|your report helps to protect|detecting spam and unwanted|^\W*report as safe\b",
    r"this is an authentic notification from|^\W*(\w{1,2}\W+)?copy\s+\W?\d{4,8}\W*$",
    r"^\W*hold on!? you are being( redirected)?\W*$|^\W*redirected\W*$",
    r"unsubscribe to stop receiving messages|tap\s+her\S*\s+to\W*open\s+file|^\W*\d+(\.\d+)?\s*[km]b\W*$",
    r"why this looks like spam|similar messages that you received|identified as spam\.? google keeps|personal information private, safe and|^\W*secure\.\W*$",
    r"^\W*(\S{1,2}\s+){0,2}incoming call\W*$|^\W*send message\W*$",
]
PHONE_UI_RE = [re.compile(p, re.I) for p in PHONE_UI]
JUNK = re.compile(r"^(today|yesterday|message|forwarded|forwarded many times|text message|sms|online|typing\.*)$|^type a message", re.I)


def clean_ocr_text(raw):
    out = []
    for line in (raw or "").split("\n"):
        stripped = line.strip()
        if any(r.search(stripped) for r in PHONE_UI_RE):
            continue
        line = re.sub(r"\s+\d{1,2}[:.]\d{2}\s*(am|pm)?\s*[✓✔vV/]*\s*$", "", line, flags=re.I)
        line = re.sub(r"[|©®]", " ", line)
        line = re.sub(r"\s+", " ", line).strip()
        if not line or JUNK.search(line) or re.fullmatch(r"[\d\s:.%]+(am|pm)?", line, re.I) \
                or re.fullmatch(r"(?=\S*\d)[\w'’:.]{3,7}\s?(am|pm)", line, re.I):  # a bubble time read wrong
            continue
        if re.search(r"contact info|last seen", line, re.I) or re.fullmatch(r"\+?[\dxX\s-]{8,}", line):
            continue
        letters = [c for c in re.sub(r"[xX]", "", line) if c.isalpha()]
        if len(letters) < 3:
            continue
        out.append(line)
    return " ".join(out)


def _available():
    try:
        import pytesseract
        return set(pytesseract.get_languages(config=""))
    except Exception:
        return {"eng"}


_LANGS = None


def _langs_for(img):
    global _LANGS
    import pytesseract
    if _LANGS is None:
        _LANGS = _available()
    langs = ["eng", "hin"]
    if "osd" in _LANGS:
        try:
            osd = pytesseract.image_to_osd(img, output_type=pytesseract.Output.DICT, timeout=20)
            langs = SCRIPT_LANGS.get(osd.get("script"), langs)
        except Exception:
            pass  # too little text for script detection, keep english + hindi
    langs = [l for l in langs if l in _LANGS] or ["eng"]
    return "+".join(langs)


def find_qr(img):
    """QR codes in the image -> [(text, (left, top, right, bottom))]"""
    try:
        import zxingcpp
        found = []
        for r in zxingcpp.read_barcodes(img):
            if not r.text:
                continue
            pts = [r.position.top_left, r.position.top_right, r.position.bottom_right, r.position.bottom_left]
            xs, ys = [pt.x for pt in pts], [pt.y for pt in pts]
            found.append((r.text, (min(xs), min(ys), max(xs), max(ys))))
        return found[:5]
    except Exception as e:
        log.info("qr read failed: %s", e)
        return []


def decode_qr(img):
    return [text for text, _ in find_qr(img)]


def read_image(data):
    """bytes of a jpg/png -> {"text": cleaned text, "qr": [payloads], "langs": "eng+hin"}"""
    import pytesseract
    img = Image.open(io.BytesIO(data))
    img = ImageOps.exif_transpose(img).convert("RGB")
    found = find_qr(img)
    # tesseract reads the QR pattern as junk letters, so paint it white first
    if found:
        img = img.copy()
        draw = ImageDraw.Draw(img)
        for _, (x0, y0, x1, y1) in found:
            pad = int((x1 - x0) * 0.12) + 4
            draw.rectangle([x0 - pad, y0 - pad, x1 + pad, y1 + pad], fill="white")
    # WhatsApp makes images small. Tesseract reads much better when letters are ~30 px tall
    if img.width < 1000:
        scale = 1000 / img.width
        img = img.resize((1000, int(img.height * scale)), Image.LANCZOS)
    with _one_at_a_time:
        langs = _langs_for(img)
        raw = pytesseract.image_to_string(img, lang=langs, timeout=60)
    return {"text": clean_ocr_text(raw), "qr": [text for text, _ in found], "langs": langs}
