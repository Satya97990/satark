import glob
import os
import re
from pathlib import Path

import joblib

from app import reputation
from app.linkcheck import check_links
from app.redflags import TITLES, find_flags, rule_score
from app.textutils import detect_lang

# final score = 0.6 * model + 0.4 * rules
# weight and thresholds picked with 5-fold cross validation on the training set
# (experiments/combine_weights.py). Goal: catch most scams but keep false alarms
# on normal messages around 5%.
MODEL_WEIGHT = 0.6
SCAM_AT = 0.50        # cv false alarms ~1% at this level -> safe to say "scam"
SUSPICIOUS_AT = 0.40  # v1 default. cv: catches ~96% of scams, ~6% false alarms
                      # newer models save their own value (train.py --suspicious-at)
TYPE_MIN_CONF = 0.25  # below this we just say "scam" without a type


MODEL_DIR = Path(__file__).resolve().parent.parent / "model"


def latest_model_path(folder=MODEL_DIR):
    wanted = os.environ.get("MODEL_VERSION")
    if wanted:
        return os.path.join(folder, f"satark_{wanted}.joblib")
    files = glob.glob(os.path.join(folder, "satark_v*.joblib"))
    if not files:
        raise FileNotFoundError("no model found, run python train.py first")
    # v10 should come after v2
    return max(files, key=lambda f: int(re.search(r"_v(\d+)", f).group(1)))


class Satark:
    def __init__(self, path=None, online=False):
        # online=True: also ask the internet about links (phishing lists, website age).
        # The server uses it; train.py, evaluate.py and the tests stay offline.
        self.online = online
        self.path = path or latest_model_path()
        bundle = joblib.load(self.path)
        self.scam_model = bundle["scam"]
        self.type_model = bundle["type"]
        self.version = bundle["version"]
        self.suspicious_at = bundle.get("suspicious_at", SUSPICIOUS_AT)

    def predict(self, text, lang=None, extra_flags=None):
        lang = lang or detect_lang(text)

        p_model = float(self.scam_model.predict_proba([text])[0][1])
        links = check_links(text)
        if self.online:
            reputation.enrich(links)
        flags = find_flags(text, lang, links)
        for f in extra_flags or []:  # e.g. a QR code that "gives" money
            f["title"] = TITLES[f["id"]].get(lang, TITLES[f["id"]]["en"])
            flags.append(f)
        flags.sort(key=lambda f: -f["weight"])
        p_rules = rule_score(flags)
        score = MODEL_WEIGHT * p_model + (1 - MODEL_WEIGHT) * p_rules

        if score >= SCAM_AT:
            verdict = "scam"
        elif score >= self.suspicious_at:
            verdict = "suspicious"
        else:
            verdict = "safe"

        scam_type, type_conf = None, 0.0
        if verdict != "safe":
            probs = self.type_model.predict_proba([text])[0]
            best = probs.argmax()
            type_conf = float(probs[best])
            if type_conf >= TYPE_MIN_CONF:
                scam_type = str(self.type_model.classes_[best])

        return {
            "verdict": verdict,
            "score": round(score, 3),
            "model_score": round(p_model, 3),
            "rule_score": round(p_rules, 3),
            "scam_type": scam_type,
            "type_confidence": round(type_conf, 3),
            "flags": flags,
            "links": links,
            "lang": lang,
            "model_version": self.version,
        }
