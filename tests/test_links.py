from fastapi.testclient import TestClient

import app.main as main
from app.linkcheck import check_link, check_links
from app.textutils import URL_RE

client = TestClient(main.app)


def status(url):
    return check_link(url)["status"]


def test_real_websites_are_official():
    for url in ["https://amzn.in/d/7hGk2Lp", "fkrt.it/abc", "https://www.onlinesbi.sbi", "irctc.co.in",
                "https://www.incometax.gov.in", "https://sbi.bank.in/login", "youtu.be/abc", "https://iisc.ac.in"]:
        assert status(url) == "official", url


def test_brand_name_on_other_site_is_fake():
    assert status("https://sbi-yono-update.live") == "fake"
    assert status("hdfcbank.kyc-verify.in") == "fake"  # real name in front, but the site is kyc-verify.in
    assert status("https://indiapost.gov.in.redeliver-now.top") == "fake"


def test_lookalike_spelling():
    assert check_link("http://amaz0n-luckydraw.in")["reasons"][0][0] == "lookalike"
    assert check_link("phonpe-cashback.in")["reasons"][0][0] == "lookalike"
    assert check_link("flipkrat-offers.in")["reasons"][0][0] == "lookalike"


def test_normal_words_are_not_lookalikes():
    # 'delivery' is one letter away from 'delhivery', 'tomato' from 'zomato'
    assert status("delivery-status.com") == "risky" or status("delivery-status.com") == "unknown"
    assert status("tomato-recipes.com") == "unknown"


def test_short_links_apk_and_chat_links_are_risky():
    assert status("https://bit.ly/abc") == "risky"
    assert status("https://t.me/earn_daily") == "risky"
    assert status("https://chat.whatsapp.com/Kx7Lq9") == "risky"
    assert check_link("https://loan-app.in/QuickCash.apk")["reasons"][0][0] == "apk_file"


def test_new_endings_are_seen_as_links():
    # .live / .shop / .click were not caught as links before 17 Dec
    for t in ["pay now: bescom-pay.live", "redeem at sbi-rewards.shop", "update kyc-update.click"]:
        assert URL_RE.search(t), t
    assert not URL_RE.search("Hi.In the morning I will call")


def test_link_positions_for_highlight():
    text = "Pay at https://sbi-kyc.live now."
    link = check_links(text)[0]
    a, b = link["span"]
    assert text[a:b] == "https://sbi-kyc.live"


def test_api_returns_link_check_in_user_language():
    r = client.post("/api/check", json={"text": "आपका SBI खाता बंद हो जाएगा। KYC अपडेट करें: https://sbi-kyc-hindi.site"})
    data = r.json()
    assert data["verdict"] != "safe"
    assert data["links"][0]["status"] == "fake"
    assert "SBI" in data["links"][0]["reasons"][0]
    assert data["links"][0]["label"] == "नकली लिंक"


def test_normal_message_with_real_link_is_safe():
    r = client.post("/api/check", json={"text": "Your Amazon order has been shipped. Track your package: https://amzn.in/d/7hGk2Lp"})
    assert r.json()["verdict"] == "safe"


def test_rate_limit(monkeypatch):
    monkeypatch.setattr(main, "CHECKS_PER_MIN", 2)
    main.hits.clear()
    codes = [client.post("/api/check", json={"text": "hello, reached home safely"}).status_code for _ in range(3)]
    main.hits.clear()
    assert codes == [200, 200, 429]


def test_real_company_sms_links():
    # found with real SMS screenshots on 17 Dec (Blue Dart, CRED, Netmeds, Shadowfax, IndusInd)
    for url in ["https://acl.cc/BLUDRT/abc", "https://link.cred.club/CREDIN/link/x", "https://nms.care/NTMED/x",
                "https://sdfx.in/SFXEXP/track", "https://indusbk.in/INDUSB/x"]:
        assert status(url) == "official", url
    # the ending is not checked for scam words, the name still is
    assert status("customer-care-help.in") == "risky"


def test_email_address_is_not_a_link():
    # "pureit@aosmith.com" was read as a link to aosmith.com (unknown site)
    assert check_links("please write to pureit@aosmith.com or call us") == []
    assert [l["status"] for l in check_links("visit www.csk.gov.in")] == ["official"]


def test_company_sms_code_in_link():
    from app.redflags import find_flags
    link = check_link("https://0kb.in/PWALLA/TrfF5h")
    assert link["status"] == "unknown" and link["code"] == "PWALLA"
    flags = find_flags("Kindly download your order invoice here:- https://0kb.in/PWALLA/TrfF5h")
    assert "unknown_link" not in [f["id"] for f in flags]
    # the code does not make a bad link look good
    assert status("https://sbi-kyc.top/SBIBNK/abc") == "fake"
    assert status("https://bit.ly/ABCDEF") == "risky"
