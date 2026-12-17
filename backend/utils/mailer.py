import json
import smtplib
import urllib.error
import urllib.request
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from flask import current_app


def send_email(
    to_email: str,
    subject: str,
    html_body: str,
    text_body: str | None = None,
    attachment_path: str | None = None,
) -> bool:
    if not to_email:
        return False

    cfg = current_app.config
    msg = MIMEMultipart("mixed")
    msg["Subject"] = subject
    msg["From"] = cfg.get("MAIL_DEFAULT_SENDER", "noreply@trekking.local")
    msg["To"] = to_email

    alt_part = MIMEMultipart("alternative")
    if text_body:
        alt_part.attach(MIMEText(text_body, "plain", "utf-8"))
    alt_part.attach(MIMEText(html_body, "html", "utf-8"))
    msg.attach(alt_part)

    if attachment_path:
        path = Path(attachment_path)
        if path.is_file():
            part = MIMEApplication(path.read_bytes(), Name=path.name)
            part["Content-Disposition"] = f'attachment; filename="{path.name}"'
            msg.attach(part)

    host = cfg.get("SMTP_HOST", "localhost")
    port = int(cfg.get("SMTP_PORT", 1025))
    smtp_user = cfg.get("SMTP_USER", "")
    smtp_password = cfg.get("SMTP_PASSWORD", "")
    use_tls = bool(cfg.get("SMTP_USE_TLS", False))

    try:
        with smtplib.SMTP(host, port, timeout=10) as server:
            if use_tls:
                server.starttls()
            if smtp_user and smtp_password:
                server.login(smtp_user, smtp_password)
            server.sendmail(msg["From"], [to_email], msg.as_string())
        return True
    except Exception as exc:
        current_app.logger.warning("SMTP delivery failed for %s: %s", to_email, exc)
        return False


def send_gchat_message(text: str) -> bool:
    webhook_url = (current_app.config.get("GCHAT_WEBHOOK_URL") or "").strip()
    if not webhook_url or not text:
        return False

    payload = json.dumps({"text": text}).encode("utf-8")
    req = urllib.request.Request(
        webhook_url,
        data=payload,
        headers={"Content-Type": "application/json; charset=UTF-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return 200 <= resp.status < 300
    except (urllib.error.URLError, OSError) as exc:
        current_app.logger.warning("Google Chat webhook delivery failed: %s", exc)
        return False
