"""
Retrain Satark from the "Was this right?" answers and the reported scams.

Under every result people can tap "No" and, if they tick the box, share the message.
Those messages (and the scams people report) are the most useful new data we can get,
because they are exactly the messages where Satark was wrong. But nobody has checked them,
so nothing goes into training before a person reads it. Three steps:

1. pull   - download the new rows into a review file
     python pipeline/retrain_from_feedback.py pull --url https://satark-c3vi.onrender.com --token ADMIN_TOKEN

2. review - open data/feedback/review_<date>.csv in Excel or LibreOffice. For every row:
     - put 1 in "keep" if the label is right (fix "label" if not: safe, or one of the scam types in train.py)
     - cut out names, account numbers and phone numbers
     - leave "keep" empty for jokes, half messages and anything you are not sure about

3. apply  - train a new model with the kept rows, keep it only if it is not worse
     python pipeline/retrain_from_feedback.py apply data/feedback/review_<date>.csv --url ... --token ...

The new model is saved as model/satark_vN.joblib. The server loads the newest model when it starts,
so commit the new model files and push to put it live.
The review files and data/feedback_train.csv are NOT pushed to GitHub (see .gitignore):
people agreed to let Satark learn from their message, not to publish it.
"""
import argparse
import json
import re
import subprocess
import sys
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.model import Satark, latest_model_path  # noqa: E402
from app.textutils import detect_lang  # noqa: E402
from evaluate import rates  # noqa: E402
from train import LABELS  # noqa: E402

FEEDBACK_DIR = ROOT / "data" / "feedback"
TRAIN_FILE = "data/feedback_train.csv"
# the same test files we used for every model so far
TEST_FILES = ["data/test_messages.csv", "data/dev_messages.csv", "data/link_messages.csv",
              "data/real_sms.csv", "data/internet_scams.csv"]
COLUMNS = ["keep", "label", "lang", "text", "from", "id", "satark_said", "note"]


def get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read().decode("utf-8")


def jsonl(text):
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def mask_numbers(text):
    # account, card and phone numbers: keep the first 2 and last 2 digits (98XXXXXX21) like the rest of our data
    def hide(m):
        digits = re.sub(r"\D", "", m.group())
        return digits[:2] + "X" * (len(digits) - 4) + digits[-2:]
    return re.sub(r"(?<![\dX])(?:\d[ -]?){9,}\d(?![\dX])", hide, text)


def seen_texts():
    # texts already in an older review file or in the training file, so they don't come twice
    seen = set()
    for f in list(FEEDBACK_DIR.glob("review_*.csv")) + [ROOT / TRAIN_FILE]:
        if f.exists():
            seen.update(pd.read_csv(f, dtype=str).fillna("")["text"].str.strip())
    return seen


def pull(args):
    base = args.url.rstrip("/")
    feedback = jsonl(get(f"{base}/api/feedback/export?token={args.token}&unreviewed=true"))
    reports = jsonl(get(f"{base}/api/reports?token={args.token}"))
    seen = seen_texts()

    rows = []
    for r in feedback:
        # "it is a scam" + the type Satark guessed is a good first guess, but check it
        if r["label"] == "safe":
            guess = "safe"
        else:
            guess = r["scam_type"] if r["scam_type"] in LABELS else ""
        rows.append({"label": guess, "lang": r["lang"], "text": r["text"], "from": "feedback (" + r["channel"] + ")",
                     "id": r["id"], "satark_said": r["verdict"], "note": ""})
    for r in reports:
        rows.append({"label": r["scam_type"] if r["scam_type"] in LABELS else "", "lang": r["lang"], "text": r["text"],
                     "from": "report (" + r["channel"] + ")", "id": "", "satark_said": "", "note": r["note"]})

    df = pd.DataFrame(rows, columns=COLUMNS[1:])
    if df.empty:
        print("nothing new to review")
        return
    df["text"] = df["text"].str.strip()
    df = df[~df["text"].isin(seen)].drop_duplicates(subset="text")
    if df.empty:
        print("nothing new to review (all rows were seen before)")
        return
    df["lang"] = [lang or detect_lang(t) for lang, t in zip(df["lang"].fillna(""), df["text"])]
    df.insert(0, "keep", "")

    FEEDBACK_DIR.mkdir(parents=True, exist_ok=True)
    out = FEEDBACK_DIR / f"review_{date.today().isoformat()}.csv"
    df.to_csv(out, index=False)
    print(f"{len(df)} rows to review -> {out.relative_to(ROOT)}")
    print(df["from"].str.split(" ").str[0].value_counts().to_string())
    print("labels you can use:", ", ".join(LABELS))


def score(model, test):
    flagged = [model.predict(t)["verdict"] != "safe" for t in test["text"]]
    return rates(flagged, test["label"] != "safe")


def mark_reviewed(review, args):
    ids = [int(float(i)) for i in review["id"] if str(i).strip()]
    if not ids:
        return
    if not (args.url and args.token):
        print("pass --url and --token to mark these rows as reviewed on the server")
        return
    req = urllib.request.Request(f"{args.url.rstrip('/')}/api/feedback/reviewed?token={args.token}",
                                 data=json.dumps({"ids": ids}).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=60).read()
    print(f"marked {len(ids)} feedback rows as reviewed on the server")


def apply(args):
    review = pd.read_csv(args.review, dtype=str).fillna("")
    kept = review[review["keep"].str.strip().str.lower().isin(["1", "y", "yes", "x"])]
    no_label = kept[~kept["label"].isin(LABELS)]
    if len(no_label):
        print(f"skipping {len(no_label)} kept rows without a valid label (use one of: {', '.join(LABELS)})")
    kept = kept[kept["label"].isin(LABELS)]
    print(f"{len(kept)} of {len(review)} rows kept")
    if kept.empty:
        mark_reviewed(review, args)
        print("nothing to train on, the model stays the same")
        return

    new = pd.DataFrame({"label": kept["label"].values,
                        "lang": [lang or detect_lang(t) for lang, t in zip(kept["lang"], kept["text"])],
                        "text": [mask_numbers(t.strip()) for t in kept["text"]]})
    train_path = ROOT / TRAIN_FILE
    if train_path.exists():
        new = pd.concat([pd.read_csv(train_path), new], ignore_index=True)
    new = new.drop_duplicates(subset="text", keep="last")
    new.to_csv(train_path, index=False)
    print(f"{TRAIN_FILE}: {len(new)} rows ({(new['label'] != 'safe').sum()} scams, {(new['label'] == 'safe').sum()} safe)")

    # same files as the model that is live now, plus the feedback file
    old_path = latest_model_path()
    old_version = re.search(r"satark_(v\d+)", old_path).group(1)
    info = json.loads(Path(old_path).with_suffix(".json").read_text())
    files = info["files"]
    extra = [f for f in files[1:] if f != TRAIN_FILE] + [TRAIN_FILE]
    version = args.version or f"v{int(old_version[1:]) + 1}"
    cmd = [sys.executable, "train.py", "--data", files[0], "--extra", *extra, "--version", version,
           "--suspicious-at", str(info.get("suspicious_at", 0.40))]
    print(" ".join(cmd[1:]))
    subprocess.run(cmd, cwd=ROOT, check=True)

    # old and new model on the same test files
    old_model = Satark(path=old_path)
    new_path = ROOT / "model" / f"satark_{version}.joblib"
    new_model = Satark(path=str(new_path))
    worse = []
    for f in TEST_FILES:
        test = pd.read_csv(ROOT / f)
        a, b = score(old_model, test), score(new_model, test)
        print(f"  {f:28s} {old_version}: F1 {a['f1']:.3f}, false alarms {a['false_alarms']:.0%}   "
              f"{version}: F1 {b['f1']:.3f}, false alarms {b['false_alarms']:.0%}")
        # a small drop can be noise on 9-60 messages, a real drop is not ok
        if b["f1"] < a["f1"] - 0.01 or b["false_alarms"] > a["false_alarms"] + 0.02:
            worse.append(f)

    if worse and not args.force:
        new_path.unlink()
        new_path.with_suffix(".json").unlink()
        print(f"{version} is worse on {', '.join(worse)}, so it was deleted and {old_version} stays live.")
        print("Look at the kept rows again (wrong labels?), or use --force if you are sure.")
    else:
        print(f"{version} is not worse than {old_version}. Commit model/satark_{version}.* and push to put it live.")
    mark_reviewed(review, args)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="step", required=True)
    p = sub.add_parser("pull", help="download new feedback and reports into a review file")
    p.add_argument("--url", required=True, help="base url of the live app")
    p.add_argument("--token", required=True, help="ADMIN_TOKEN of the live app")
    a = sub.add_parser("apply", help="train with the rows you kept")
    a.add_argument("review", help="the review csv you filled")
    a.add_argument("--version", help="name of the new model (default: next number)")
    a.add_argument("--url", default="", help="to mark the rows as reviewed on the server")
    a.add_argument("--token", default="")
    a.add_argument("--force", action="store_true", help="keep the new model even if a test got worse")
    args = ap.parse_args()
    pull(args) if args.step == "pull" else apply(args)


if __name__ == "__main__":
    main()
