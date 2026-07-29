"""
email_service.py
Sends transactional emails (application submitted / approved / rejected)
using SMTP via Python's built-in smtplib. Configure MAIL_* variables in .env.
"""

import smtplib
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from config import get_config

Config = get_config()
logger = logging.getLogger(__name__)


def _send_email(to_email, subject, html_body):
    if not Config.MAIL_USERNAME or not Config.MAIL_PASSWORD:
        logger.warning(
            "MAIL_USERNAME/MAIL_PASSWORD not configured. Skipping email to %s (subject: %s).",
            to_email,
            subject,
        )
        return False

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = Config.MAIL_DEFAULT_SENDER
    msg["To"] = to_email
    msg.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP(Config.MAIL_SERVER, Config.MAIL_PORT) as server:
            if Config.MAIL_USE_TLS:
                server.starttls()
            server.login(Config.MAIL_USERNAME, Config.MAIL_PASSWORD)
            server.sendmail(Config.MAIL_DEFAULT_SENDER, to_email, msg.as_string())
        logger.info("Email sent to %s: %s", to_email, subject)
        return True
    except Exception as exc:
        logger.error("Failed to send email to %s: %s", to_email, exc)
        return False


def _wrap_template(title, message_html):
    return f"""
    <div style="font-family:Arial,Helvetica,sans-serif;max-width:560px;margin:0 auto;
                border:1px solid #e2e8f0;border-radius:10px;overflow:hidden;">
      <div style="background:#2563eb;color:#ffffff;padding:20px 24px;">
        <h2 style="margin:0;font-size:20px;">{Config.APP_NAME}</h2>
      </div>
      <div style="padding:24px;color:#1e293b;">
        <h3 style="margin-top:0;">{title}</h3>
        {message_html}
        <p style="margin-top:24px;color:#64748b;font-size:12px;">
          This is an automated message, please do not reply directly to this email.
        </p>
      </div>
    </div>
    """


def send_application_submitted_email(to_email, full_name, application_id):
    body = _wrap_template(
        "Application Submitted Successfully",
        f"""
        <p>Dear {full_name},</p>
        <p>Your bus pass application (ID: <b>{application_id}</b>) has been received and
        is currently <b>pending review</b>. You will be notified once it has been processed.</p>
        """,
    )
    return _send_email(to_email, "Bus Pass Application Submitted", body)


def send_application_approved_email(to_email, full_name, pass_number):
    body = _wrap_template(
        "Application Approved 🎉",
        f"""
        <p>Dear {full_name},</p>
        <p>Congratulations! Your bus pass application has been <b>approved</b>.</p>
        <p>Your Pass Number: <b>{pass_number}</b></p>
        <p>You can now log in to your dashboard to download your bus pass PDF.</p>
        """,
    )
    return _send_email(to_email, "Bus Pass Approved", body)


def send_application_rejected_email(to_email, full_name, remarks=""):
    reason = f"<p><b>Reason:</b> {remarks}</p>" if remarks else ""
    body = _wrap_template(
        "Application Rejected",
        f"""
        <p>Dear {full_name},</p>
        <p>We regret to inform you that your bus pass application has been <b>rejected</b>.</p>
        {reason}
        <p>You may correct the issue and re-apply from your dashboard.</p>
        """,
    )
    return _send_email(to_email, "Bus Pass Application Rejected", body)
