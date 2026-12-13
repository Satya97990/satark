"""
Train the Satark models.

    python train.py                                   # data/seed_messages.csv -> model/satark_v1.joblib
    python train.py --extra data/adaption_rows.csv --version v2

Two small models, same features:
  1. scam model  - scam vs safe (gives the verdict)
  2. type model  - which kind of scam (only trained on scam rows)

Features = tf-idf on char n-grams + words. Char n-grams work for every script,
so one model handles English, Hinglish, Hindi, Kannada, Tamil and Telugu.
Runs on CPU in a few ms, no GPU needed.
"""
import argparse
import json
import time

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import FeatureUnion, Pipeline

from app.textutils import normalize

LABELS = [
    "safe", "digital_arrest", "bank_kyc", "parcel_courier", "job_task", "investment",
    "bill_payment", "upi_refund", "lottery_prize", "loan_offer", "impersonation",
]


def build_pipeline():
    features = FeatureUnion([
        ("char", TfidfVectorizer(preprocessor=normalize, analyzer="char_wb",
                                 ngram_range=(2, 5), sublinear_tf=True, min_df=1)),
        ("word", TfidfVectorizer(preprocessor=normalize, analyzer="word",
                                 token_pattern=r"(?u)\S+", ngram_range=(1, 2),
                                 sublinear_tf=True)),
    ])
    clf = LogisticRegression(max_iter=3000, class_weight="balanced")
    return Pipeline([("features", features), ("clf", clf)])


def load_data(paths):
    frames = []
    for p in paths:
        df = pd.read_csv(p)
        df = df[df["label"].isin(LABELS)].copy()
        df["source"] = p
        frames.append(df[["label", "lang", "text", "source"]])
    data = pd.concat(frames, ignore_index=True)
    data = data.drop_duplicates(subset="text")
    return data


def fit_with_cv(X, y, grid, scoring):
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    search = GridSearchCV(build_pipeline(), {"clf__C": grid}, scoring=scoring, cv=cv, n_jobs=-1)
    search.fit(X, y)
    return search


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/seed_messages.csv")
    ap.add_argument("--extra", nargs="*", default=[], help="more csv files (label,lang,text)")
    ap.add_argument("--version", default="v1")
    ap.add_argument("--suspicious-at", type=float, default=0.40,
                    help="score above this = suspicious (pick it with experiments/combine_weights.py)")
    args = ap.parse_args()

    data = load_data([args.data] + args.extra)
    print(f"training rows: {len(data)}  (scam {sum(data.label != 'safe')}, safe {sum(data.label == 'safe')})")

    t0 = time.time()
    is_scam = (data["label"] != "safe").astype(int)
    # C=3 is fixed on purpose: the 0.6 model / 0.4 rules mix in app/model.py was
    # tuned with C=3 (experiments/combine_weights.py). Bigger C gives over-confident
    # probabilities and more false alarms on normal messages.
    scam_search = fit_with_cv(data["text"], is_scam, [3], "f1")
    print(f"scam model: C={scam_search.best_params_['clf__C']}  cv F1={scam_search.best_score_:.3f}")

    scams = data[data["label"] != "safe"]
    type_search = fit_with_cv(scams["text"], scams["label"], [3, 10, 30, 100], "accuracy")
    print(f"type model: C={type_search.best_params_['clf__C']}  cv acc={type_search.best_score_:.3f}")
    print(f"done in {time.time() - t0:.1f}s")

    bundle = {
        "version": args.version,
        "scam": scam_search.best_estimator_,
        "type": type_search.best_estimator_,
        "suspicious_at": args.suspicious_at,
    }
    out = f"model/satark_{args.version}.joblib"
    joblib.dump(bundle, out, compress=3)

    info = {
        "version": args.version,
        "trained_at": time.strftime("%Y-%m-%d %H:%M"),
        "rows": int(len(data)),
        "rows_by_lang": data["lang"].value_counts().to_dict(),
        "files": [args.data] + args.extra,
        "suspicious_at": args.suspicious_at,
        "scam_model": {"C": scam_search.best_params_["clf__C"], "cv_f1": round(float(scam_search.best_score_), 4)},
        "type_model": {"C": type_search.best_params_["clf__C"], "cv_acc": round(float(type_search.best_score_), 4)},
    }
    with open(f"model/satark_{args.version}.json", "w") as f:
        json.dump(info, f, indent=2)
    print("saved", out)


if __name__ == "__main__":
    main()
