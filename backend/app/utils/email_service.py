"""SMTP Email Delivery Service for DataDoctor AI."""
from __future__ import annotations

import asyncio
import html
import smtplib
from email.message import EmailMessage

from ..config import get_settings


def _send_smtp_sync(to_email: str, subject: str, text_body: str, html_body: str) -> None:
    settings = get_settings()
    from_email = settings.SMTP_FROM_EMAIL or settings.SMTP_USERNAME

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{settings.SMTP_FROM_NAME} <{from_email}>"
    msg["To"] = to_email
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")

    if settings.SMTP_PORT == 465:
        with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=20) as server:
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.send_message(msg)
    else:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=20) as server:
            server.ehlo()
            if settings.SMTP_USE_TLS:
                server.starttls()
                server.ehlo()
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.send_message(msg)


async def send_password_reset_email(to_email: str, user_name: str, reset_token: str) -> None:
    settings = get_settings()
    reset_url = f"{settings.FRONTEND_URL.rstrip('/')}/forgot-password?token={reset_token}"
    safe_name = html.escape(user_name or "there")
    safe_token = html.escape(reset_token)
    safe_url = html.escape(reset_url)

    subject = "DataDoctor AI — Password Reset Request"
    text_body = (
        f"Hello {user_name or 'there'},\n\n"
        f"We received a request to reset your DataDoctor AI password.\n\n"
        f"Reset Link (valid for 30 minutes):\n{reset_url}\n\n"
        f"Or enter this reset token manually:\n{reset_token}\n\n"
        f"If you did not request this, you can safely ignore this email.\n\n"
        f"— DataDoctor AI (Your Intelligent Data Health Assistant)\n"
    )
    html_body = f"""<!DOCTYPE html>
<html>
<body style="font-family: Inter, Segoe UI, Arial, sans-serif; background: #F5F7FB; padding: 24px; color: #101B35;">
  <div style="max-width: 560px; margin: 0 auto; background: #FFFFFF; border-radius: 16px; overflow: hidden; border: 1px solid #E2E8F0;">
    <div style="background: linear-gradient(135deg, #101B35, #2563EB); padding: 24px 28px; color: #FFFFFF;">
      <h1 style="margin: 0; font-size: 20px;">DataDoctor AI</h1>
      <p style="margin: 4px 0 0; font-size: 12px; color: #CBD5E1;">Your Intelligent Data Health Assistant</p>
    </div>
    <div style="padding: 28px;">
      <p style="margin-top: 0;">Hello <strong>{safe_name}</strong>,</p>
      <p style="line-height: 1.6; color: #334155;">
        We received a request to reset the password for your DataDoctor AI account. Click the button below to choose a new password (valid for <strong>30 minutes</strong>):
      </p>
      <p style="margin: 24px 0; text-align: center;">
        <a href="{safe_url}" style="display: inline-block; background: #2563EB; color: #FFFFFF; text-decoration: none; font-weight: 600; padding: 12px 24px; border-radius: 10px;">
          Reset Password
        </a>
      </p>
      <p style="font-size: 13px; color: #475569;">Or copy and paste this reset token into the reset form:</p>
      <div style="background: #F1F5F9; border: 1px solid #CBD5E1; border-radius: 8px; padding: 10px 14px; font-family: monospace; font-size: 13px; word-break: break-all;">
        {safe_token}
      </div>
      <p style="margin-top: 20px; font-size: 12px; color: #64748B;">
        If you did not request a password reset, you can safely ignore this email.
      </p>
    </div>
  </div>
</body>
</html>"""

    await asyncio.to_thread(_send_smtp_sync, to_email, subject, text_body, html_body)
