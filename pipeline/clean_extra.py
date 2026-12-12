"""
Clean the Adaption data before training v2.

Why: v2 trained on raw Invent data got a little worse (95% caught / 8% false alarms
vs 97% / 5% for v1). Two problems: some generated labels look wrong, and 87% of
the rows were English. This script:
  1. drops rows where the label clearly fights the v1 model
     (labelled scam but v1 is sure it is safe, or the other way round)
  2. keeps every Indian language row but caps the English rows
  3. removes anything that is also in the dev or test set

    python pipeline/clean_extra.py
    python pipeline/clean_extra.py --files data/adaption_invented.csv data/adaption_translated.csv --max-en 400
"""
import argparse
import glob

import joblib
import pandas as pd

from common import ROOT


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--files", nargs="*", default=None)
    ap.add_argument("--max-en", type=int, default=500, help="max English rows to keep")
    ap.add_argument("--sure", type=float, default=0.85, help="how sure v1 must be to drop a row")
    ap.add_argument("--out", default="data/adaption_clean.csv")
    args = ap.parse_args()

    files = args.files or sorted(f for f in glob.glob(str(ROOT / "data" / "adaption_*.csv"))
                                 if not f.endswith("adaption_clean.csv"))
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True).drop_duplicates(subset="text")
    print(f"{len(df)} rows from {len(files)} files")

    held_out = set(pd.read_csv(ROOT / "data" / "test_messages.csv")["text"]) | \
        set(pd.read_csv(ROOT / "data" / "dev_messages.csv")["text"])
    df = df[~df["text"].isin(held_out)]

    v1 = joblib.load(ROOT / "model" / "satark_v1.joblib")
    p_scam = v1["scam"].predict_proba(df["text"])[:, 1]
    is_scam = (df["label"] != "safe").values
    fights = (is_scam & (p_scam < 1 - args.sure)) | (~is_scam & (p_scam > args.sure))
    print(f"dropped {fights.sum()} rows where the label clearly disagrees with v1")
    df = df[~fights]

    en = df[df["lang"] == "en"]
    other = df[df["lang"] != "en"]
    if len(en) > args.max_en:
        en = en.sample(args.max_en, random_state=42)
    df = pd.concat([en, other], ignore_index=True)

    df.to_csv(ROOT / args.out, index=False)
    print(f"saved {len(df)} rows -> {args.out}")
    print(df["lang"].value_counts().to_string())
    print(df["label"].value_counts().to_string())


if __name__ == "__main__":
    main()
