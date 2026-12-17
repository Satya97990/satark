# Satark - Sach ya scam?

Satark checks if a message is a scam. Paste an SMS or WhatsApp message, upload a screenshot of it,
or just say what a caller said. In about a second you get a clear answer, the warning signs
highlighted in the message, a check of every link in it, and what to do next. It answers in the
language of the message: English, Hinglish, Hindi, Kannada, Tamil or Telugu.

Built for **Rack It Up 2026** (theme: AI for Everyday India).

**Live app:** https://satark-c3vi.onrender.com (free plan: the first load after a break can take ~30 s)

**Demo video (3 min, hackathon round):** https://www.loom.com/share/44cb2fe691d145e18d2ed5cdf8b4c255

## What's new in the semi-final version (17 Dec)

| | What changed | Why |
|---|---|---|
| New | **Check a screenshot.** Upload or paste a screenshot, the phone reads the text (tesseract.js) and checks it. The image never leaves the phone. | Most scams arrive on WhatsApp, and many people can't copy text from a chat. |
| New | **Link check.** Every link gets *real / fake / risky / unknown* and a reason, e.g. "uses the name SBI, but the site is sbi-yono-update.live". Catches brand names on other sites, look-alike spellings (amaz0n, phonpe), short links, .apk files, IP addresses and cheap endings (.live, .top ...). | A fake link is the main trap in most SMS scams. |
| New | **Speak and Listen.** Say what the caller said instead of typing, and hear the result read aloud in your language. | For elders and people who don't type much. |
| Fix | v1 flagged **50% of normal messages that had a real link** (Amazon or Flipkart tracking, irctc.co.in ...). Cause: no normal message in our training data had a link, so the model learned "link = scam". Fixed with a list of real websites, a separate token for them, and 45 new training messages: **v4, 0% false alarms** on the link test set. | People stop trusting a checker that flags their Amazon delivery. |
| Fix | Links ending in .live, .shop, .click and similar were not seen as links at all. | They are common in new scam SMS. |
| Fix | Per-user limits on checks (30/min) and on Adaption calls (8/min, 1,500/day for the whole app). | So nobody can use up the Adaption credits with a script. |
| Fix | Keep-awake job now really runs (one long run every 3 hours). | GitHub skipped most of the 10-minute runs. |
| Tested | **35 real SMS screenshots from my own phone.** First 20: 5/5 scams caught, but 10 of 11 normal messages flagged. Fixed the two causes (see below): now 1 of 11. Then 13 new normal messages as a clean test: 12 of 13 right. | Hand-written test sets are not enough. |

New results: [link check](#link-check-test-43-messages-with-links), [screenshot reading](#screenshot-test-21-screenshots),
[real SMS screenshots](#real-sms-test-35-screenshots-from-my-own-phone).

<img src="docs/result_hindi.png" width="360" alt="Satark marks a Hindi digital arrest message as a scam">

## Why

- Indians lost about Rs 22,495 crore to cyber fraud in 2025 (MHA reply in Parliament).
- Over 5 lakh suspected fraud calls and messages were reported on the government's Chakshu portal in 2025.
- Most of these scams follow a few patterns: fake police ("digital arrest"), fake KYC, fake parcels,
  task jobs, UPI refund tricks. People just need a quick second opinion before they pay.

## How it works

```
screenshot ──► text read on the phone (tesseract.js, eng/hin/kan/tam/tel)  ─┐
voice ───────► text from the browser's speech recognition                    ├─► message
typed / pasted / shared from another app ─────────────────────────────────── ┘

message ──► language detection (script based, 6 languages)
        ├─► ML model: tf-idf (char + word n-grams) + logistic regression  ──┐
        ├─► red flag rules (asks OTP/PIN, arrest threat, fee to get prize…) ─┤
        └─► link check (real / fake / risky / unknown, see app/linkcheck.py) ┴─► score = 0.6 model + 0.4 rules
                                                                                 │
                       scam / suspicious / safe  +  scam type  +  highlighted words + link reasons
                                                                                 │
             Adaption LLM writes a 2-line explanation in the user's language (only for scam/suspicious)
             Fixed, hand-checked steps: don't pay, report on Chakshu, call 1930 if money is lost
             Listen button reads it aloud (the phone's own voices)
```

- Two small models: one decides scam vs safe, one guesses the scam type (10 types).
- Char n-grams work for every script, so one model covers all languages. It runs on CPU in about 2 ms.
- The LLM never writes phone numbers or links. Helpline steps are fixed text in `app/advice.py`.
- If there is no Adaption key or the call fails, the app still works with rule based explanations.
- Link check needs no internet call. It compares the link with the real websites of ~45 brands
  (banks, UPI apps, shopping, couriers, telecom, government), and treats every `.gov.in` and
  `.bank.in` site as real (since 2025 RBI lets only banks register `.bank.in`).

## Results

Test set: 100 messages (60 scams, 40 normal) written after the model was built, never used for tuning.
The live model is now **v4** (v1 + 45 messages with links). It scores the same as v1 here.

| Method | Scams caught | False alarms on normal messages | F1 |
|---|---|---|---|
| Rules only | 35% | 0% | 0.52 |
| Model only | 98% | 20% | 0.93 |
| **Satark (model + rules)** | **97%** | **5%** | **0.97** |

- Scam type correct for 98% of flagged scams.
- About 2 ms per message on a normal CPU.
- The model alone raises too many false alarms. Adding the rules cuts them from 20% to 5%.

![results](results/compare_v4_test.png)

### Link check test (43 messages with links)

`data/link_messages.csv`: 22 normal messages with real links (Amazon, Flipkart, IRCTC, Jio, Google Drive,
gov.in sites, a blog, arXiv ...) and 21 scams with fake links, in all 6 languages. Written before the link
check was built. None of them are in the training data (`data/link_train.csv` is separate).

| | Scams caught | False alarms |
|---|---|---|
| v1, 13 Dec code | 100% | **50%** (11 of 22) |
| v1 + new link check | 100% | 14% (3 of 22: unstop.com, arxiv.org, a github.io blog) |
| **v4 + new link check (live)** | **100%** | **0%** |

`python evaluate.py --test data/link_messages.csv`

### Screenshot test (21 screenshots)

`experiments/ocr/`: 21 messages from the test set drawn as phone chat screenshots, read with tesseract.js
(same library and language files as the app), then checked by Satark.

| Language | Screenshots | Wrong characters after reading | Same answer as typed text |
|---|---|---|---|
| English | 4 | 2% | 4 / 4 |
| Hinglish | 4 | 5% | 4 / 4 |
| Hindi | 4 | 7% | 4 / 4 |
| Kannada | 3 | 7% | 3 / 3 |
| Tamil | 3 | 7% | 3 / 3 |
| Telugu | 3 | 63% | 1 / 3 |

Telugu is not read well by tesseract's Telugu model, so the app tells Telugu users to check the
text or paste it instead. Reading a screenshot takes about 0.5 s on a laptop, a few seconds on a phone.

### Real SMS test (35 screenshots from my own phone)

`data/real_sms.csv` (names, numbers, amounts and tracking codes replaced). First batch of 20: 5 scams
(4 fake job offers, 1 fake "money received" rummy message), 11 normal messages (OTP, NSE, deliveries,
bank, CRED bill, TRAI/DoT alerts, Election Commission) and 4 ads from real companies.

| | Scams caught | Normal messages flagged | Ads flagged |
|---|---|---|---|
| First 20, first run, live app, screenshots | 5 / 5 | **10 / 11** | 4 / 4 |
| First 20, after the fix, screenshots | 5 / 5 | 1 / 11 | 3 / 4 |
| **13 new normal messages (clean test)**, screenshots | - | **1 / 13** | - |

The first run found two problems:
1. The phone's own text was read from the screenshot. "Sender can't accept replies" matched the
   rule for "accept a request to receive money". The app now removes the phone's text (status bar,
   dates, sender ID, "Tap to load preview", "Sending with Jio" ...).
2. Real company links (acl.cc for Blue Dart, cred.club, nms.care for Netmeds, sdfx.in for
   Shadowfax, indusbk.in, tneu.in) were marked risky or unknown. They are now in the list.

The model was not retrained. A v5 with 52 more normal messages (`data/normal_train_extra.csv`) gave
the same result here and one more false alarm on the test set, so v4 stays.

Honest note: the fixes were made after looking at these screenshots, so the second row is not a
clean test. Still wrong: a DoT/Airtel alert in Kannada with a bit.ly link, and 3 ads that use
scam-like words (bonus cash, pre-approved credit, "register free" + bit.ly).

**Clean test.** After the fixes I took 15 more screenshots (CIBIL, Airtel, SBI, SBI Card, HDFC OTP,
Google code, IndusInd card, Netmeds and a few more). Two of them repeat messages from the first 20, so
13 are new. I did not change the model, the rules or the link list after seeing them. 12 of 13 were
marked safe. The one mistake is a real IndusInd credit card due SMS: it says "pay online immediately"
and has two links that are not in my list (pay.billdesk.com and a onelink.me app link), so it gets
"Likely scam" (0.56). Adding billdesk.com alone still gives Suspicious (0.45). It only turns safe if
onelink.me is also called a real site, but any app company can make onelink.me links, so I left it.
One of the 13 is not in `data/real_sms.csv` because it has my full name and a private link.

Reading the real screenshots had about 2% wrong characters in English, 4% in Hindi and 6% in Kannada.
Google Messages adds its own text (spam banner, "Copy" button under an OTP, link preview title); the
app now removes that too.

Honest notes:
- All messages in `data/` were written by us, based on real scam patterns from news and bank advisories.
  The dev set (`data/dev_messages.csv`) was used for error analysis, so its numbers are optimistic.
  The test set (`data/test_messages.csv`) was written later and was not used to tune anything.
- Numbers per language are small (9-41 messages each). Hindi and Tamil had 1 false alarm each
  (a parent sending money for books).
- The link test set and the extra link training messages were also written by us. The only real
  messages so far are the 35 screenshots from my phone. The first 20 were used to find and fix bugs,
  the other 15 were only used for testing. Real scams are only 5 of them, so the scam side is not
  really tested on real data yet.
- Next step: add real messages from our own phones to `data/test_real.csv` and run
  `python evaluate.py --test data/test_real.csv`.

### Experiments: training with Adaption data

We made two kinds of extra training data with Adaption:

- **Invent** (`pipeline/invent_scams.py`): new labelled messages from a plain description.
  2,847 usable rows after we fixed translated labels. 1,500 of them are English.
- **Translate** (`pipeline/translate_seed.py`): our own English and Hinglish training messages,
  one label at a time, into Hindi, Marathi, Kannada, Tamil, Telugu and Bengali. 1,095 rows.
  (Marathi rows show up as `hi` because both use Devanagari.)

`pipeline/clean_extra.py` drops rows whose label clearly fights v1, caps English rows,
and removes anything that is also in the dev or test set.

Dev set (125 messages):

| Training data | Scams caught | False alarms | Scam type right |
|---|---|---|---|
| **v1:** our 479 messages | 99% | 2% | 92% |
| + all Adaption data, cleaned (2,929 rows) | 94% | 2% | 80% |
| + translations and non-English Invent rows (2,429) | 94% | 2% | 85% |
| **v3:** + translations only (1,094), suspicious at 0.35 | 99% | 4% | 96% |

(Our first try, v2 with raw Invent data, got 95% caught, 8% false alarms and 91% scam type on the test set.)

Why 0.35 for v3: cross validation on the training set picks it
(`python experiments/combine_weights.py --extra data/adaption_clean_translated.csv`).
At about 5% false alarms it catches 98.8% of our training scams. v1 catches 96.4% at 6%.

We ran v3 once on the test set:

| | v1 (live until 17 Dec) | v3 |
|---|---|---|
| Scams caught | 97% | 100% |
| False alarms | 5% | 12% |
| F1 | 0.967 | 0.960 |
| Scam type right | 98% | 97% |

v3 catches every scam, but it flags 5 of 40 normal messages. Four of them are the same
"parent sent Rs 3,000 for books" message in four languages, all just above 0.35.
People stop trusting a checker that cries wolf, so v3 did not go live. v1 stayed live, and on 17 Dec
it was replaced by **v4** (v1 data + `data/link_train.csv`), which keeps v1's numbers and fixes links.
To rebuild v3: `python train.py --extra data/adaption_clean_translated.csv --version v3 --suspicious-at 0.35`.

What we learned:
- Generated data with uneven labels made the model worse. Invent gave 25% job scams and only 3% lottery scams.
- Translating our own checked messages was the clean way to add languages. It improved scam type and recall.
- Next: collect more normal Indian-language messages and tune v3's threshold on them,
  to bring false alarms back near 5%.

## How we use Adaption

1. **Explanations:** the app calls Adaption's chat completions (default model `gemma-4-26b-a4b-it`)
   to explain the warning signs in the user's own language, and to quote the exact risky words.
2. **More languages:** `pipeline/translate_seed.py` uploads our labelled data to Adaption and uses
   `datasets.translate` to add Hindi, Kannada, Tamil, Telugu, Marathi and Bengali rows (1,095 so far).
3. **New data from a description:** `pipeline/invent_scams.py` uses Adaption **Invent** to create
   new labelled scam and look-alike normal messages from a plain description.
4. **Keeping up with new scams:** users can report a new scam in the app (only with consent).
   `pipeline/adapt_reports.py` translates each report into 6 languages and invents variants of it
   with Adaption, then we retrain (`train.py --version v4`) and the app picks up the new model.

Scams change every month, so the model has to keep changing too. That is the whole idea behind this loop.

## Run it locally

```bash
pip install -r requirements.txt
cp .env.example .env              # add your ADAPTION_API_KEY (optional)
python train.py --extra data/link_train.csv --version v4   # the live model (~10 s)
python evaluate.py                # results on the test set -> results/
uvicorn app.main:app --reload     # open http://localhost:8000
pytest -q                         # basic tests
```

## Deploy

Any host that runs Docker works.

- **Render:** New → Blueprint → pick this repo (`render.yaml`). Add `ADAPTION_API_KEY` in the dashboard.
- **Docker:** `docker build -t satark . && docker run -p 8000:8000 -e ADAPTION_API_KEY=... satark`

Note: free hosts sleep when idle, so open the link once before a demo.

## Retrain with Adaption data

```bash
python pipeline/list_models.py                 # see which models your key has
python pipeline/translate_seed.py --estimate   # check credits first
python pipeline/translate_seed.py
python pipeline/invent_scams.py --rows 1500
python pipeline/adapt_reports.py --url https://<your-app> --token <ADMIN_TOKEN>
python pipeline/clean_extra.py --files data/adaption_translated.csv --out data/adaption_clean_translated.csv
python experiments/combine_weights.py --extra data/adaption_clean_translated.csv   # pick the threshold
python train.py --extra data/adaption_clean_translated.csv --version v3 --suspicious-at 0.35
python evaluate.py --test data/dev_messages.csv   # compare with v1 on dev first
python evaluate.py
```

## Project layout

```
app/          FastAPI server, model wrapper, rules, link check, advice text, Adaption explainer, frontend
data/         seed (train), dev and test messages, link test set and link training messages
model/        trained models (joblib) + info json
pipeline/     Adaption data scripts (translate, invent, adapt from reports)
experiments/  how the 0.6 / 0.4 mix and thresholds were picked (cross validation), OCR test
results/      evaluation json + charts
tests/        pytest
docs/         screenshots and sample chat screenshots to try
```

## Privacy

- Messages are not stored when you check them. Only a counter goes up.
- Screenshots are read inside the browser. Only the text is sent to the server, same as pasting.
- Voice typing uses the browser's own speech service (Google in Chrome). Satark only gets the text.
- A message is saved only if you press "Report" and tick the consent box.

## Limits

- It is a second opinion, not a guarantee. When in doubt, don't pay and call 1930.
- Telugu screenshots are not read well yet (see the screenshot test).
- The link check only reads the link. It does not open it, so a brand new scam site with a
  plain name shows as "unknown", not "fake".
- A real bank SMS that says "pay immediately" and uses a payment link I don't know (BillDesk,
  app links) can still be flagged, like the IndusInd one in the real SMS test.
- On the free Render plan the report file and the counter reset when the app is redeployed.
- Next: a WhatsApp bot, reading voice notes, and more real messages for testing.

Made by Satyajeet Kumar, IISc Bengaluru.
