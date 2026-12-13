from unittest.mock import MagicMock, patch

from currelabot.models import Alert, Offer
from currelabot.notifications.email_sender import EmailNotifier


def main() -> None:
    notif = EmailNotifier(
        host="smtp.example.com",
        port=587,
        usr="bot@example.com",
        passwd="secret",
        recipient="yo@example.com"
    )

    alert_on = Alert(
            id=1,
            keywords="python",
            location="Madrid",
            type="",
            send_email=True,
            active=True,
        )

    alert_off = Alert(
        id=2,
        keywords="java",
        location="",
        type="",
        send_email=False,
        active=True,
        )

    offer = Offer(
        ext_id="1",
        src="Jooble",
        title="Python Developer",
        comp="TechCorp",
        location="Madrid",
        url="https://ejemplo.com/1",
        type="full-time",
        salary="35k",
        pub_at=None,
    )

    fake_serv = MagicMock()
    fake_smtp_cm = MagicMock()
    fake_smtp_cm.__enter__.return_value = fake_serv

    with patch( "currelabot.notifications.email_sender.smtplib.SMTP", return_value=fake_smtp_cm,) as mock_smtp:
            sent = notif.notify_matches([(alert_on, [offer]), (alert_off, [offer])])

            assert sent == 1
            mock_smtp.assert_called_once_with("smtp.example.com", 587, timeout=10.0)
            fake_serv.starttls.assert_called_once()
            fake_serv.login.assert_called_once_with("bot@example.com", "secret")
            fake_serv.send_message.assert_called_once()

    print("EmailNotifier OK. Sent emails (simulated):", sent)

if __name__ == "__main__":
    main()
