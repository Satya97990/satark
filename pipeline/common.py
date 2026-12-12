"""
Small helpers around the Adaption Python SDK, used by the pipeline scripts.
Needs ADAPTION_API_KEY in the environment (or in a .env file at repo root).
"""
import io
import json
import os
import re
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.textutils import detect_lang  # noqa: E402
from train import LABELS  # noqa: E402

DOWNLOADS = ROOT / "pipeline" / "downloads"
DOWNLOADS.mkdir(parents=True, exist_ok=True)

# indian languages we expand into (ISO 639-1)
INDIAN_LANGS = ["hi", "kn", "ta", "te", "mr", "bn"]


def load_env():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def get_client():
    load_env()
    if not os.environ.get("ADAPTION_API_KEY"):
        sys.exit("ADAPTION_API_KEY is not set. Put it in .env (see .env.example)")
    from adaption import Adaption
    return Adaption(timeout=120)


def wait(client, dataset_id, what="dataset"):
    print(f"waiting for {what} {dataset_id} ...")
    status = client.datasets.wait_for_completion(dataset_id, timeout=3 * 3600)
    print(f"  -> {status.status}, rows: {status.row_count}")
    if status.status == "failed":
        msg = status.error_data.message if status.error_data else "unknown error"
        print("  failed:", msg)
    return status


def upload_csv(client, df, name):
    """Upload a dataframe with columns text,label as a ready-to-use (raw) dataset."""
    path = DOWNLOADS / f"{name}.csv"
    df[["text", "label"]].to_csv(path, index=False)
    res = client.datasets.upload_file(
        path, name=name, processing_mode="raw",
        column_mapping={"prompt": "text", "completion": "label"},
    )
    print(f"uploaded {len(df)} rows -> dataset {res.dataset_id}")
    wait(client, res.dataset_id, "upload")
    return res.dataset_id


def download_rows(client, dataset_id, name):
    """Download a dataset as jsonl and keep the raw file for reference."""
    resp = client.datasets.download(dataset_id, file_format="jsonl")
    raw_path = DOWNLOADS / f"{name}.jsonl"
    raw_path.write_text(resp.text(), encoding="utf-8")
    rows = [json.loads(line) for line in io.StringIO(raw_path.read_text(encoding="utf-8")) if line.strip()]
    print(f"downloaded {len(rows)} rows -> {raw_path.name}")
    return rows


def _first(row, keys):
    for k in keys:
        v = row.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return None


def rows_to_labelled(rows, default_label=None, force_label=None):
    """
    Turn adaption rows into our (label, lang, text) format.
    - force_label: every row gets this label (used when we translate one label at a time)
    - otherwise the label comes from original_completion / enhanced_completion
    - a translated row whose label came back translated (e.g. 'safe' in Hindi) gets the
      label of its source row, if we can find the source row
    """
    def text_of(r):
        return _first(r, ["enhanced_prompt", "prompt", "original_prompt", "text"])

    def label_of(r):
        for key in ["original_completion", "enhanced_completion", "completion", "label"]:
            v = r.get(key)
            if isinstance(v, str) and v.strip().lower() in LABELS:
                return v.strip().lower()
        return None

    # map source text / ids -> label, to recover labels of translated rows
    known = {}
    for r in rows:
        lab = label_of(r)
        if lab:
            for v in r.values():
                if isinstance(v, (str, int)) and str(v).strip():
                    known.setdefault(str(v).strip(), lab)

    out, dropped, recovered, example = [], 0, 0, None
    for r in rows:
        text = text_of(r)
        label = force_label or label_of(r)
        if not label:
            # look for any field that points at a labelled row (its text or its id)
            for k, v in r.items():
                if k in ("enhanced_prompt", "enhanced_completion"):
                    continue
                if isinstance(v, (str, int)) and str(v).strip() in known:
                    label = known[str(v).strip()]
                    recovered += 1
                    break
        label = label or default_label
        if not text or not label or len(text) < 10:
            dropped += 1
            if example is None:
                example = r
            continue
        out.append({"label": label, "lang": detect_lang(text), "text": text})
    print(f"kept {len(out)} rows (recovered {recovered} translated labels), dropped {dropped}")
    if example is not None:
        print("  fields in a dropped row:", sorted(example.keys()))
    return pd.DataFrame(out, columns=["label", "lang", "text"])


def launch(fn, *args, **kwargs):
    """Start an adaption job. If we hit the rate limit (429), wait and try again."""
    for attempt in range(12):
        try:
            return fn(*args, **kwargs)
        except Exception as e:
            if getattr(e, "status_code", None) != 429 and "429" not in str(e):
                raise
            m = re.search(r"[Rr]etry after (\d+)", str(e))
            secs = int(m.group(1)) + 5 if m else 300
            print(f"  rate limit, waiting {secs} s before trying again ...")
            time.sleep(secs)
    raise RuntimeError("still rate limited after many tries, run the script again later")


def translate_by_label(client, df, name, languages, rate):
    """
    Upload one small dataset per label and translate each one.
    Then every translated row surely keeps the right label, even if
    adaption translates the label text too.
    """
    # remember started jobs, so running the script again does not start them twice
    state_file = DOWNLOADS / f"{name}_jobs.json"
    state = json.loads(state_file.read_text()) if state_file.exists() else {}
    run_key = f"{rate}|{','.join(languages)}"

    jobs = []
    for label, group in df.groupby("label"):
        key = f"{label}|{run_key}"
        if key in state:
            print(f"  {label}: already started before ({state[key]})")
        else:
            ds = upload_csv(client, group, f"{name}_{label}")
            res = launch(client.datasets.translate, ds, sample_rate=rate, languages=languages)
            print(f"  {label}: {len(group)} rows, translation started ({res.estimated_credits_consumed} credits)")
            state[key] = res.dataset_id
            state_file.write_text(json.dumps(state, indent=2))
        jobs.append((label, state[key]))

    frames = []
    for label, ds in jobs:
        status = wait(client, ds, f"translation of {label}")
        if status.status != "succeeded":
            continue
        rows = download_rows(client, ds, f"{name}_{label}_translated")
        frames.append(rows_to_labelled(rows, force_label=label))
    out = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["label", "lang", "text"])
    # the translated dataset also has the original rows, keep only the new ones
    return out[~out["text"].isin(df["text"])]


def estimate_translation(client, df, name, languages, rate):
    ds = upload_csv(client, df, name + "_estimate")
    res = client.datasets.translate(ds, sample_rate=rate, languages=languages, estimate=True)
    print(f"estimated credits: {res.estimated_credits_consumed}")


def save_extra(df, path):
    path = ROOT / path
    if path.exists():
        old = pd.read_csv(path)
        df = pd.concat([old, df], ignore_index=True)
    df = df.drop_duplicates(subset="text")
    df.to_csv(path, index=False)
    print(f"saved {len(df)} rows -> {path.relative_to(ROOT)}")
    print(df["label"].value_counts().to_string())
    print(df["lang"].value_counts().to_string())
