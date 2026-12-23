import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    HOST = os.environ.get("HOST", "127.0.0.1")
    PORT = int(os.environ.get("PORT", 5050))
    STORE_ID = os.environ.get("STORE_ID", "STR-001")

    # Everything below is optional. Leave it empty and that feature stays off.
    ESP_IP = os.environ.get("ESP_IP", "")
    SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
    SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")
    MAIL_SENDER = os.environ.get("MAIL_SENDER", "")
    ALERT_EMAIL = os.environ.get("ALERT_EMAIL", "")
    GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")
