"""
Step 1: translate our labelled messages into Indian languages with Adaption.

Each label is translated as its own small dataset, so the labels stay correct.
Result: data/adaption_translated.csv (label, lang, text)

    python pipeline/translate_seed.py --estimate     # just show the credit cost
    python pipeline/translate_seed.py --rate 0.5
"""
import argparse

import pandas as pd

from common import INDIAN_LANGS, ROOT, estimate_translation, get_client, save_extra, translate_by_label


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rate", type=float, default=0.5, help="share of rows translated into each language")
    ap.add_argument("--langs", nargs="*", default=INDIAN_LANGS)
    ap.add_argument("--estimate", action="store_true")
    args = ap.parse_args()

    client = get_client()
    seed = pd.read_csv(ROOT / "data" / "seed_messages.csv")
    # translating the english + hinglish rows gives the most new data
    src = seed[seed["lang"].isin(["en", "hinglish"])]
    print(f"{len(src)} source rows, {len(args.langs)} languages, rate {args.rate}")

    if args.estimate:
        estimate_translation(client, src, "satark_seed", args.langs, args.rate)
        return

    df = translate_by_label(client, src, "satark_seed", args.langs, args.rate)
    save_extra(df, "data/adaption_translated.csv")


if __name__ == "__main__":
    main()
