"""HTTPS transactional email delivery service for StyleSense password recovery."""

from __future__ import annotations

from dataclasses import dataclass
import html
import logging
from typing import Any, Protocol

import httpx

from app.config import settings

logger = logging.getLogger("stylesense.email")

BREVO_EMAIL_ENDPOINT = "https://api.brevo.com/v3/smtp/email"
RESEND_EMAIL_ENDPOINT = "https://api.resend.com/emails"


class EmailDeliveryError(Exception):
    """Base error raised when transactional email delivery fails or is unconfigured."""


class EmailNotConfiguredError(EmailDeliveryError):
    """Raised when required email provider credentials or sender address are missing."""


class EmailTimeoutError(EmailDeliveryError):
    """Raised when the upstream email provider request times out."""


class EmailInvocationError(EmailDeliveryError):
    """Raised when the upstream email provider rejects or fails to send the email."""


@dataclass(frozen=True, slots=True)
class EmailSendResult:
    """Safe confirmation metadata for an accepted transactional email."""

    provider: str
    message_id: str | None = None


class EmailServiceProtocol(Protocol):
    """Contract for sending transactional password recovery emails."""

    def is_configured(self) -> bool: ...

    def send_password_reset_email(
        self,
        *,
        to_email: str,
        reset_url: str,
        expires_in_minutes: int,
        recipient_name: str | None = None,
    ) -> EmailSendResult: ...


def build_password_reset_email_content(
    *,
    reset_url: str,
    expires_in_minutes: int,
) -> tuple[str, str, str]:
    """Render subject, HTML body, and plain-text body using StyleSense visual identity."""
    subject = "Reset your StyleSense password"
    escaped_url = html.escape(reset_url, quote=True)
    ttl = int(expires_in_minutes)

    text_body = (
        "Reset your password\n\n"
        "We received a request to reset the password associated with your StyleSense account.\n\n"
        f"Reset My Password: {reset_url}\n\n"
        f"This link will expire in {ttl} minutes and can only be used once.\n\n"
        "If you did not request a password reset, you can safely ignore this email — your password will remain unchanged.\n\n"
        "StyleSense — Curated Wardrobe & Styling Assistant"
    )

    html_body = f"""<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{subject}</title>
  </head>
  <body style="margin:0;padding:0;background-color:#F7F5EE;font-family:'DM Sans',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;color:#232B1F;">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background-color:#F7F5EE;padding:32px 16px;">
      <tr>
        <td align="center">
          <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;background-color:#FFFFFF;border:1px solid #D4DACB;border-radius:12px;overflow:hidden;">
            <tr>
              <td style="background-color:#4A5D41;padding:20px 28px;">
                <p style="margin:0;font-size:12px;letter-spacing:0.12em;text-transform:uppercase;color:#DCE4D3;font-weight:600;">
                  STYLESENSE ACCOUNT SECURITY
                </p>
                <p style="margin:6px 0 0 0;font-family:Georgia,'Times New Roman',serif;font-size:22px;color:#FBF9F4;font-weight:600;">
                  StyleSense
                </p>
              </td>
            </tr>
            <tr>
              <td style="padding:28px;">
                <h1 style="margin:0 0 12px 0;font-family:Georgia,'Times New Roman',serif;font-size:24px;line-height:1.25;color:#232B1F;">
                  Reset your password
                </h1>
                <p style="margin:0 0 16px 0;font-size:15px;line-height:1.6;color:#465041;">
                  We received a request to reset the password associated with your StyleSense account.
                </p>
                <p style="margin:0 0 24px 0;font-size:15px;line-height:1.6;color:#465041;">
                  Use the button below to create a new password.
                </p>
                <table role="presentation" cellpadding="0" cellspacing="0" style="margin:0 0 24px 0;">
                  <tr>
                    <td style="border-radius:8px;background-color:#4A5D41;">
                      <a href="{escaped_url}" target="_blank" rel="noopener noreferrer" style="display:inline-block;padding:13px 26px;font-size:15px;font-weight:600;color:#FBF9F4;text-decoration:none;">
                        Reset My Password
                      </a>
                    </td>
                  </tr>
                </table>
                <p style="margin:0 0 16px 0;font-size:13px;line-height:1.5;color:#55694C;font-weight:600;">
                  For your security, this link expires in {ttl} minutes and can only be used once.
                </p>
                <div style="margin:0 0 20px 0;padding:12px 14px;background-color:#F7F5EE;border:1px solid #E3E5DB;border-radius:8px;">
                  <p style="margin:0 0 6px 0;font-size:12px;color:#5A6455;font-weight:600;">
                    Or copy and paste this link into your browser:
                  </p>
                  <p style="margin:0;font-size:12px;line-height:1.45;word-break:break-all;color:#4A5D41;">
                    {escaped_url}
                  </p>
                </div>
                <p style="margin:0;font-size:13px;line-height:1.55;color:#5A6455;">
                  If you did not request a password reset, you can safely ignore this email. No changes will be made to your account.
                </p>
              </td>
            </tr>
            <tr>
              <td style="padding:16px 28px;background-color:#F5F3EA;border-top:1px solid #E3E5DB;">
                <p style="margin:0;font-size:12px;color:#6C7667;">
                  StyleSense · Curated Wardrobe &amp; Styling Intelligence
                </p>
              </td>
            </tr>
          </table>
        </td>
      </tr>
    </table>
  </body>
</html>
"""
    return subject, html_body, text_body


class TransactionalEmailService:
    """Environment-driven HTTPS transactional email sender (Brevo default, Resend optional)."""

    def __init__(
        self,
        *,
        provider: str | None = None,
        api_key: str | None = None,
        from_address: str | None = None,
        from_name: str | None = None,
        timeout_seconds: float | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.provider = (
            (provider if provider is not None else settings.email_provider) or "brevo"
        ).strip().lower()
        self.api_key = (
            api_key if api_key is not None else settings.resolved_email_api_key
        ).strip()
        self.from_address = (
            from_address if from_address is not None else settings.email_from_address
        ).strip()
        self.from_name = (
            (from_name if from_name is not None else settings.email_from_name) or "StyleSense"
        ).strip()
        self.timeout_seconds = (
            timeout_seconds if timeout_seconds is not None else settings.email_timeout_seconds
        )
        self._http_client = http_client

    def is_configured(self) -> bool:
        """Return True when a supported email provider, API key, and sender email are configured."""
        if self.provider not in {"brevo", "resend"}:
            return False
        if not self.api_key or not self.from_address or "@" not in self.from_address:
            return False
        return True

    def send_password_reset_email(
        self,
        *,
        to_email: str,
        reset_url: str,
        expires_in_minutes: int,
        recipient_name: str | None = None,
    ) -> EmailSendResult:
        """Deliver a password reset email via HTTPS API without logging tokens or credentials."""
        if not self.is_configured():
            raise EmailNotConfiguredError("Transactional email service is not configured.")

        subject, html_body, text_body = build_password_reset_email_content(
            reset_url=reset_url,
            expires_in_minutes=expires_in_minutes,
        )

        if self.provider == "brevo":
            endpoint = BREVO_EMAIL_ENDPOINT
            headers = {
                "accept": "application/json",
                "content-type": "application/json",
                "api-key": self.api_key,
            }
            payload: dict[str, Any] = {
                "sender": {"name": self.from_name, "email": self.from_address},
                "to": [
                    {
                        "email": to_email,
                        "name": (recipient_name or "").strip() or "StyleSense Member",
                    }
                ],
                "subject": subject,
                "htmlContent": html_body,
                "textContent": text_body,
            }
        elif self.provider == "resend":
            endpoint = RESEND_EMAIL_ENDPOINT
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
            payload = {
                "from": f"{self.from_name} <{self.from_address}>",
                "to": [to_email],
                "subject": subject,
                "html": html_body,
                "text": text_body,
            }
        else:
            raise EmailNotConfiguredError(f"Unsupported email provider: {self.provider!r}")

        try:
            if self._http_client is not None:
                response = self._http_client.post(endpoint, headers=headers, json=payload)
            else:
                with httpx.Client(timeout=self.timeout_seconds) as client:
                    response = client.post(endpoint, headers=headers, json=payload)
            response.raise_for_status()
            body = response.json() if response.content else {}
        except httpx.TimeoutException as exc:
            logger.warning("Email delivery timed out via provider=%s", self.provider)
            raise EmailTimeoutError("Email delivery request timed out.") from exc
        except httpx.HTTPStatusError as exc:
            code = exc.response.status_code
            logger.warning("Email provider=%s rejected delivery with status=%s", self.provider, code)
            raise EmailInvocationError(f"Email provider returned HTTP {code}.") from exc
        except (httpx.RequestError, ValueError) as exc:
            logger.warning("Email delivery transport error via provider=%s (%s)", self.provider, type(exc).__name__)
            raise EmailInvocationError("Failed to contact transactional email provider.") from exc

        message_id = None
        if isinstance(body, dict):
            raw_id = body.get("messageId") or body.get("id")
            if isinstance(raw_id, str) and raw_id.strip():
                message_id = raw_id.strip()

        return EmailSendResult(provider=self.provider, message_id=message_id)


def get_email_service() -> TransactionalEmailService:
    """Build the default configured transactional email delivery service."""
    return TransactionalEmailService()
