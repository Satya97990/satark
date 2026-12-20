# Switching on the 1.3 features

Each feature needs its own key. Without a key the feature is just hidden, the rest of Satark works.
All keys go in Render: **Dashboard → satark → Environment → Add environment variable → Save**.
Render then deploys again (2-4 minutes). After that, open
https://satark-c3vi.onrender.com/health to see what is switched on.

| Feature | Key(s) | Time |
|---|---|---|
| Database (feedback, reports, trends survive restarts) | `DATABASE_URL` | 5 min |
| Voice notes and call recordings | `GROQ_API_KEY` | 2 min |
| WhatsApp bot | `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_APP_SECRET`, `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_DISPLAY_NUMBER` | 30 min |
| Google Safe Browsing in the link check (optional) | `GSB_API_KEY` | 5 min |

QR check, the phishing lists, website age, the complaint helper, "Was this right?" and the trends page
need no key.

## 1. Database (Neon, free)

1. Sign up at https://neon.tech (free plan) and create a project. Pick the region closest to the
   Render service (Render shows it under the service name).
2. On the project page click **Connect** and copy the connection string.
   It looks like `postgresql://user:password@ep-xxxx.region.aws.neon.tech/neondb?sslmode=require`.
3. In Render add `DATABASE_URL` = that string.
4. `/health` should now say `"db": "postgres"`. If it says `sqlite (postgres failed: ...)`, the string is
   wrong. Satark still works then, it just keeps the data in a local file until the next restart.

Satark makes its tables by itself on the first start.

## 2. Voice notes (Groq, free)

1. Sign in at https://console.groq.com, open **API Keys**, click **Create API Key**, copy it.
2. In Render add `GROQ_API_KEY` = the key.
3. `/health` should say `"voice_notes": true`, and the home page shows **Voice note or call recording**.

Satark allows 6 voice notes a minute per person and 300 a day for the whole app
(`ASR_PER_MIN`, `ASR_PER_DAY`), so the free Groq limits are not used up.

## 3. WhatsApp bot (Meta, free test number)

1. Go to https://developers.facebook.com/apps and click **Create App**. Give it a name (Satark),
   pick the use case **Connect with customers through WhatsApp**, pick or create a business portfolio,
   and create the app.
2. Click **Start using the API**. On **API Setup**:
   - Meta gives you a free **test phone number**. Copy its **Phone number ID** (not the account ID).
   - In the **To** field add your own WhatsApp number (and up to 4 more, e.g. teammates or judges).
     Each number gets a code on WhatsApp to confirm. The test number only answers these numbers.
   - Click **Generate access token** and copy it. This token works for about a day, it is fine for a
     first test (step 6 makes a permanent one).
3. **App settings → Basic**: click **Show** next to **App secret** and copy it. Also put
   `https://satark-c3vi.onrender.com/privacy` in **Privacy Policy URL** and save.
4. In Render add:
   - `WHATSAPP_TOKEN` = the access token
   - `WHATSAPP_PHONE_NUMBER_ID` = the Phone number ID
   - `WHATSAPP_APP_SECRET` = the app secret
   - `WHATSAPP_VERIFY_TOKEN` = any long random text you make up (if you used the Blueprint, Render
     already made one, copy it)
   - `WHATSAPP_DISPLAY_NUMBER` = the test number in digits with country code, e.g. `15551234567`
     (shown on the home page)

   Wait for the deploy. `/health` should say `"whatsapp": true`.
5. Back on Meta, open **WhatsApp → Configuration**. Open the site once first so Render is awake. Then:
   - **Callback URL**: `https://satark-c3vi.onrender.com/webhook/whatsapp`
   - **Verify token**: the same text as `WHATSAPP_VERIFY_TOKEN`
   - Click **Verify and save**, then under **Webhook fields** subscribe to **messages**.
6. Switch the app to **Live** (**Publish**, or **App Mode** in App settings → Basic). Meta may not send
   real messages to an app that is still in development mode. This needs the privacy policy URL from
   step 3, no app review.
7. Send "hi" from your phone to the test number. Satark answers with a welcome message.
   Then forward a scam SMS, a screenshot or a voice note.

**Permanent token** (the one from step 2 stops working after a day):
Business settings (business.facebook.com/settings) → **System users** → **Add** (admin) →
**Assign assets**: the app (Manage app) and the WhatsApp account (Manage WhatsApp Business accounts) →
**Generate token** with the permissions `whatsapp_business_messaging` and `whatsapp_business_management`,
expiry **Never**. Put it in `WHATSAPP_TOKEN` instead of the old one.

**Anyone can message it** only after you add a real phone number (one that is not on the normal
WhatsApp app) in **API Setup → Add phone number**. For a demo the test number is enough.

Things to know:
- Render's free plan sleeps after 15 minutes. The first WhatsApp message after a break can take
  about 30-50 seconds to get an answer. The keep-awake GitHub job helps.
- The bot does not save phone numbers. A number is kept in memory for up to a day so the
  Yes / No buttons work.

## 4. Google Safe Browsing (optional)

1. In https://console.cloud.google.com create a project, open **APIs & Services → Library**,
   enable **Safe Browsing API**.
2. **APIs & Services → Credentials → Create credentials → API key**. Copy it.
3. In Render add `GSB_API_KEY` = the key. `/health` should show `"safe_browsing": true` under `links`.

The Safe Browsing API is free for non-commercial use, which Satark is.
The OpenPhish community feed is also free for non-commercial use. phishunt.io lists are CC0.

## 5. Retraining from "Was this right?"

You need `ADMIN_TOKEN` from Render (Environment tab).

```bash
python pipeline/retrain_from_feedback.py pull --url https://satark-c3vi.onrender.com --token <ADMIN_TOKEN>
```

Open `data/feedback/review_<date>.csv`. For every row put 1 in `keep` if the label is right,
fix `label` if not (`safe` or a scam type from `train.py`), and remove names and numbers.
Leave `keep` empty for anything you are not sure about. Then:

```bash
python pipeline/retrain_from_feedback.py apply data/feedback/review_<date>.csv --url https://satark-c3vi.onrender.com --token <ADMIN_TOKEN>
```

It trains the next model (v6, v7 ...), tests the old and the new model on the same test files and
deletes the new one if it is worse. If it is kept, commit `model/satark_vN.*` and push.
Render deploys it and the server loads the newest model.

Don't push `data/feedback/` or `data/feedback_train.csv` (they are in `.gitignore`).
