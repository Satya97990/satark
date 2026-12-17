"""
Websites we know, used by the link check (app/linkcheck.py) and by normalize().

BRANDS: names that scammers copy -> (name shown to the user, real domains).
A domain counts as real if the link is the domain itself or a subdomain of it
(m.sbi.co.in is fine, sbi.co.in.kyc-help.top is not).

Banks: RBI asked all banks to move to the .bank.in domain by 31 Oct 2025
(circular RBI/2025-26/28), and only banks can register it. So any *.bank.in
link is treated as a real bank website.
"""
import re

BRANDS = {
    # banks and payments
    # .sbi is SBI's own top level domain (onlinesbi.sbi, yonobusiness.sbi ...)
    "sbi": ("SBI", ["sbi", "sbi.co.in", "sbi.bank.in", "sbicard.com"]),
    "yono": ("SBI YONO", ["sbi", "sbi.co.in"]),
    "hdfc": ("HDFC Bank", ["hdfcbank.com", "hdfc.bank.in"]),
    "icici": ("ICICI Bank", ["icicibank.com", "icici.bank.in"]),
    "axis": ("Axis Bank", ["axisbank.com", "axis.bank.in", "axisdirect.in"]),
    "kotak": ("Kotak Bank", ["kotak.com", "kotak.bank.in"]),
    "pnb": ("PNB", ["pnbindia.in", "pnb.bank.in", "pnbmetlife.com", "pnbhousing.com"]),
    "canara": ("Canara Bank", ["canarabank.com", "canarabank.bank.in"]),
    "bankofbaroda": ("Bank of Baroda", ["bankofbaroda.in", "bankofbaroda.bank.in"]),
    "indusind": ("IndusInd Bank", ["indusind.com", "indusind.bank.in", "indusbk.in"]),
    "paytm": ("Paytm", ["paytm.com", "paytm.in"]),
    "phonepe": ("PhonePe", ["phonepe.com"]),
    "gpay": ("Google Pay", ["pay.google.com"]),
    "npci": ("NPCI", ["npci.org.in"]),
    "rbi": ("RBI", ["rbi.org.in"]),
    "sebi": ("SEBI", ["sebi.gov.in"]),
    # shopping, food, travel
    "amazon": ("Amazon", ["amazon.in", "amazon.com", "amzn.in", "amzn.to"]),
    "amzn": ("Amazon", ["amazon.in", "amazon.com", "amzn.in", "amzn.to"]),
    "flipkart": ("Flipkart", ["flipkart.com", "fkrt.it", "fkrt.co"]),
    "myntra": ("Myntra", ["myntra.com"]),
    "meesho": ("Meesho", ["meesho.com"]),
    "swiggy": ("Swiggy", ["swiggy.com", "swig.gy"]),
    "zomato": ("Zomato", ["zomato.com", "zoma.to"]),
    "irctc": ("IRCTC", ["irctc.co.in"]),
    "tataneu": ("Tata Neu", ["tataneu.com", "tneu.in"]),
    "netmeds": ("Netmeds", ["netmeds.com", "nms.care"]),
    "shadowfax": ("Shadowfax", ["shadowfax.in", "sdfx.in"]),
    # couriers
    "indiapost": ("India Post", ["indiapost.gov.in"]),
    "bluedart": ("Blue Dart", ["bluedart.com"]),
    "dtdc": ("DTDC", ["dtdc.in", "dtdc.com"]),
    "delhivery": ("Delhivery", ["delhivery.com"]),
    "ekart": ("Ekart", ["ekartlogistics.com"]),
    "fedex": ("FedEx", ["fedex.com"]),
    "dhl": ("DHL", ["dhl.com", "dhl.co.in"]),
    # phone, power, government
    "jio": ("Jio", ["jio.com", "jiomart.com", "jiocinema.com"]),
    "airtel": ("Airtel", ["airtel.in", "airtel.com"]),
    "bsnl": ("BSNL", ["bsnl.co.in"]),
    "bescom": ("BESCOM", ["bescom.karnataka.gov.in", "bescom.co.in"]),
    "aadhaar": ("Aadhaar (UIDAI)", ["uidai.gov.in"]),
    "aadhar": ("Aadhaar (UIDAI)", ["uidai.gov.in"]),
    "uidai": ("UIDAI", ["uidai.gov.in"]),
    "incometax": ("Income Tax Dept.", ["incometax.gov.in"]),
    "epfo": ("EPFO", ["epfindia.gov.in"]),
    "parivahan": ("Parivahan", ["parivahan.gov.in"]),
    "cbi": ("CBI", ["cbi.gov.in"]),
    "echallan": ("Parivahan e-Challan", ["parivahan.gov.in"]),
    "fastag": ("FASTag", ["ihmcl.co.in", "npci.org.in"]),
    "kbc": ("KBC (Sony TV)", ["sonyliv.com"]),
    "whatsapp": ("WhatsApp", ["whatsapp.com", "wa.me"]),
    "youtube": ("YouTube", ["youtube.com", "youtu.be"]),
    "google": ("Google", ["google.com", "google.co.in"]),
}

BANK_BRANDS = {"sbi", "yono", "hdfc", "icici", "axis", "kotak", "pnb", "canara", "bankofbaroda", "indusind"}

# short brand names only count if a word in the domain starts with them
# (so "lic" does not match "public", "dhl" does not match "adhlok")
SHORT_BRANDS = {k for k in BRANDS if len(k) <= 4}

# other big sites that are fine to open (no brand check needed for these)
KNOWN_SITES = [
    "google.com", "google.co.in", "youtube.com", "youtu.be", "goo.gl", "g.co", "wikipedia.org",
    "github.com", "linkedin.com", "microsoft.com", "office.com", "live.com", "apple.com",
    "whatsapp.com", "instagram.com", "facebook.com", "x.com", "twitter.com", "zoom.us",
    "makemytrip.com", "redbus.in", "uber.com", "olacabs.com", "bigbasket.com", "blinkit.com",
    "practo.com", "hotstar.com", "jiocinema.com", "netflix.com", "sonyliv.com", "licindia.in",
    "cred.club", "nseindia.com", "bseindia.com",
    # link services that registered companies use in their SMS (Blue Dart, banks ...)
    "acl.cc", "klr.bz",
]

# endings anyone can register for almost nothing, very common in scam SMS
# (.xyz is left out on purpose, lots of normal projects use it)
# (.cc and .club were taken out on 17 Dec: real SMS from Blue Dart use acl.cc and CRED uses cred.club)
RISKY_ENDINGS = ("top", "live", "shop", "click", "online", "site", "icu", "vip", "buzz",
                 "link", "rest", "cfd", "sbs", "lol", "tk", "ml", "ga", "cf", "gq", "work")

SHORTENERS = ("bit.ly", "tinyurl.com", "cutt.ly", "is.gd", "rb.gy", "t.ly", "shorturl.at",
              "tiny.cc", "ow.ly", "rebrand.ly", "s.id")
CHAT_LINKS = ("wa.me", "chat.whatsapp.com", "t.me", "telegram.me")

# words that scam links use a lot (sbi-kyc-update, claim-reward-now ...)
SCAM_WORDS = ("kyc", "update", "verify", "verification", "reward", "rewards", "claim", "refund", "cashback",
              "bonus", "lucky", "prize", "gift", "free", "redeem", "unlock", "secure", "login", "blocked",
              "customs", "release", "redeliver", "reschedule", "challan", "penalty", "pay", "payment",
              "recharge", "loan", "offer", "win", "winner", "earn", "task", "support", "help", "care")

# second level endings where the name sits one level lower (abc.co.in, not co.in)
TWO_PART_ENDINGS = ("co.in", "gov.in", "nic.in", "ac.in", "edu.in", "res.in", "org.in", "net.in",
                    "bank.in", "fin.in", "firm.in", "gen.in", "ind.in", "co.uk", "com.au")
TRUSTED_ENDINGS = ("gov.in", "nic.in", "ac.in", "edu.in", "res.in", "bank.in")


def host_of(url):
    url = url.strip().lower()
    url = re.sub(r"^[a-z]+://", "", url)
    host = re.split(r"[/?#]", url, maxsplit=1)[0]
    host = host.split("@")[-1].split(":")[0]  # drop user@ and :port
    host = host.strip(".,;:!)('\"")
    if host.startswith("www."):
        host = host[4:]
    return host


def registered_domain(host):
    """sbi.co.in.kyc-help.top -> kyc-help.top (the part someone actually bought)"""
    parts = host.split(".")
    for end in TWO_PART_ENDINGS:
        if host == end or host.endswith("." + end):
            return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def matches(host, domain):
    return host == domain or host.endswith("." + domain)


def brand_site(host):
    """Returns the brand key if this host is one of the brand's real websites."""
    for key, (_, domains) in BRANDS.items():
        if any(matches(host, d) for d in domains):
            return key
    return None


def is_known(host):
    if brand_site(host):
        return True
    if any(matches(host, d) for d in KNOWN_SITES):
        return True
    return any(host == e or host.endswith("." + e) for e in TRUSTED_ENDINGS)
