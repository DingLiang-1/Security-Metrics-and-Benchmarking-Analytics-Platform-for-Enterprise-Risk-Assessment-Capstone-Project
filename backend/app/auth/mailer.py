import os, ssl, smtplib
from email.message import EmailMessage

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "465"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME")      
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")     
MAIL_FROM = os.getenv("MAIL_FROM", SMTP_USERNAME)
MAIL_FROM_NAME = os.getenv("MAIL_FROM_NAME", "Your App")

def _build_message(to_email: str, reset_url: str) -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = "Reset your password"
    msg["From"] = f"{MAIL_FROM_NAME} <{MAIL_FROM}>"
    msg["To"] = to_email
    msg.set_content(f"Reset link (valid 45 min): {reset_url}")
    msg.add_alternative(
        f'<p>Reset link (valid 45 min): <a href="{reset_url}">{reset_url}</a></p>',
        subtype="html",
    )
    return msg

def send_reset_email(to_email: str, reset_url: str):
    # Fallback for local dev if creds missing
    if not (SMTP_USERNAME and SMTP_PASSWORD):
        print(f"[DEV][PasswordReset] to={to_email}\n  {reset_url}\n")
        return

    msg = _build_message(to_email, reset_url)
    ctx = ssl.create_default_context()
    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=ctx) as s:
        s.login(SMTP_USERNAME, SMTP_PASSWORD)
        s.send_message(msg)
