# Satark - Sach ya scam?

Satark checks if a message is a scam. Paste an SMS or WhatsApp message, or write what a caller said.
In about a second you get a clear answer, the warning signs highlighted in the message,
and what to do next. It answers in the language of the message: English, Hinglish, Hindi,
Kannada, Tamil or Telugu.

Built for **Rack It Up 2026** (theme: AI for Everyday India).

**Live app:** https://satark-c3vi.onrender.com (free plan: the first load after a break can take ~30 s)

**Demo video (3 min):** https://www.loom.com/share/44cb2fe691d145e18d2ed5cdf8b4c255

<img src="docs/result_hindi.png" width="360" alt="Satark marks a Hindi digital arrest message as a scam">

## Why

- Indians lost about Rs 22,495 crore to cyber fraud in 2025 (MHA reply in Parliament).
- Over 5 lakh suspected fraud calls and messages were reported on the government's Chakshu portal in 2025.
- Most of these scams follow a few patterns: fake police ("digital arrest"), fake KYC, fake parcels,
  task jobs, UPI refund tricks. People just need a quick second opinion before they pay.

## How it works

```
message ──► language detection (script based, 6 languages)
        ├─► ML model: tf-idf (char + word n-grams) + logistic regression  ──┐
        └─► red flag rules (asks OTP/PIN, arrest threat, fee to get prize…) ─┴─► score = 0.6 model + 0.4 rules
                                                                                 │
                       scam / suspicious / safe  +  scam type  +  highlighted words
                                                                                 │
             Adaption LLM writes a 2-line explanation in the user's language (only for scam/suspicious)
             Fixed, hand-checked steps: don't pay, report on Chakshu, call 1930 if money is lost
```

- Two small models: one decides scam vs safe, one guesses the scam type (10 types).
- Char n-grams work for every script, so one model covers all languages. It runs on CPU in about 2 ms.
- The LLM never writes phone numbers or links. Helpline steps are fixed text in `app/advice.py`.
- If there is no Adaption key or the call fails, the app still works with rule based explanations.

## Results

Test set: 100 messages (60 scams, 40 normal) written after the model was built, never used for tuning.

| Method | Scams caught | False alarms on normal messages | F1 |
|---|---|---|---|
| Rules only | 33% | 0% | 0.50 |
| Model only | 98% | 20% | 0.93 |
| **Satark (model + rules)** | **97%** | **5%** | **0.97** |

- Scam type correct for 98% of flagged scams.
- About 2 ms per message on a normal CPU.
- The model alone raises too many false alarms. Adding the rules cuts them from 20% to 5%.

![results](results/compare_v1_test.png)

Honest notes:
- All messages in `data/` were written by us, based on real scam patterns from news and bank advisories.
  The dev set (`data/dev_messages.csv`) was used for error analysis, so its numbers are optimistic.
  The test set (`data/test_messages.csv`) was written later and was not used to tune anything.
- Numbers per language are small (9-41 messages each). Hindi and Tamil had 1 false alarm each
  (a parent sending money for books).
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

| | v1 (live) | v3 |
|---|---|---|
| Scams caught | 97% | 100% |
| False alarms | 5% | 12% |
| F1 | 0.967 | 0.960 |
| Scam type right | 98% | 97% |

v3 catches every scam, but it flags 5 of 40 normal messages. Four of them are the same
"parent sent Rs 3,000 for books" message in four languages, all just above 0.35.
People stop trusting a checker that cries wolf, so **v1 stays live**.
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
python train.py                   # trains model/satark_v1.joblib (~10 s)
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
app/          FastAPI server, model wrapper, rules, advice text, Adaption explainer, frontend
data/         seed (train), dev and test messages
model/        trained models (joblib) + info json
pipeline/     Adaption data scripts (translate, invent, adapt from reports)
experiments/  how the 0.6 / 0.4 mix and thresholds were picked (cross validation)
results/      evaluation json + charts
tests/        pytest
```

## Privacy

- Messages are not stored when you check them. Only a counter goes up.
- A message is saved only if you press "Report" and tick the consent box.

## Limits

- It is a second opinion, not a guarantee. When in doubt, don't pay and call 1930.
- Text only for now. Screenshots, voice notes and a WhatsApp bot are next.

Made by Satyajeet Kumar, IISc Bengaluru.
