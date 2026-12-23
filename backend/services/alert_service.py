"""Optional outside notifications for incidents: Supabase, email, ESP alarm."""
import logging
import smtplib
import threading
import time
from email.message import EmailMessage

import requests

from config import Config

logger = logging.getLogger(__name__)
REPEAT_SECONDS = 300
_last_sent = {}


def notify(incident):
    """Runs in the background, so a slow network never blocks the engine."""
    threading.Thread(target=_notify, args=(incident,), daemon=True).start()


def _notify(incident):
    _try("Supabase", _save, incident)
    kind = incident["type"]
    if time.time() - _last_sent.get(kind, 0) < REPEAT_SECONDS:
        return
    _last_sent[kind] = time.time()
    _try("Email", _email, incident)
    _try("ESP alarm", _alarm, incident)


def _try(name, action, incident):
    try:
        action(incident)
    except Exception as e:
        logger.error("%s notification failed: %s", name, e)


def _save(incident):
    if not (Config.SUPABASE_URL and Config.SUPABASE_KEY):
        return
    requests.post(
        f"{Config.SUPABASE_URL}/rest/v1/logs", timeout=5,
        headers={"apikey": Config.SUPABASE_KEY, "Prefer": "return=minimal",
                 "Authorization": f"Bearer {Config.SUPABASE_KEY}"},
        json={"event": incident["type"], "details": incident},
    ).raise_for_status()


def _email(incident):
    if not (Config.MAIL_SENDER and Config.ALERT_EMAIL and Config.GMAIL_APP_PASSWORD):
        return
    msg = EmailMessage()
    msg["Subject"] = f"Watchr: please check {incident['type'].replace('_', ' ').lower()}"
    msg["From"], msg["To"] = Config.MAIL_SENDER, Config.ALERT_EMAIL
    msg.set_content(
        f"Store: {Config.STORE_ID}\nTime: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"Event: {incident['type']}\nScore: {incident.get('score')}\n"
        f"Clip: {incident.get('clip')}\n\n"
        "This is an automatic flag. Please check the clip before acting.")
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as server:
        server.starttls()
        server.login(Config.MAIL_SENDER, Config.GMAIL_APP_PASSWORD)
        server.send_message(msg)


def _alarm(incident):
    if Config.ESP_IP:
        requests.get(f"{Config.ESP_IP}/alert", params={"type": incident["type"]}, timeout=3)
