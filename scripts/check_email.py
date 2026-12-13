import logging
import os
import smtplib

from currelabot.config import SMTP_HOST, SMTP_PASSWORD, SMTP_PORT, SMTP_USER
from currelabot.models import Alert, Offer
from currelabot.notifications.email_sender import EmailNotifier


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    recipient = os.getenv("SMTP_TO", "") or SMTP_USER
    notifier = EmailNotifier(
        host=SMTP_HOST,
        port=SMTP_PORT,
        usr=SMTP_USER,
        passwd=SMTP_PASSWORD,
        recipient=recipient
    )

    test_a = Alert(
        id=0,
        keywords="python",
        location="Madrid",
        type="",
        send_email=True,
        active=True
    )

    test_o = Offer(
        ext_id="test-1",
        src="PruebaSMTP",
        title="Oferta de prueba de CurrelaBot",
        comp="CurrelaBot Lab",
        location="Madrid",
        url="https://ejemplo.com/prueba",
        type="full-time",
        salary="35.000 €",
        pub_at=None,
    )

    try:
        sent = notifier.send_alert_matches(test_a, [test_o])
    except smtplib.SMTPAuthenticationError as exc:
        print(f"SMTP Auth Error (check SMTP_USER y 16-characters key): {exc}")
    except (smtplib.SMTPException, OSError) as exc:
            print(f"Connection error or SMTP delivery: {exc}")
    else:
        print(f"Delivery completed: {sent}. Check mail inbox (and Spam) of {recipient}.")

if __name__ == "__main__":
    main()
