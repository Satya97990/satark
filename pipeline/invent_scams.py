"""
Step 2: generate brand new labelled messages with Adaption Invent.

Invent creates a dataset from a plain description (no seed rows needed).
We ask for prompt = one message, completion = one of our labels, then keep
only rows with a valid label. Some rows get translated into Indian languages.

    python pipeline/invent_scams.py --estimate
    python pipeline/invent_scams.py --rows 1500
    python pipeline/invent_scams.py --domains        # list valid domain codes if invent asks for them
"""
import argparse

from common import INDIAN_LANGS, download_rows, get_client, rows_to_labelled, save_extra, wait

LABEL_HELP = """
digital_arrest = fake police / CBI / customs / TRAI threatening arrest or SIM block
bank_kyc = fake bank, KYC, PAN, card block, reward points, asks OTP/PIN/CVV
parcel_courier = fake courier / India Post / customs fee for a parcel
job_task = fake part-time job, like/review tasks, registration fee for a job
investment = stock tips groups, crypto, guaranteed returns, fake trading apps
bill_payment = fake electricity/gas/water cut, fake e-challan, FASTag KYC
upi_refund = 'sent money by mistake', enter UPI PIN or scan QR to receive money
lottery_prize = KBC lottery, lucky draw, prize that needs a fee
loan_offer = instant loan with upfront fee, loan apps asking contacts access
impersonation = 'new number' family/friend/boss asking money or gift cards
safe = normal messages that look similar: real OTPs, bank debit/credit alerts,
       delivery updates, real bills with official payment options, chats with family
"""

PROMPT = f"""SMS and WhatsApp messages that people in India receive, for training a scam detector.
Each prompt is ONE message exactly as a person would receive it (English, Hinglish or Hindi,
with realistic amounts in rupees, bank names, short links and urgency where scammers use them).
Each completion is ONLY the label, one of:
{LABEL_HELP}
About 35% of rows should be 'safe' messages that look similar to scams but are genuine,
so the detector learns not to raise false alarms. Do not use real phone numbers;
write numbers like 98XXXXXX21."""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=int, default=1500)
    ap.add_argument("--translate-rate", type=float, default=0.15)
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--domains", action="store_true", help="print the domain codes invent accepts")
    ap.add_argument("--domain", nargs="*", default=None, help="domain codes to use if the prompt can't be mapped")
    args = ap.parse_args()

    client = get_client()

    if args.domains:
        for d in client.datasets.invent_domains().domains:
            print(d.code, "-", d.title)
            for sub in d.subdomains:
                print("    ", f"{d.code}.{sub.code}", "-", sub.title)
        return

    kwargs = dict(
        name="satark_invented",
        training_type="instruction_dataset",
        rows=args.rows,
        dataset_prompt=PROMPT,
        translate={"languages": INDIAN_LANGS, "sample_rate": args.translate_rate},
        estimate=args.estimate,
    )
    if args.domain:
        kwargs["domains"] = args.domain

    res = client.datasets.invent(**kwargs)
    print("invent response:", res.model_dump(exclude_none=True))
    if args.estimate:
        return

    wait(client, res.id, "invent")
    rows = download_rows(client, res.id, "satark_invented")
    df = rows_to_labelled(rows)
    save_extra(df, "data/adaption_invented.csv")


if __name__ == "__main__":
    main()
