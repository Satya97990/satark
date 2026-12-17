"""
Makes phone-style chat screenshots of test messages, for the OCR test.

    npm install                       # fonts + tesseract.js, in this folder
    python make_shots.py              # 21 messages from data/test_messages.csv -> shots/
    node ocr_test.js shots.json shots ocr_out.json
    python score_ocr.py               # -> results/ocr_test.json

The screenshots use a plain chat layout (no real app's logo or name).
"""
import html
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
FONTS = HERE / "node_modules" / "@fontsource"


def face(family, path):
    return f"@font-face {{ font-family: '{family}'; src: url('file://{FONTS / path}') format('woff2'); }}\n"


CSS = (
    face("Roboto", "roboto/files/roboto-latin-400-normal.woff2")
    + face("NotoDeva", "noto-sans-devanagari/files/noto-sans-devanagari-devanagari-400-normal.woff2")
    + face("NotoKan", "noto-sans-kannada/files/noto-sans-kannada-kannada-400-normal.woff2")
    + face("NotoTam", "noto-sans-tamil/files/noto-sans-tamil-tamil-400-normal.woff2")
    + face("NotoTel", "noto-sans-telugu/files/noto-sans-telugu-telugu-400-normal.woff2")
    + """
* { box-sizing: border-box; margin: 0; }
body { width: 390px; height: 844px; font-family: Roboto, NotoDeva, NotoKan, NotoTam, NotoTel, sans-serif;
       background: #eef1f5; position: relative; overflow: hidden; }
.status { height: 28px; background: #2f3b4c; color: #fff; font-size: 13px; display: flex;
          justify-content: space-between; padding: 6px 14px; }
.bar { height: 58px; background: #3c4a5e; color: #fff; display: flex; align-items: center; gap: 10px; padding: 0 12px; }
.av { width: 38px; height: 38px; border-radius: 50%; background: #c9d6d2; color: #3c4a5e; display: grid;
      place-items: center; font-size: 18px; }
.name { font-size: 17px; }
.sub { font-size: 12px; opacity: .85; }
.day { margin: 14px auto 10px; width: max-content; background: #d9eef7; color: #445; font-size: 12px;
       padding: 3px 10px; border-radius: 6px; }
.bubble { margin: 6px 12px; max-width: 82%; background: #fff; border-radius: 0 10px 10px 10px; padding: 8px 10px 6px;
          font-size: 16px; line-height: 1.45; color: #111; box-shadow: 0 1px 1px rgba(0,0,0,.12); white-space: pre-wrap; }
.bubble.out { margin-left: auto; background: #dbe7fb; border-radius: 10px 0 10px 10px; }
.time { display: block; text-align: right; font-size: 11px; color: #778; margin-top: 2px; }
.input { position: absolute; bottom: 10px; left: 10px; right: 62px; height: 46px; background: #fff; border-radius: 23px;
         color: #999; font-size: 16px; padding: 12px 18px; }
.send { position: absolute; bottom: 10px; right: 10px; width: 46px; height: 46px; border-radius: 50%; background: #3c4a5e; }
"""
)


def page_html(sender, text, reply=None, time="10:42 am"):
    t = html.escape(text)
    rep = f'<div class="bubble out">{html.escape(reply)}<span class="time">10:45 am</span></div>' if reply else ""
    return f"""<html><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<div class="status"><span>10:46</span><span>4G  82%</span></div>
<div class="bar"><div class="av">{html.escape(sender[:1])}</div><div><div class="name">{html.escape(sender)}</div>
<div class="sub">tap here for contact info</div></div></div>
<div class="day">Today</div>
<div class="bubble">{t}<span class="time">{time}</span></div>
{rep}
<div class="input">Type a message</div><div class="send"></div>
</body></html>"""


def render(items, out_dir, scale=2.75):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=scale)
        for it in items:
            pg.set_content(page_html(it["sender"], it["text"], it.get("reply")))
            pg.wait_for_timeout(150)
            pg.screenshot(path=str(out_dir / it["file"]))
        b.close()


def pick_messages():
    # 2 scams + 1-2 normal messages per language, fixed seed so it can be repeated
    import pandas as pd
    d = pd.read_csv(ROOT / "data" / "test_messages.csv")
    plan = {"en": (2, 2), "hinglish": (2, 2), "hi": (2, 2), "kn": (2, 1), "ta": (2, 1), "te": (2, 1)}
    senders = ["+91 98XXX X4521", "VM-ALERTS", "Unknown", "+91 70XXX X1180", "Ramesh", "AD-INFORM"]
    items = []
    for lang, (n_scam, n_safe) in plan.items():
        sub = d[d.lang == lang]
        rows = pd.concat([sub[sub.label != "safe"].sample(n_scam, random_state=7),
                          sub[sub.label == "safe"].sample(n_safe, random_state=7)])
        for _, r in rows.iterrows():
            i = len(items)
            items.append({"file": f"test_{i:02d}_{lang}.png", "sender": senders[i % len(senders)],
                          "text": r.text, "label": r.label, "lang": lang})
    return items


if __name__ == "__main__":
    items = pick_messages()
    json.dump(items, open(HERE / "shots.json", "w"), ensure_ascii=False, indent=1)
    render(items, HERE / "shots")
    print("rendered", len(items), "screenshots into shots/")
