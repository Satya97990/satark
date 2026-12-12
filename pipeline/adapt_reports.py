"""
Step 3 (the "Satark keeps up with new scams" loop).

1. pull the scams users reported in the app (/api/reports) or from a local file
2. Adaption translates every report into 6 Indian languages
3. Adaption Invent writes extra variants of each new scam pattern
4. everything is saved to data/adaption_reports.csv
5. retrain:  python train.py --extra data/adaption_*.csv --version v2

    python pipeline/adapt_reports.py --url https://your-app.onrender.com --token YOUR_ADMIN_TOKEN
    python pipeline/adapt_reports.py --file data/reports.jsonl
"""
import argparse
import json
import urllib.request

import pandas as pd

from common import INDIAN_LANGS, download_rows, get_client, rows_to_labelled, save_extra, upload_csv, wait
from train import LABELS


def load_reports(args):
    if args.url:
        url = args.url.rstrip("/") + "/api/reports?token=" + args.token
        text = urllib.request.urlopen(url, timeout=30).read().decode("utf-8")
    else:
        text = open(args.file, encoding="utf-8").read()
    rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["label"] = df["scam_type"].where(df["scam_type"].isin(LABELS), args.default_label)
    return df[["text", "label"]].drop_duplicates(subset="text")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", help="base url of the live app")
    ap.add_argument("--token", default="", help="ADMIN_TOKEN of the live app")
    ap.add_argument("--file", default="data/reports.jsonl")
    ap.add_argument("--default-label", default="bank_kyc",
                    help="label for reports where the user picked 'not sure' (check them by hand!)")
    ap.add_argument("--variants", type=int, default=20, help="invented variants per report")
    args = ap.parse_args()

    reports = load_reports(args)
    if reports.empty:
        print("no reports yet")
        return
    print(f"{len(reports)} reports")
    print(reports["label"].value_counts().to_string())

    client = get_client()

    # 1. translate every report into the indian languages
    dataset_id = upload_csv(client, reports, "satark_reports")
    res = client.datasets.translate(dataset_id, sample_rate=1.0, languages=INDIAN_LANGS)
    wait(client, res.dataset_id, "translation")
    translated = rows_to_labelled(download_rows(client, res.dataset_id, "satark_reports_translated"))

    # 2. new variants of each reported scam, so one report teaches the model a whole pattern
    invented = []
    for i, r in reports.reset_index(drop=True).iterrows():
        prompt = (f"Realistic variations of this scam message received in India (label: {r['label']}). "
                  f"Keep the same trick but change names, amounts, wording, and mix English/Hinglish/Hindi. "
                  f"Each prompt is one message, each completion is exactly: {r['label']}\n\n"
                  f"Original message:\n{r['text']}")
        inv = client.datasets.invent(name=f"satark_report_variants_{i}", rows=args.variants,
                                     training_type="instruction_dataset", dataset_prompt=prompt)
        wait(client, inv.id, "invent")
        df = rows_to_labelled(download_rows(client, inv.id, f"satark_report_variants_{i}"),
                              default_label=r["label"])
        invented.append(df)

    all_new = pd.concat([reports.assign(lang="")] + [translated] + invented, ignore_index=True)
    from app.textutils import detect_lang
    all_new["lang"] = all_new["text"].map(detect_lang)
    save_extra(all_new[["label", "lang", "text"]], "data/adaption_reports.csv")
    print("\nnow run:  python train.py --extra data/adaption_*.csv --version v2")


if __name__ == "__main__":
    main()
