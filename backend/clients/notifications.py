"""Outbound email transport."""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from core.config import SMTP_SERVER, SMTP_PORT, SMTP_USER, SMTP_PASS


def send_email(to_email, subject, body):
    if not SMTP_USER or not SMTP_PASS:
        print(f"[LOG] SMTP credentials missing. Mocking email to {to_email}")
        return False
    try:
        msg = MIMEMultipart()
        msg["From"] = SMTP_USER
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SMTP_USER, SMTP_PASS)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        print(f"Email Error: {e}")
        return False
