"""Tests for version 1.3: QR check, link reputation, voice notes, feedback, trends, WhatsApp bot."""
import hashlib
import hmac
import io
import json
import shutil
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from fastapi.testclient import TestClient

import app.main as main
from app import asr, db, qrcheck, reputation, whatsapp
from app.linkcheck import check_links

client = TestClient(main.app)

UPI_REFUND = "upi://pay?pa=refund.desk@notarealbank&pn=Prize%20Desk&am=4999&cu=INR"


# ---------- QR codes ----------

def test_upi_qr_is_explained():
    items, flags = qrcheck.analyze([UPI_REFUND], "Scan this QR code to receive your prize money", "en")
    assert items[0]["kind"] == "upi"
    assert items[0]["upi_id"] == "refund.desk@notarealbank"
    assert items[0]["amount"] == "4,999"
    assert "PAYING" in items[0]["text"]
    assert [f["id"] for f in flags] == ["qr_receive"]
    assert flags[0]["spans"], "the 'receive' words should be highlighted"


def test_shop_qr_without_receive_words_is_not_flagged():
    items, flags = qrcheck.analyze(["upi://pay?pa=ravistores@okaxis&pn=Ravi%20Stores"], "Pay at the counter", "en")
    assert items[0]["payee"] == "Ravi Stores"
    assert flags == []


def test_qr_text_in_hindi():
    items, _ = qrcheck.analyze([UPI_REFUND], "", "hi")
    assert "QR" in items[0]["text"] and "₹4,999" in items[0]["text"]


def test_api_check_with_upi_qr():
    r = client.post("/api/check", json={"text": "Congratulations! Scan this QR and enter your UPI PIN to receive Rs 4,999 cashback.",
                                        "qr": [UPI_REFUND], "source": "screenshot"})
    assert r.status_code == 200
    d = r.json()
    assert d["verdict"] == "scam"
    assert d["qr"][0]["kind"] == "upi" and d["qr_title"]
    assert any("QR" in f["title"] for f in d["flags"])
    assert d["type_name_en"]


def test_api_check_qr_link_goes_through_link_check():
    r = client.post("/api/check", json={"text": "", "qr": ["http://sbi-kyc-update.xyz/login"]})
    assert r.status_code == 200
    d = r.json()
    assert "[QR] http://sbi-kyc-update.xyz/login" in d["text"]
    assert d["links"] and d["links"][0]["status"] == "fake"


def test_api_check_needs_text_or_qr():
    assert client.post("/api/check", json={"text": " ", "qr": []}).status_code == 400


# ---------- link reputation ----------

def test_parse_feed_and_on_list(monkeypatch):
    feed = "# comment\nhttps://bad-sbi-login.top/verify\nhttp://docs.google.com/forms/d/e/abc/viewform\n0.0.0.0 evil-kyc.icu\n"
    hosts, urls = reputation.parse_feed(feed, "TestList")
    assert "bad-sbi-login.top" in hosts and "evil-kyc.icu" in hosts
    assert "docs.google.com" not in hosts, "one bad google form must not mark all of google docs"
    monkeypatch.setattr(reputation, "_hosts", hosts)
    monkeypatch.setattr(reputation, "_urls", urls)
    assert reputation.on_list("https://login.bad-sbi-login.top/x") == "TestList"
    assert reputation.on_list("https://docs.google.com/forms/d/e/abc/viewform") == "TestList"
    assert reputation.on_list("https://docs.google.com/forms/d/e/other/viewform") is None


def test_rdap_age():
    made = (datetime.now(timezone.utc) - timedelta(days=5)).strftime("%Y-%m-%dT%H:%M:%SZ")

    def handler(request):
        assert request.url.path == "/domain/brand-new-shop.xyz"
        return httpx.Response(200, json={"events": [{"eventAction": "registration", "eventDate": made}]})

    reputation._age_cache.pop("brand-new-shop.xyz", None)
    with httpx.Client(transport=httpx.MockTransport(handler)) as c:
        assert reputation.site_age_days("brand-new-shop.xyz", client=c) == 5


def test_enrich_marks_listed_and_new_sites(monkeypatch):
    monkeypatch.setenv("LINK_REPUTATION", "1")
    monkeypatch.setattr(reputation, "_hosts", {"evil-kyc.icu": "OpenPhish"})
    monkeypatch.setattr(reputation, "_urls", {})
    monkeypatch.setattr(reputation, "site_age_days", lambda d, client=None: 3 if d == "cheap-iphone-sale.in" else 4000)
    links = check_links("Update now: http://evil-kyc.icu/a and see https://cheap-iphone-sale.in and https://example-old-shop.com")
    reputation.enrich(links)
    by_host = {l["host"]: l for l in links}
    assert by_host["evil-kyc.icu"]["status"] == "fake"
    assert by_host["cheap-iphone-sale.in"]["status"] == "risky"
    assert any(r[0] == "new_site" for r in by_host["cheap-iphone-sale.in"]["reasons"])
    assert not any(r[0] == "new_site" for r in by_host["example-old-shop.com"]["reasons"])


# ---------- voice notes ----------

def test_transcribe_is_off_without_key():
    r = client.post("/api/transcribe", files={"file": ("a.ogg", b"x" * 2000, "audio/ogg")})
    assert r.status_code == 503
    assert client.get("/api/features").json()["voice_notes"] is False


def test_transcribe_with_groq(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    calls = []

    def handler(request):
        body = request.read()
        calls.append(body)
        # no language hint for "en", Whisper detects it
        assert b'name="language"' not in body
        return httpx.Response(200, json={"text": " Aapka bijli connection aaj raat kat jayega ", "language": "hindi"})

    real = asr.transcribe
    monkeypatch.setattr(asr, "transcribe", lambda data, filename, mime, lang:
                        real(data, filename, mime, lang, client=httpx.Client(transport=httpx.MockTransport(handler))))
    r = client.post("/api/transcribe", files={"file": ("note.opus", b"x" * 5000, "audio/ogg")}, data={"lang": "en"})
    assert r.status_code == 200
    assert r.json()["text"] == "Aapka bijli connection aaj raat kat jayega"
    assert calls


def test_transcribe_asks_again_in_hindi_when_urdu_comes_back(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    seen = []

    def handler(request):
        body = request.read()
        seen.append(b'name="language"' in body)
        if b'name="language"' in body:
            return httpx.Response(200, json={"text": "आपका खाता बंद हो जाएगा", "language": "hindi"})
        return httpx.Response(200, json={"text": "آپ کا کھاتہ", "language": "urdu"})

    with httpx.Client(transport=httpx.MockTransport(handler)) as c:
        assert asr.transcribe(b"x" * 5000, "a.wav", "audio/wav", "en", client=c) == "आपका खाता बंद हो जाएगा"
    assert seen == [False, True]


def test_transcribe_rejects_tiny_audio(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    r = client.post("/api/transcribe", files={"file": ("a.ogg", b"x" * 10, "audio/ogg")})
    assert r.status_code == 400


# ---------- was this right? + trends ----------

def test_feedback_keeps_text_only_with_consent(monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "secret-admin")
    no = {"correct": False, "verdict": "scam", "scam_type": "bank_kyc", "lang": "en", "label": "safe",
          "consent": False, "text": "Your HDFC credit card statement is ready, total due Rs 2,340."}
    assert client.post("/api/feedback", json=no).status_code == 200
    yes = {**no, "consent": True, "text": "Your ICICI statement for Nov is ready, amount due Rs 1,120 by 5 Dec."}
    assert client.post("/api/feedback", json=yes).status_code == 200
    assert client.post("/api/feedback", json={"correct": True, "verdict": "scam"}).status_code == 200

    assert client.get("/api/feedback/export").status_code == 403
    assert client.get("/api/feedback/export?token=wrong").status_code == 403
    rows = [json.loads(line) for line in client.get("/api/feedback/export?token=secret-admin").text.splitlines()]
    texts = [r["text"] for r in rows]
    assert yes["text"] in texts
    assert no["text"] not in texts

    ids = [r["id"] for r in rows]
    assert client.post("/api/feedback/reviewed?token=secret-admin", json={"ids": ids}).status_code == 200
    assert client.get("/api/feedback/export?token=secret-admin&unreviewed=true").text.strip() == ""


def test_reports_are_saved_and_exported(monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "secret-admin")
    msg = "Dear customer your electricity will be cut tonight, call the officer now"
    assert client.post("/api/report", json={"text": msg, "scam_type": "bill_payment", "consent": True}).status_code == 200
    rows = [json.loads(line) for line in client.get("/api/reports?token=secret-admin").text.splitlines()]
    assert any(r["text"] == msg and r["scam_type"] == "bill_payment" for r in rows)


def _add_check(when, verdict, scam_type, lang="en"):
    with db.engine().begin() as conn:
        conn.execute(db.checks.insert().values(created=when, channel="web", source="text", lang=lang,
                                               verdict=verdict, scam_type=scam_type))


def test_trends_this_week_vs_last_week():
    at = datetime(2030, 1, 20, 12, 0, tzinfo=timezone.utc)  # far away from the other tests' rows
    for d in (1, 2, 3):
        _add_check(at - timedelta(days=d), "scam", "digital_arrest", "hi")
    _add_check(at - timedelta(days=9), "scam", "digital_arrest")
    _add_check(at - timedelta(days=2), "suspicious", "bank_kyc")
    for d in (8, 10):
        _add_check(at - timedelta(days=d), "scam", "bank_kyc")
    _add_check(at - timedelta(days=1), "safe", None)

    tr = db.trends(7, at=at)
    rows = {r["type"]: r for r in tr["types"]}
    assert rows["digital_arrest"]["this_week"] == 3 and rows["digital_arrest"]["last_week"] == 1
    assert rows["bank_kyc"]["change"] == -1
    assert [r["type"] for r in tr["rising"]] == ["digital_arrest"]
    assert tr["checks_this_week"] == 5 and tr["flagged_this_week"] == 4
    assert tr["checks_last_week"] == 3 and tr["flagged_last_week"] == 3
    assert tr["by_lang"]["hi"] == 3
    assert len(tr["daily"]) == 14


def test_trends_api_has_names():
    client.post("/api/check", json={"text": "Your parcel is held at customs. Pay Rs 49 now at http://indiapost-redelivery.top to release it."})
    d = client.get("/api/trends?days=7").json()
    assert d["days"] == 7 and d["since"]
    assert all(r["name"] for r in d["types"])
    assert client.get("/trends").status_code == 200
    assert client.get("/api/trends?days=99").status_code == 422


def test_checks_log_never_keeps_the_message():
    secret = "Mera account number 1234567890 hai, OTP 445566 bhej raha hoon"
    client.post("/api/check", json={"text": secret})
    with db.engine().begin() as conn:
        for table in (db.checks,):
            for row in conn.execute(table.select()).mappings():
                assert secret not in " ".join(str(v) for v in row.values())


# ---------- WhatsApp bot ----------

class FakeApi:
    def __init__(self, media=b"", mime="image/png"):
        self.sent = []
        self.media_bytes, self.mime = media, mime

    def post(self, payload):
        self.sent.append(payload)
        return True

    def media(self, media_id, max_bytes):
        return self.media_bytes, self.mime


@pytest.fixture
def bot(monkeypatch):
    for k, v in {"WHATSAPP_TOKEN": "t", "WHATSAPP_PHONE_NUMBER_ID": "111", "WHATSAPP_VERIFY_TOKEN": "verify-me",
                 "WHATSAPP_APP_SECRET": "app-secret", "ADMIN_TOKEN": "secret-admin"}.items():
        monkeypatch.setenv(k, v)
    fake = FakeApi()
    monkeypatch.setattr(whatsapp, "api", fake)
    return fake


def _payload(msg):
    msg = {"from": "919800000001", "id": "wamid." + hashlib.md5(json.dumps(msg).encode()).hexdigest(), **msg}
    return {"entry": [{"changes": [{"value": {"metadata": {"phone_number_id": "111"}, "messages": [msg]}}]}]}


def _texts(fake):
    return [p["text"]["body"] for p in fake.sent if p.get("type") == "text"]


def _buttons(fake):
    return [p["interactive"]["action"]["buttons"] for p in fake.sent if p.get("type") == "interactive"]


def test_whatsapp_webhook_verify(bot):
    ok = client.get("/webhook/whatsapp", params={"hub.mode": "subscribe", "hub.verify_token": "verify-me", "hub.challenge": "12345"})
    assert ok.status_code == 200 and ok.text == "12345"
    bad = client.get("/webhook/whatsapp", params={"hub.mode": "subscribe", "hub.verify_token": "nope", "hub.challenge": "1"})
    assert bad.status_code == 403


def test_whatsapp_signature(bot):
    body = json.dumps({"entry": []}).encode()
    good = "sha256=" + hmac.new(b"app-secret", body, hashlib.sha256).hexdigest()
    assert whatsapp.signature_ok(body, good)
    assert not whatsapp.signature_ok(body, "sha256=" + "0" * 64)
    assert not whatsapp.signature_ok(body, "")
    assert client.post("/webhook/whatsapp", content=body, headers={"x-hub-signature-256": "sha256=bad"}).status_code == 403
    assert client.post("/webhook/whatsapp", content=body, headers={"x-hub-signature-256": good}).status_code == 200


def test_whatsapp_text_check_and_feedback_buttons(bot):
    whatsapp.process_payload(_payload({"type": "text", "text": {"body": "Your SBI YONO account is blocked. Update PAN now at http://sbi-yono-kyc.top or it will be closed today"}}), main.bot_check)
    result = _texts(bot)[-1]
    assert "SCAM" in result.upper()
    buttons = _buttons(bot)[-1]
    yes_id, no_id = buttons[0]["reply"]["id"], buttons[1]["reply"]["id"]
    assert yes_id.startswith("fb:y:") and no_id.startswith("fb:n:")
    assert all(len(b["reply"]["title"]) <= 20 for b in buttons)

    # No -> "it is not a scam" -> "yes, save it": the message is saved with consent
    cid = no_id.split(":")[2]
    for step in ("n", "o", "c"):
        whatsapp.process_payload(_payload({"type": "interactive", "interactive": {"type": "button_reply",
                                 "button_reply": {"id": f"fb:{step}:{cid}", "title": "x"}}}), main.bot_check)
    assert "Thank you" in _texts(bot)[-1]
    rows = [json.loads(line) for line in client.get("/api/feedback/export?token=secret-admin").text.splitlines()]
    assert any(r["channel"] == "whatsapp" and r["label"] == "safe" and "sbi-yono-kyc.top" in r["text"] for r in rows)


def test_whatsapp_button_from_someone_else_is_ignored(bot):
    whatsapp.process_payload(_payload({"type": "text", "text": {"body": "Congratulations you won 25 lakh KBC lottery, pay 5000 to claim"}}), main.bot_check)
    cid = _buttons(bot)[-1][0]["reply"]["id"].split(":")[2]
    other = _payload({"type": "interactive", "interactive": {"button_reply": {"id": f"fb:c:{cid}"}}})
    other["entry"][0]["changes"][0]["value"]["messages"][0]["from"] = "919800000002"
    whatsapp.process_payload(other, main.bot_check)
    assert cid in whatsapp._pending  # still waiting for the real sender


def test_whatsapp_hello_and_trends(bot):
    whatsapp.process_payload(_payload({"type": "text", "text": {"body": "hi"}}), main.bot_check)
    assert "Satark" in _texts(bot)[-1]
    whatsapp.process_payload(_payload({"type": "text", "text": {"body": "trends"}}), main.bot_check)
    assert _texts(bot)[-1]


def test_whatsapp_voice_note_without_groq(bot):
    whatsapp.process_payload(_payload({"type": "audio", "audio": {"id": "m1", "voice": True}}), main.bot_check)
    assert _texts(bot)[-1] == whatsapp.VOICE_OFF


def test_whatsapp_sticker_is_not_supported(bot):
    whatsapp.process_payload(_payload({"type": "sticker", "sticker": {"id": "s1"}}), main.bot_check)
    assert _texts(bot)[-1] == whatsapp.NOT_SUPPORTED


def test_whatsapp_same_message_twice_is_handled_once(bot):
    p = _payload({"type": "text", "text": {"body": "Your electricity will be cut tonight at 9:30, call officer 98XXXXXX21"}})
    whatsapp.process_payload(p, main.bot_check)
    n = len(bot.sent)
    whatsapp.process_payload(p, main.bot_check)
    assert len(bot.sent) == n


# ---------- screenshot read on the server (WhatsApp) ----------

def _screenshot_with_qr():
    qrcode = pytest.importorskip("qrcode")
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGB", (900, 1300), "white")
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 34)
    except OSError:
        font = ImageFont.load_default()
    lines = ["Congratulations! You got a cashback", "of Rs 4,999. Scan the QR code and", "enter your UPI PIN to receive it."]
    for i, line in enumerate(lines):
        d.text((40, 60 + i * 52), line, font=font, fill="black")
    q = qrcode.make(UPI_REFUND).convert("RGB").resize((420, 420))
    img.paste(q, (40, 280))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="tesseract is not installed")
def test_server_ocr_reads_text_and_qr():
    from app import server_ocr
    out = server_ocr.read_image(_screenshot_with_qr())
    assert "cashback" in out["text"].lower()
    assert out["qr"] == [UPI_REFUND]


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="tesseract is not installed")
def test_whatsapp_screenshot_with_qr(bot):
    bot.media_bytes = _screenshot_with_qr()
    whatsapp.process_payload(_payload({"type": "image", "image": {"id": "img1", "mime_type": "image/png"}}), main.bot_check)
    reply = _texts(bot)[-1]
    assert "SCAM" in reply.upper()
    assert "refund.desk@notarealbank" in reply
