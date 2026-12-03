"""Envío de correos transaccionales por SMTP o por la API HTTPS de Brevo."""

from __future__ import annotations

import json
import logging
import smtplib
import ssl
from email.message import EmailMessage
from html import escape
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from app.config import settings

logger = logging.getLogger(__name__)

BREVO_EMAIL_API_URL = "https://api.brevo.com/v3/smtp/email"


def send_password_reset_email(email: str, token: str) -> None:
    if not settings.email_configured:
        logger.error(
            "Password-reset email was not sent because %s is not configured",
            settings.email_provider,
        )
        return

    reset_url = (
        f"{settings.frontend_base_url.rstrip('/')}/restablecer-contrasena?"
        f"{urlencode({'token': token})}"
    )
    text_content = (
        "Recibimos una solicitud para cambiar la contraseña de tu cuenta de Dash Parking.\n\n"
        f"Usa este enlace dentro de los próximos 30 minutos:\n{reset_url}\n\n"
        "El enlace solo se puede usar una vez. No lo compartas con nadie.\n"
        "Si no solicitaste el cambio, ignora este correo."
    )
    html_content = _password_reset_html(reset_url)

    try:
        message_id = None
        if settings.email_provider == "brevo":
            message_id = _send_with_brevo(email, text_content, html_content)
        else:
            _send_with_smtp(email, text_content, html_content)
        if message_id:
            logger.info(
                "Password-reset email accepted by %s (message_id=%s)",
                settings.email_provider,
                message_id,
            )
        else:
            logger.info("Password-reset email accepted by %s", settings.email_provider)
    except (HTTPError, URLError, TimeoutError, OSError, smtplib.SMTPException) as exc:
        error = type(exc).__name__
        if isinstance(exc, HTTPError):
            error = f"HTTP {exc.code}"
            provider_code = _provider_error_code(exc)
            if provider_code:
                error = f"{error} (code={provider_code})"
        logger.error(
            "Password-reset email submission via %s failed (%s)",
            settings.email_provider,
            error,
        )


def _provider_error_code(exc: HTTPError) -> str | None:
    if exc.fp is None:
        return None
    try:
        error_body = json.loads(exc.read())
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None

    if not isinstance(error_body, dict):
        return None
    code = error_body.get("code")
    if (
        isinstance(code, str)
        and 0 < len(code) <= 80
        and all(char.isascii() and (char.isalnum() or char in "_-.") for char in code)
    ):
        return code
    return None


def _password_reset_html(reset_url: str) -> str:
    safe_url = escape(reset_url, quote=True)
    return f"""\
<!doctype html>
<html lang="es">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Restablece tu contraseña de Dash Parking</title>
  </head>
  <body style="margin:0;background:#f1f5f9;color:#172033;font-family:Arial,sans-serif;">
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0"
      style="padding:32px 12px;background:#f1f5f9;">
      <tr><td align="center">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0"
          style="max-width:560px;background:#ffffff;border:1px solid #dbe3ee;border-radius:12px;">
          <tr><td style="height:5px;background:#0f8795;border-radius:12px 12px 0 0;"></td></tr>
          <tr><td style="padding:28px 32px 12px;">
            <p style="margin:0 0 8px;color:#0f8795;font-size:13px;font-weight:bold;">
              DASH PARKING
            </p>
            <h1 style="margin:0;font-size:24px;line-height:1.3;">Restablece tu contraseña</h1>
          </td></tr>
          <tr><td style="padding:8px 32px 28px;font-size:15px;line-height:1.6;">
            <p>Recibimos una solicitud para cambiar la contraseña de tu cuenta.</p>
            <p>El enlace es válido durante 30 minutos y solo se puede usar una vez.</p>
            <p style="margin:24px 0;">
              <a href="{safe_url}"
                style="display:inline-block;padding:12px 20px;border-radius:8px;
                  background:#0f8795;color:#ffffff;font-weight:bold;text-decoration:none;">
                Crear contraseña nueva
              </a>
            </p>
            <p style="font-size:13px;color:#475569;">
              Si el botón no funciona, copia este enlace en tu navegador:<br />
              <a href="{safe_url}" style="color:#0f6b78;overflow-wrap:anywhere;">{safe_url}</a>
            </p>
            <p style="font-size:13px;color:#475569;">
              Si no solicitaste este cambio, ignora este mensaje. Tu contraseña no cambiará.
            </p>
          </td></tr>
          <tr><td style="padding:16px 32px;border-top:1px solid #e2e8f0;
            color:#64748b;font-size:12px;line-height:1.5;">
            Dash Parking · Todos los derechos reservados.
          </td></tr>
        </table>
      </td></tr>
    </table>
  </body>
</html>"""


def _send_with_smtp(email: str, text_content: str, html_content: str) -> None:
    if not settings.smtp_host or not settings.smtp_from_email:
        raise RuntimeError("SMTP host and sender email are required")

    message = EmailMessage()
    message["Subject"] = "Restablece tu contraseña de Dash Parking"
    message["From"] = settings.smtp_from_email
    message["To"] = email
    message.set_content(text_content)
    message.add_alternative(html_content, subtype="html")

    context = ssl.create_default_context()
    if settings.smtp_use_ssl:
        with smtplib.SMTP_SSL(
            settings.smtp_host,
            settings.smtp_port,
            timeout=settings.email_timeout_seconds,
            context=context,
        ) as server:
            _authenticate_and_send(server, message)
        return

    with smtplib.SMTP(
        settings.smtp_host,
        settings.smtp_port,
        timeout=settings.email_timeout_seconds,
    ) as server:
        if settings.smtp_use_tls:
            server.starttls(context=context)
        _authenticate_and_send(server, message)


def _send_with_brevo(email: str, text_content: str, html_content: str) -> str | None:
    if settings.brevo_api_key is None or not settings.email_from_email:
        raise RuntimeError("Brevo API key and sender email are required")

    payload = {
        "sender": {
            "name": settings.email_from_name,
            "email": settings.email_from_email,
        },
        "to": [{"email": email}],
        "subject": "Restablece tu contraseña de Dash Parking",
        "textContent": text_content,
        "htmlContent": html_content,
    }
    request = Request(
        BREVO_EMAIL_API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "accept": "application/json",
            "api-key": settings.brevo_api_key.get_secret_value(),
            "content-type": "application/json",
        },
        method="POST",
    )

    with urlopen(request, timeout=settings.email_timeout_seconds) as response:
        if not 200 <= response.status < 300:
            raise HTTPError(
                request.full_url,
                response.status,
                "Brevo rejected the email",
                response.headers,
                None,
            )
        try:
            response_body = json.loads(response.read())
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return None
        message_id = response_body.get("messageId") if isinstance(response_body, dict) else None
        return message_id if isinstance(message_id, str) and message_id.strip() else None


def _authenticate_and_send(server: smtplib.SMTP, message: EmailMessage) -> None:
    if settings.smtp_username and settings.smtp_password:
        server.login(
            settings.smtp_username,
            settings.smtp_password.get_secret_value(),
        )
    server.send_message(message)
