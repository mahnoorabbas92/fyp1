"""Sends email through SMTP (Gmail by default)."""
import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import make_msgid

from app.core.config import SMTP_FROM, SMTP_HOST, SMTP_PASSWORD, SMTP_PORT, SMTP_USER

logger = logging.getLogger("mathlytic.mailer")


def build_message(to: str, subject: str, text: str, html: str | None = None, reply_to: str | None = None,
                  attachments: list[tuple[str, str, bytes]] | None = None,
                  inline_images: dict[str, tuple[str, bytes]] | None = None) -> EmailMessage:
    """Each inline image is used in the HTML as src="cid:name" and given as (mime type, bytes)."""
    message = EmailMessage()
    message["From"] = SMTP_FROM or SMTP_USER or "Mathlytic <no-reply@mathlytic.local>"
    message["To"] = to
    message["Subject"] = subject
    if reply_to:
        message["Reply-To"] = reply_to
    message.set_content(text)

    if html:
        cids = {name: make_msgid(domain="mathlytic") for name in (inline_images or {})}
        for name, cid in cids.items():
            html = html.replace(f"cid:{name}", f"cid:{cid[1:-1]}")
        message.add_alternative(html, subtype="html")
        html_part = message.get_payload()[1]
        for name, (mime, data) in (inline_images or {}).items():
            maintype, _, subtype = mime.partition("/")
            html_part.add_related(data, maintype=maintype, subtype=subtype, cid=cids[name], filename=f"{name}.png")

    for filename, mime, data in attachments or []:
        maintype, _, subtype = mime.partition("/")
        message.add_attachment(data, maintype=maintype, subtype=subtype, filename=filename)
    return message


def deliver(message: EmailMessage) -> None:
    """Sends the message, raising an error if the server refuses it."""
    context = ssl.create_default_context()
    if SMTP_PORT == 465:
        server = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=20, context=context)
    else:
        server = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20)
    with server:
        server.ehlo()
        if SMTP_PORT != 465 and server.has_extn("starttls"):
            server.starttls(context=context)
            server.ehlo()
        if SMTP_USER:
            server.login(SMTP_USER, SMTP_PASSWORD)
        server.send_message(message)


def send_email(to: str, subject: str, text: str, html: str | None = None, reply_to: str | None = None,
               attachments: list[tuple[str, str, bytes]] | None = None,
               inline_images: dict[str, tuple[str, bytes]] | None = None) -> bool:
    """Returns True when the email was sent (or printed), False when sending failed."""
    if not SMTP_HOST:
        names = ", ".join([a[0] for a in attachments or []] + [f"{n}.png (inline)" for n in inline_images or {}]) or "none"
        print(f"\n===== EMAIL (printed, not sent) =====\nTo: {to}\nSubject: {subject}\nAttachments: {names}\n\n"
              f"{text}\n=====================================\n", flush=True)
        return True
    try:
        deliver(build_message(to, subject, text, html, reply_to, attachments, inline_images))
        return True
    except Exception:
        logger.exception("Could not send email to %s", to)
        return False
