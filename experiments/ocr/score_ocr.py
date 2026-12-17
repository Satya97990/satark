"""
Score the OCR test: does Satark give the same answer for a screenshot as for the typed text?

    python score_ocr.py        (after node ocr_test.js ...)
"""
import difflib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

from app.model import Satark  # noqa: E402


def char_error(a, b):
    # rough character error rate: 1 - similarity of the two strings
    return 1 - difflib.SequenceMatcher(None, a, b).ratio()


def main():
    rows = json.load(open(HERE / "ocr_out.json"))
    sat = Satark()
    per_lang = {}
    for r in rows:
        ocr = re.sub(r"\s+", " ", r["ocr"]).strip()
        typed = sat.predict(r["text"])["verdict"] != "safe"
        read = sat.predict(ocr)["verdict"] != "safe"
        truth = r["label"] != "safe"
        s = per_lang.setdefault(r["lang"], {"n": 0, "cer": 0.0, "same_answer": 0, "right_after_ocr": 0, "right_typed": 0})
        s["n"] += 1
        s["cer"] += char_error(re.sub(r"\s+", " ", r["text"]), ocr)
        s["same_answer"] += int(typed == read)
        s["right_after_ocr"] += int(read == truth)
        s["right_typed"] += int(typed == truth)
    for s in per_lang.values():
        s["cer"] = round(s["cer"] / s["n"], 3)
    out = {"model_version": sat.version, "screenshots": len(rows), "per_language": per_lang,
           "ms_per_screenshot_node": round(sum(r["ms"] for r in rows) / len(rows))}
    (ROOT / "results").mkdir(exist_ok=True)
    json.dump(out, open(ROOT / "results" / "ocr_test.json", "w"), indent=2)
    for lang, s in per_lang.items():
        print(f"{lang:9s} n={s['n']}  char errors {s['cer']:.0%}  same answer as typed {s['same_answer']}/{s['n']}  "
              f"right after OCR {s['right_after_ocr']}/{s['n']}")


if __name__ == "__main__":
    main()
