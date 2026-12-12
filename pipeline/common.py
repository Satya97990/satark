"""
Small helpers around the Adaption Python SDK, used by the pipeline scripts.
Needs ADAPTION_API_KEY in the environment (or in a .env file at repo root).
"""
import io
import json
import os
import sys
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


def rows_to_labelled(rows, default_label=None):
    """
    Turn adaption rows into our (label, lang, text) format.
    Translated rows keep the source label in original_completion, generated rows
    have it in enhanced_completion. Anything that is not one of our labels is dropped.
    """
    out = []
    dropped = 0
    for r in rows:
        text = _first(r, ["enhanced_prompt", "prompt", "original_prompt", "text"])
        label = None
        for key in ["original_completion", "enhanced_completion", "completion", "label"]:
            v = r.get(key)
            if isinstance(v, str) and v.strip().lower() in LABELS:
                label = v.strip().lower()
                break
        label = label or default_label
        if not text or not label or len(text) < 10:
            dropped += 1
            continue
        out.append({"label": label, "lang": detect_lang(text), "text": text})
    print(f"kept {len(out)} rows, dropped {dropped} (no text or unknown label)")
    return pd.DataFrame(out, columns=["label", "lang", "text"])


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
