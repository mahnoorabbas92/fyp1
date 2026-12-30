"""Checks the Gmail settings in .env by sending one email: python -m app.send_test_email you@gmail.com"""
import smtplib
import sys

from app.core.config import SMTP_HOST, SMTP_USER
from app.core.mailer import build_message, deliver
from app.emails import test_email


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python -m app.send_test_email you@gmail.com")
        return 2
    if not SMTP_HOST:
        print("SMTP_HOST is empty in .env, so emails are only printed in the terminal. Fill in the Gmail settings first.")
        return 1
    text, html = test_email()
    try:
        deliver(build_message(sys.argv[1], "Mathlytic test email", text, html))
    except smtplib.SMTPAuthenticationError:
        print(f"Gmail refused the login for {SMTP_USER}. Check SMTP_USER, and use a 16-letter App Password "
              "(not your normal Gmail password) in SMTP_PASSWORD.")
        return 1
    except (smtplib.SMTPServerDisconnected, smtplib.SMTPConnectError, TimeoutError, ConnectionError) as err:
        print(f"Could not reach {SMTP_HOST}: {err}. Check your internet connection and SMTP_HOST / SMTP_PORT.")
        return 1
    except smtplib.SMTPException as err:
        print(f"Gmail did not accept the email: {err}")
        return 1
    except OSError as err:
        print(f"Could not reach {SMTP_HOST}: {err}. Check your internet connection and SMTP_HOST / SMTP_PORT.")
        return 1
    print(f"Sent. Check the inbox of {sys.argv[1]} (and the Spam folder).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
