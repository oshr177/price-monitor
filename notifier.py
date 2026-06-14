"""Notify on price changes. Console output always; email is optional.

Email credentials are read ONLY from environment variables, never stored in
config or code:
    SMTP_HOST, SMTP_PORT (default 587), SMTP_USER, SMTP_PASS
"""
import os
import smtplib
import logging
from email.message import EmailMessage

logger = logging.getLogger(__name__)


def notify_console(alerts):
    for a in alerts:
        arrow = "DOWN" if a["new"] < a["old"] else "UP"
        print(f"  [{arrow} {a['change_pct']}%] {a['product']}: {a['old']} -> {a['new']}")
        print(f"        {a['url']}")


def notify_email(alerts, email_settings):
    """Send one summary email if SMTP env vars and a recipient are configured."""
    host = os.environ.get("SMTP_HOST")
    port = int(os.environ.get("SMTP_PORT", "587"))
    user = os.environ.get("SMTP_USER")
    password = os.environ.get("SMTP_PASS")
    recipient = email_settings.get("to")
    sender = email_settings.get("from") or user

    if not all([host, user, password, recipient]):
        logger.info("Email not configured; skipping (set SMTP_* env vars and email.to in config).")
        return

    lines = []
    for a in alerts:
        verb = "dropped" if a["new"] < a["old"] else "rose"
        lines.append(f"{a['product']} {verb} {a['change_pct']}%: {a['old']} -> {a['new']}\n{a['url']}")

    msg = EmailMessage()
    msg["Subject"] = f"Price alert: {len(alerts)} change(s) detected"
    msg["From"] = sender
    msg["To"] = recipient
    msg.set_content("\n\n".join(lines))

    with smtplib.SMTP(host, port) as server:
        server.starttls()
        server.login(user, password)
        server.send_message(msg)
    logger.info("Sent email alert to %s", recipient)
