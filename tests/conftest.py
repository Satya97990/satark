import os
import tempfile

# Tests must not use the internet, a real database or real keys, even if a .env file
# with keys is on the laptop. main.py reads .env with setdefault, so empty values here win.
os.environ["LINK_REPUTATION"] = "0"
os.environ["SQLITE_PATH"] = os.path.join(tempfile.mkdtemp(prefix="satark_test_"), "satark.db")
for key in ["DATABASE_URL", "GROQ_API_KEY", "GSB_API_KEY", "ADAPTION_API_KEY", "ADMIN_TOKEN", "WHATSAPP_TOKEN",
            "WHATSAPP_PHONE_NUMBER_ID", "WHATSAPP_VERIFY_TOKEN", "WHATSAPP_APP_SECRET", "WHATSAPP_DISPLAY_NUMBER"]:
    os.environ[key] = ""
