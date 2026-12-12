"""
Evaluate Satark on the held-out test set.

    python evaluate.py                         # latest model, data/test_messages.csv
    python evaluate.py --test data/test_real.csv
    python evaluate.py --llm                   # also run a plain LLM (zero-shot, via Adaption) for comparison

Compares three ways of deciding "is this a scam":
  rules only   - keyword/red flag rules
  model only   - tf-idf + logistic regression
  satark       - 0.7 * model + 0.3 * rules (what the app uses)

A message counts as "flagged" if Satark says scam OR suspicious, because
both show a warning to the user.
"""
import argparse
import json
import os
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

from app.model import Satark, SUSPICIOUS_AT  # noqa: E402
from app.textutils import LANG_NAMES  # noqa: E402

# chart colours (blue / orange / aqua, checked for colour-blind safety)
COLORS = {"Satark (model + rules)": "#257de0", "Model only": "#f47230", "Rules only": "#00b894"}
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"


def rates(flagged, is_scam):
    flagged = pd.Series(flagged).astype(bool).values
    is_scam = pd.Series(is_scam).astype(bool).values
    tp = (flagged & is_scam).sum()
    fp = (flagged & ~is_scam).sum()
    fn = (~flagged & is_scam).sum()
    caught = tp / max(1, is_scam.sum())
    false_alarm = fp / max(1, (~is_scam).sum())
    precision = tp / max(1, tp + fp)
    f1 = 2 * precision * caught / max(1e-9, precision + caught)
    return {"scams_caught": round(float(caught), 3), "false_alarms": round(float(false_alarm), 3),
            "precision": round(float(precision), 3), "f1": round(float(f1), 3),
            "missed": int(fn), "false_alarm_count": int(fp)}


def rounded_hbar(ax, y, width, height, color, radius_px=4):
    # bar with a rounded end (right side) and a square end at the baseline
    fig = ax.figure
    fig.canvas.draw()
    x0, y0 = ax.transData.transform((0, 0))
    x1, y1 = ax.transData.transform((1, 1))
    px_x, px_y = abs(x1 - x0), abs(y1 - y0)
    r = radius_px / px_x
    if width <= 0:
        return
    r = min(r, width / 2)
    box = FancyBboxPatch((0, y - height / 2), width, height,
                         boxstyle=f"round,pad=0,rounding_size={r}",
                         mutation_aspect=px_x / px_y, linewidth=0, facecolor=color)
    ax.add_patch(box)
    ax.add_patch(plt.Rectangle((0, y - height / 2), max(0, width - r), height, linewidth=0, facecolor=color))


def style_axis(ax, title):
    ax.set_xlim(0, 100)
    ax.set_title(title, loc="left", fontsize=12, color=TEXT, pad=10, fontweight="bold")
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", colors=TEXT_2, labelsize=9, length=0)
    ax.tick_params(axis="y", colors=TEXT, labelsize=10, length=0)
    ax.xaxis.grid(True, color=GRID, linewidth=1)
    ax.set_axisbelow(True)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])


def chart_compare(results, out):
    names = list(COLORS.keys())[::-1]  # satark on top
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.2), dpi=200)
    for ax, key, title in [(axes[0], "scams_caught", "Scams caught (higher is better)"),
                           (axes[1], "false_alarms", "False alarms (lower is better)")]:
        style_axis(ax, title)
        ax.set_ylim(-0.6, len(names) - 0.4)
        ax.set_yticks(range(len(names)))
        ax.set_yticklabels(names if ax is axes[0] else [""] * len(names))
        for i, n in enumerate(names):
            v = results[n][key] * 100
            rounded_hbar(ax, i, v, 0.5, COLORS[n])
            ax.text(v + 1.5, i, f"{v:.0f}%", va="center", fontsize=10, color=TEXT)
    fig.tight_layout()
    fig.savefig(out, facecolor="white")
    plt.close(fig)


def chart_languages(per_lang, out):
    langs = list(per_lang.keys())[::-1]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), dpi=200)
    for ax, key, title in [(axes[0], "scams_caught", "Scams caught, by language"),
                           (axes[1], "false_alarms", "False alarms, by language")]:
        style_axis(ax, title)
        ax.set_ylim(-0.6, len(langs) - 0.4)
        ax.set_yticks(range(len(langs)))
        labels = [f"{LANG_NAMES[l].split(' (')[0]} (n={per_lang[l]['n']})" for l in langs]
        ax.set_yticklabels(labels if ax is axes[0] else [""] * len(langs))
        for i, l in enumerate(langs):
            v = per_lang[l][key] * 100
            rounded_hbar(ax, i, v, 0.5, COLORS["Satark (model + rules)"])
            ax.text(v + 1.5, i, f"{v:.0f}%", va="center", fontsize=10, color=TEXT)
    fig.tight_layout()
    fig.savefig(out, facecolor="white")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", default="data/test_messages.csv")
    ap.add_argument("--llm", action="store_true", help="also test a plain LLM via Adaption (needs ADAPTION_API_KEY)")
    args = ap.parse_args()

    sat = Satark()
    test = pd.read_csv(args.test)
    is_scam = test["label"] != "safe"

    t0 = time.time()
    preds = [sat.predict(t) for t in test["text"]]
    ms_per_msg = (time.time() - t0) * 1000 / len(test)

    test["verdict"] = [p["verdict"] for p in preds]
    test["score"] = [p["score"] for p in preds]
    test["model_score"] = [p["model_score"] for p in preds]
    test["rule_score"] = [p["rule_score"] for p in preds]
    test["pred_type"] = [p["scam_type"] for p in preds]

    results = {
        "Satark (model + rules)": rates(test["verdict"] != "safe", is_scam),
        "Model only": rates(test["model_score"] >= 0.5, is_scam),
        "Rules only": rates(test["rule_score"] >= SUSPICIOUS_AT, is_scam),
    }

    if args.llm:
        from app.explainer import llm_verdict
        llm_flags = []
        for t in test["text"]:
            v = llm_verdict(t)
            llm_flags.append(v in ("scam", "suspicious"))
        results["Plain LLM (zero-shot)"] = rates(llm_flags, is_scam)

    strict = rates(test["verdict"] == "scam", is_scam)

    # scam type accuracy, only on scams we flagged and gave a type to
    typed = test[is_scam & test["pred_type"].notna()]
    type_acc = float((typed["pred_type"] == typed["label"]).mean()) if len(typed) else 0.0

    per_lang = {}
    for lang in ["en", "hinglish", "hi", "kn", "ta", "te"]:
        sub = test[test["lang"] == lang]
        if len(sub):
            r = rates(sub["verdict"] != "safe", sub["label"] != "safe")
            r["n"] = int(len(sub))
            per_lang[lang] = r

    os.makedirs("results", exist_ok=True)
    split = os.path.basename(args.test).replace("_messages", "").replace(".csv", "")  # test / dev / test_real
    v = f"{sat.version}_{split}"
    out = {
        "model_version": sat.version,
        "test_file": args.test,
        "test_rows": int(len(test)),
        "scam_rows": int(is_scam.sum()),
        "safe_rows": int((~is_scam).sum()),
        "results": results,
        "satark_strict_scam_only": strict,
        "scam_type_accuracy": round(type_acc, 3),
        "scam_type_rows": int(len(typed)),
        "per_language": per_lang,
        "ms_per_message": round(ms_per_msg, 2),
    }
    with open(f"results/eval_{v}.json", "w") as f:
        json.dump(out, f, indent=2)

    chart_compare(results, f"results/compare_{v}.png")
    chart_languages(per_lang, f"results/languages_{v}.png")

    mistakes = test[(test["verdict"] != "safe") != is_scam]
    mistakes[["label", "lang", "verdict", "score", "text"]].to_csv(f"results/mistakes_{v}.csv", index=False)

    print(f"model {sat.version} on {args.test} ({len(test)} msgs, {is_scam.sum()} scams)")
    for name, r in results.items():
        print(f"  {name:24s} caught {r['scams_caught']:.0%}  false alarms {r['false_alarms']:.0%}  F1 {r['f1']:.3f}")
    print(f"  scam type accuracy: {type_acc:.0%} (on {len(typed)} typed scams)")
    print(f"  speed: {ms_per_msg:.1f} ms per message")
    print("  per language:", {k: (r['scams_caught'], r['false_alarms']) for k, r in per_lang.items()})
    print(f"  mistakes saved to results/mistakes_{v}.csv ({len(mistakes)} rows)")


if __name__ == "__main__":
    main()
