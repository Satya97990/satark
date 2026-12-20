# Satark - Sach ya scam?

Satark checks if a message is a scam. Paste an SMS or WhatsApp message, upload a screenshot of it,
or just say what a caller said. In about a second you get a clear answer, the warning signs
highlighted in the message, a check of every link in it, and what to do next. It answers in the
language of the message: English, Hinglish, Hindi, Kannada, Tamil or Telugu.

Built for **Rack It Up 2026** (theme: AI for Everyday India).

**Live app:** https://satark-c3vi.onrender.com (free plan: the first load after a break can take ~30 s)

**Demo video (3 min, semi-final, 17 Dec):** https://www.loom.com/share/44e68af70a324cc3946edfeec93e3294

**Demo video (3 min, hackathon round):** https://www.loom.com/share/44cb2fe691d145e18d2ed5cdf8b4c255

## New in version 1.3 (20 Dec)

| | What | How |
|---|---|---|
| New | **WhatsApp bot.** Forward a message, a screenshot or a voice note to Satark on WhatsApp and get the answer there. Send "trends" to see which scams are rising. | WhatsApp Cloud API (Meta). Screenshots sent to the bot are read on our server with Tesseract and then thrown away. Needs a Meta app, see [setup](docs/setup-new-features.md). |
| New | **Voice notes and call recordings.** Upload a WhatsApp voice note or a saved call recording. Satark writes down what was said and checks it. | Whisper large v3 on Groq (free key). The phone first makes long or odd files small (16 kHz mono, first 5 minutes). The audio is not kept. |
| New | **QR code check.** If a screenshot has a QR code, Satark reads it. A UPI QR is said in plain words: "this QR is for PAYING Rs 12,500 to ...". If the message says scan to *receive* money, that is a warning sign. A QR with a link goes through the link check. | BarcodeDetector (Chrome on Android) or jsQR in the browser, zxing-cpp on the server for WhatsApp. Try the "QR refund trick" sample. |
| New | **Link reputation.** Every link is also looked up in two public phishing lists (OpenPhish community feed, phishunt.io) and we check how old the website is. A website made 5 days ago gets "risky". Google Safe Browsing too, if a key is set. | Lists are downloaded again every 6 hours. Website age comes from RDAP. The link itself is never opened. |
| New | **Complaint helper.** For people who already lost money: call 1930, block the bank account, complain on cybercrime.gov.in, keep proof. A short form then makes the complaint text (date, amount, UTR, where the money went, the message) to copy into cybercrime.gov.in. | In all 6 languages. It stays on the phone, nothing is sent to us. |
| New | **"Was this right?"** Yes / No under every result. On No, people can share the message, only if they tick the box. | `pipeline/retrain_from_feedback.py` pulls these into a review file. I check every row by hand, then it trains a new model and keeps it only if it is not worse on our test sets. |
| New | **Scam trends page** ([/trends](https://satark-c3vi.onrender.com/trends)). Which scam types were checked more this week than last week, per day, by language, website vs WhatsApp. | Only counts are stored (answer, type, language), never the message. |
| Fix | Reports, feedback and the counter now go to a database (free Neon Postgres), so they survive restarts on Render. Without a database the app uses a local SQLite file. | `DATABASE_URL` |

Each new part switches on with its own key and the app works without it. 48 tests (`pytest -q`), 28 of them new.
The WhatsApp and Groq parts are tested with recorded API answers, so they need your own keys to run live.
Steps: [docs/setup-new-features.md](docs/setup-new-features.md).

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
| Fix | **Ads were flagged as scams.** On real ads from my phone (Jio, Meesho, JioPC, Megashop ...) v4 flagged 7 of 13, because our training data had no ads, so "offer, cashback, free" meant scam. Wrote 75 training messages (58 ads, 14 scams that look like offers, 3 normal; `data/promo_train.csv`) and added 52 normal messages: **v5**. | Most of a real inbox is ads. |
| Fix | Company SMS links with the sender code in them (`0kb.in/PWALLA/...`, `gs.im/PUREIT/...`) are no longer a warning sign. Email addresses are not read as links. Text from company chats (RCS) and Google's spam box is removed from screenshots. | Found on real SMS. |
| Tested | **67 different real SMS from my own phone (75 screenshots).** First 20: 10 of 11 normal messages flagged at first, 1 of 11 after the fixes. The other 47 were split at random: 31 to find more problems, 16 kept aside as a clean test. All 47 after the fixes: ads flagged 1 of 24 (old version 12 of 24), normal messages 2 of 22 (old version 5 of 22). | Hand-written test sets are not enough. |
| Tested | **9 real scam screenshots from the internet** (news sites, Microsoft's security blog, CyberPeace): electricity bill, e-challan, India Post x2, KBC lottery in Hinglish, ICICI points, SBI YONO, PAN card APK, WhatsApp job. Tested once with the live app, nothing changed after it: **8 of 9 caught from the screenshot, 9 of 9 when typed.** | My phone had only 6 real scams. |

New results: [link check](#link-check-test-43-messages-with-links), [screenshot reading](#screenshot-test-21-screenshots),
[real SMS screenshots](#real-sms-test-67-messages-from-my-own-phone),
[real scam screenshots from the internet](#real-scam-screenshots-from-the-internet-9).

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
  `.bank.in` site as real (since 2025 RBI lets only banks register `.bank.in`). A link with a company
  SMS code in it (`0kb.in/PWALLA/...`) stays "unknown" but is not counted as a warning sign.

## Results

Test set: 100 messages (60 scams, 40 normal) written after the model was built, never used for tuning.
The live model is now **v5** (v1 data + 45 messages with links + 75 messages that are mostly ads + 52 normal messages).

| Method | Scams caught | False alarms on normal messages | F1 |
|---|---|---|---|
| Rules only | 35% | 0% | 0.52 |
| Model only | 97% | 22% | 0.91 |
| **Satark v5 (model + rules)** | **95%** | **8%** | **0.95** |
| Satark v4 (before the ads fix) | 97% | 5% | 0.97 |

- v5 is a bit worse on this written set. It misses 3 of 60 scams instead of 2: it now misses a fake
  "bank fraud team" asking for the 6 digit code (score 0.37) and a Hindi "guaranteed profit, limited
  seats, join now" message (0.36), and it now catches a Hinglish trading scam that v4 missed. It also
  has one more false alarm (a lost card confirmation). I did not tune anything on this set to fix that.
- I still made v5 live, because on real messages from my phone it cut false alarms on ads from
  7 of 13 to 0 of 13, and on the clean test from 5 of 11 to 1 of 11 (see the real SMS test).
- About 3 ms per message on a normal CPU.
- The model alone raises too many false alarms. Adding the rules cuts them from 22% to 8%.

![results](results/compare_v5_test.png)

### Link check test (43 messages with links)

`data/link_messages.csv`: 22 normal messages with real links (Amazon, Flipkart, IRCTC, Jio, Google Drive,
gov.in sites, a blog, arXiv ...) and 21 scams with fake links, in all 6 languages. Written before the link
check was built. None of them are in the training data (`data/link_train.csv` is separate).

| | Scams caught | False alarms |
|---|---|---|
| v1, 13 Dec code | 100% | **50%** (11 of 22) |
| v1 + new link check | 100% | 14% (3 of 22: unstop.com, arxiv.org, a github.io blog) |
| v4 + new link check | 100% | 0% |
| **v5 + link check (live)** | **100%** | **0%** |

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

### Real SMS test (67 messages from my own phone)

I sent 75 screenshots of my own SMS and company chats (RCS). Two files were sent twice and four show a
message that is already in another screenshot. Three screenshots are of the same PhonePe chat and all
show the same wallet update SMS, so I count them as one. That leaves 67 different messages: 6 real scams,
33 normal messages and 28 ads from real companies. The text is in `data/real_sms.csv` with names,
numbers, amounts and link codes replaced. 4 screenshots have private details (my full name, a family
member's number, a port code), so they are counted but not in the file.

| | Scams caught | Normal messages flagged | Ads flagged |
|---|---|---|---|
| First 20, first run (live app, v4) | 5 / 5 | **10 / 11** | 4 / 4 |
| Fix set: 31 new, after the fixes (v5) | - | 1 / 18 | 0 / 13 |
| **Clean test: 16 new (v5)** | **1 / 1** | **1 / 4** | **1 / 11** |
| Clean test with the old version (v4), only to compare | 1 / 1 | 2 / 4 | 5 / 11 |
| All 47 new after the fixes (fix set + clean test, v5) | 1 / 1 | 2 / 22 | 1 / 24 |
| All 47 new with the old version (v4) | 1 / 1 | 5 / 22 | 12 / 24 |
| 47 new + 9 real scams from the internet (v5) | 9 / 10 | 2 / 22 | 1 / 24 |

All numbers are for the screenshots, read with tesseract.js like the app does.

**First 20.** The first run found two problems:
1. The phone's own text was read from the screenshot. "Sender can't accept replies" matched the
   rule for "accept a request to receive money". The app now removes the phone's text (status bar,
   dates, sender ID, "Tap to load preview", "Sending with Jio" ...).
2. Real company links (acl.cc for Blue Dart, cred.club, nms.care for Netmeds, sdfx.in for
   Shadowfax, indusbk.in, tneu.in) were marked risky or unknown. They are now in the list.

After these two fixes: 5/5 scams, 1 of 11 normal and 3 of 4 ads flagged.

**How I split the rest.** The other 47 messages came later. Before running anything on the last two
batches, I split them at random (`results/real_sms_split.json`, seed 1712): half of them, plus the
13 from the second batch, went to a **fix set** that I looked at to find problems. The other half is
the **clean test**: I did not look at its results until all fixes were final, and then I ran it once.
The only new real scam (a Pi Network "verify your identity" message) was put in the clean test on
purpose, so that it has at least one scam. Ads and normal messages were split in equal shares and
messages from the same company were kept together.

**What the fix set showed** (first run with v4: 3 of 18 normal and 7 of 13 ads flagged):
1. Ads were the biggest problem. The model had never seen an ad, so "offer", "cashback", "free",
   "hurry" pointed to scam. I wrote 58 ads, 14 scams that look like offers and 3 normal messages
   (`data/promo_train.csv`, written from scratch, not copied from any screenshot) and trained v5 with
   them and the 52 normal messages from `data/normal_train_extra.csv`.
2. "pureit@aosmith.com" was read as a link to an unknown site. Email addresses are not links now.
3. Company SMS links often carry the sender code: `0kb.in/PWALLA/...`, `gs.im/PUREIT/...`, and in the
   first 20 `acl.cc/BLUDRT/...`, `nms.care/NTMED/...`. In the first 20 and the fix set, all 20 links
   like this were from real companies and none of the real scams had one. Such a link is still "unknown", but it is not
   counted as a warning sign any more. A bad link with a code is still bad (`sbi-kyc.top/SBIBNK/..`
   is fake).
4. Company chats (RCS) add "Unsubscribe to stop receiving messages", "Tap here to open file" and
   Google's own "Why this looks like spam" box. The app removes them.

**Clean test.** The scam was caught (Likely scam: risky link pi-kyc.net and an account block threat).
1 of 11 ads was flagged (BHIM cashback: "Hurry! ... start paying & start earning"). 1 of 4 normal
messages was flagged as Suspicious: PhonePe's "Important update on your Wallet ... Click to know more"
with links on phone.pe and phon.pe, which are not in my list. I had 3 screenshots of this chat, all
Suspicious, and they count as one message. Google Messages showed its own spam warning on this chat
too. I did not change anything after this run.

For plain SMS screenshots, reading had about 2% wrong characters in English, 4% in Hindi and 6% in
Kannada. Company chats with banner images add some junk words from the images.

### Real scam screenshots from the internet (9)

My phone had only 6 real scams, so I collected 9 more real scam screenshots that were posted online by
news sites, Microsoft's security blog and CyberPeace Foundation. I ran them once with the live version
(app 1.2, model v5) and did not change anything after that. The images are not in this repo, they
belong to those sites. `data/internet_scams.csv` has the text, the link to where each one came from,
and the scammer's numbers and link codes masked.

| Scam | Where | Screenshot | Typed |
|---|---|---|---|
| Electricity will be cut tonight, call the officer | iPhone SMS, [The Tech Outlook](https://www.thetechoutlook.com/wp-content/uploads/2022/11/eba41287-d558-442b-8588-33f89f33b688.jpg) | Likely scam | Likely scam |
| E-challan for speeding, pay at echallze.cc | iPhone SMS, [91mobiles](https://static.hub.91mobiles.com/wp-content/uploads/sites/9/2026/01/IMG_1721.jpg) | Likely scam | Likely scam |
| India Post: confirm your address in 12 hours | iMessage from an email id, [CyberPeace](https://cyberpeace.org/resources/blogs/factcheck-beware-fake-india-post-delivery-scam-alert) | Suspicious | Likely scam |
| India Post: update address at poinda.top | iPhone SMS, [Business Today](https://www.businesstoday.in/tech-today/trending/story/your-package-has-arrived-at-the-warehouse-iphone-user-gets-a-fake-india-post-message-heres-what-he-did-next-437195-2024-07-15) | Likely scam | Likely scam |
| KBC lottery: 25 lakh, call the "bank manager" (Hinglish) | WhatsApp, [IBTimes](https://data1.ibtimes.co.in/en/full/747758/fake-kbc-lottery-message-doing-rounds-whatsapp.jpg) | Likely scam | Likely scam |
| ICICI card points expire tomorrow (link hidden by Microsoft) | SMS, [Microsoft](https://www.microsoft.com/en-us/security/blog/wp-content/uploads/2022/09/Fig2-Text-message-with-malicious-link.jpg) | Suspicious | Suspicious |
| SBI YONO will be suspended, update PAN | SMS, [The PC Insider](https://www.thepcinsider.com/phishing-attack-case-study-protect-yourself/) | Likely scam | Likely scam |
| PAN card expired, open BANK.apk | WhatsApp image + APK file, [Microsoft](https://www.microsoft.com/en-us/security/blog/wp-content/uploads/2023/11/Figure-1.-A-fake-WhatsApp-message-sent-to-user-to-update-KYC-using-shared-APK-file-1-768x1428.jpg) | **no text read** | Likely scam |
| Earn 5000 rupees every day, hkj.buzz link | WhatsApp, [Times of India](https://static.toiimg.com/photo/imgsize-70536,msid-79775053/79775053.jpg) | Likely scam | Likely scam |

**8 of 9 caught from the screenshot, 9 of 9 when typed** (`results/internet_scams_test.json`;
typed: `python evaluate.py --test data/internet_scams.csv`).

What went wrong:
- The PAN card one is a blurry WhatsApp forward with small text on WhatsApp's pattern background.
  tesseract.js read no text at all, so there was nothing to check. Typed, it is caught (APK file,
  account block threat).
- In the first India Post screenshot the link was read as `http:/fiydc.infu/...` (the slashes became
  "f"), so the link check did not see it and the result dropped to Suspicious.
- In the SBI YONO screenshot the blue underlined link was not read at all. The text alone still made
  it Likely scam.
- The ICICI one has its link hidden by Microsoft, so only the text is left. Suspicious both ways.

Honest notes:
- All messages in `data/` were written by us, based on real scam patterns from news and bank advisories.
  The dev set (`data/dev_messages.csv`) was used for error analysis, so its numbers are optimistic.
  The test set (`data/test_messages.csv`) was written later and was not used to tune anything.
- Numbers per language are small (9-41 messages each). Hindi and Tamil had 1 false alarm each
  (a parent sending money for books).
- The link test set and the extra link / ad training messages were also written by us. The only real
  messages are the 67 from my phone and the 9 scam screenshots from the internet. Only 16 of the 67
  are a clean test, and only 6 of the 67 are scams, so there are 15 real scams in total. Still small.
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
it was replaced by **v4** (v1 data + `data/link_train.csv`), which keeps v1's numbers and fixes links,
and later that day by **v5** (+ ads and normal messages, see the real SMS test).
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
   with Adaption, then we retrain (`train.py --version v6` ...) and the app picks up the newest model.
   Since 1.3 the "Was this right?" answers feed the same loop (`pipeline/retrain_from_feedback.py`).

Scams change every month, so the model has to keep changing too. That is the whole idea behind this loop.

## Run it locally

```bash
pip install -r requirements.txt
cp .env.example .env              # every key is optional, see the comments in the file
python train.py --extra data/link_train.csv data/promo_train.csv data/normal_train_extra.csv --version v5   # the live model (~10 s)
python evaluate.py                # results on the test set -> results/
uvicorn app.main:app --reload     # open http://localhost:8000
pytest -q                         # basic tests
```

## Deploy

Any host that runs Docker works.

- **Render:** New → Blueprint → pick this repo (`render.yaml`). Add `ADAPTION_API_KEY` in the dashboard.
  For the database, voice notes and the WhatsApp bot add `DATABASE_URL`, `GROQ_API_KEY` and the
  `WHATSAPP_*` values, see [docs/setup-new-features.md](docs/setup-new-features.md).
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

## Retrain from "Was this right?"

```bash
python pipeline/retrain_from_feedback.py pull --url https://<your-app> --token <ADMIN_TOKEN>
# open data/feedback/review_<date>.csv, put 1 in "keep" for good rows, fix labels, remove names and numbers
python pipeline/retrain_from_feedback.py apply data/feedback/review_<date>.csv --url https://<your-app> --token <ADMIN_TOKEN>
```

The review files are not pushed to GitHub. People agreed to let Satark learn from their message, not to publish it.

## Project layout

```
app/          FastAPI server, model wrapper, rules, link check, advice text, Adaption explainer, frontend
data/         seed (train), dev and test messages, link test set and link training messages
model/        trained models (joblib) + info json
pipeline/     Adaption data scripts (translate, invent, adapt from reports), retrain from feedback
experiments/  how the 0.6 / 0.4 mix and thresholds were picked (cross validation), OCR test
results/      evaluation json + charts
tests/        pytest
docs/         screenshots and sample chat screenshots to try
```

## Privacy

- Messages are not stored when you check them. Only a count goes in the database (answer, scam type, language, website or WhatsApp) for the trends page.
- Screenshots are read inside the browser. Only the text is sent to the server, same as pasting.
  Screenshots sent to the WhatsApp bot are read on the server and thrown away.
- Voice typing uses the browser's own speech service (Google in Chrome). Satark only gets the text.
- Voice notes go to Groq to get the words. The audio is not kept.
- A message is saved only if you press "Report" or "Was this right? No" and tick the consent box.
- The WhatsApp bot does not save phone numbers. The complaint helper stays on the phone.
- Full page: [/privacy](https://satark-c3vi.onrender.com/privacy) (also the privacy policy URL for the Meta app).

## Limits

- It is a second opinion, not a guarantee. When in doubt, don't pay and call 1930.
- Telugu screenshots are not read well yet (see the screenshot test).
- A blurry screenshot (forwarded many times on WhatsApp) may not be read at all. Then paste the text.
- The link check only reads the link. It does not open it, so a brand new scam site with a
  plain name shows as "unknown", not "fake".
- A real bank SMS that says "pay immediately" and uses a payment link I don't know (BillDesk,
  app links) can still be flagged, like the IndusInd one in the real SMS test. Same for PhonePe's
  wallet SMS and some cashback ads.
- v5 misses a few more short written scams than v4 (95% vs 97% on the test set), because some scams
  use the same words as ads. Next step is more real scams for training, not more written ones.
- Without `DATABASE_URL`, reports, feedback and trends are in a local file that resets when Render restarts.
- The WhatsApp bot uses Meta's test number until a real number is added. The test number only answers
  up to 5 phone numbers that are added in the Meta dashboard.
- The trends page shows what people checked on Satark, not all scams in India. With few users it says little.
- A QR code is read only when the screenshot is clear and the QR is not cut off.
- Next: a real number for the WhatsApp bot, and more real messages for testing.

Made by Satyajeet Kumar, IISc Bengaluru.
