from fastapi.testclient import TestClient

from app.main import app
from app.model import Satark
from app.redflags import find_flags
from app.textutils import detect_lang, normalize

client = TestClient(app)
sat = Satark()


def test_normalize_hides_numbers_and_links():
    out = normalize("Call 9876543210 or open http://sbi-kyc.in/update now, pay Rs 5,000")
    assert "phonenum" in out
    assert "linktoken" in out and "sbi kyc in" in out
    assert "money" in out and "5000" not in out


def test_detect_lang():
    assert detect_lang("आपका खाता बंद हो जाएगा") == "hi"
    assert detect_lang("ನಿಮ್ಮ ಖಾತೆ ಬ್ಲಾಕ್ ಆಗಿದೆ") == "kn"
    assert detect_lang("உங்கள் கணக்கு முடக்கப்பட்டது") == "ta"
    assert detect_lang("మీ ఖాతా బ్లాక్ అయింది") == "te"
    assert detect_lang("Bhai paise bhej do jaldi, kal wapas kar dunga") == "hinglish"
    assert detect_lang("Your parcel is out for delivery") == "en"


def test_rules_otp_request_vs_warning():
    asks = [f["id"] for f in find_flags("Share the OTP sent to your number to unblock your card")]
    warns = [f["id"] for f in find_flags("123456 is your OTP. Do not share it with anyone.")]
    assert "asks_secret" in asks
    assert "asks_secret" not in warns


def test_model_clear_cases():
    scam = sat.predict("Your SBI account will be blocked today. Update KYC now: http://sbi-kyc-update.in and share OTP")
    safe = sat.predict("Mom, reached the hostel. Will call after dinner.")
    assert scam["verdict"] in ("scam", "suspicious")
    assert safe["verdict"] == "safe"


def test_api_check():
    r = client.post("/api/check", json={"text": "Congratulations! You won 25 lakh in KBC lucky draw. Pay Rs 5,000 processing fee to claim."})
    assert r.status_code == 200
    data = r.json()
    assert data["verdict"] != "safe"
    assert data["steps"], "scam answers must include the what-to-do steps"
    assert any("1930" in s["text"] for s in data["steps"])


def test_api_rejects_empty():
    assert client.post("/api/check", json={"text": "   "}).status_code == 400


def test_report_needs_consent():
    r = client.post("/api/report", json={"text": "some scam message here", "consent": False})
    assert r.status_code == 400
