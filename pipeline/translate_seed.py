"""
Step 1: grow the training data into more Indian languages with Adaption.

Uploads data/seed_messages.csv to Adaption, translates a share of the rows
into Hindi, Kannada, Tamil, Telugu, Marathi and Bengali, and saves the result
to data/adaption_translated.csv (label, lang, text).

    python pipeline/translate_seed.py --estimate     # just show the credit cost
    python pipeline/translate_seed.py --rate 0.5
"""
import argparse

import pandas as pd

from common import INDIAN_LANGS, ROOT, download_rows, get_client, rows_to_labelled, save_extra, upload_csv, wait


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rate", type=float, default=0.5, help="share of rows translated into each language")
    ap.add_argument("--langs", nargs="*", default=INDIAN_LANGS)
    ap.add_argument("--estimate", action="store_true")
    args = ap.parse_args()

    client = get_client()
    seed = pd.read_csv(ROOT / "data" / "seed_messages.csv")
    # translating english + hinglish rows gives the most new data
    src = seed[seed["lang"].isin(["en", "hinglish"])]
    dataset_id = upload_csv(client, src, "satark_seed")

    res = client.datasets.translate(dataset_id, sample_rate=args.rate, languages=args.langs,
                                    estimate=args.estimate)
    print(f"estimated credits: {res.estimated_credits_consumed}")
    if args.estimate:
        return

    wait(client, res.dataset_id, "translation")
    rows = download_rows(client, res.dataset_id, "satark_translated")
    df = rows_to_labelled(rows)
    # the expanded dataset also carries the original rows, keep only new languages
    df = df[~df["text"].isin(seed["text"])]
    save_extra(df, "data/adaption_translated.csv")


if __name__ == "__main__":
    main()
