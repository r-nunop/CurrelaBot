import logging
import smtplib
import ssl
from email.message import EmailMessage

from currelabot.models import Alert, Offer

logger = logging.getLogger(__name__)

class EmailNotifier:
    def __init__(
        self,
        host: str,
        port: int,
        usr: str,
        passwd: str,
        recipient: str = "",
        timeout: float = 10.0,
    ) -> None:
        self.host = host
        self.port = port
        self.usr = usr
        self.passwd = passwd
        self.recipient = recipient or usr
        self.timeout = timeout

    def is_configured(self) -> bool:
        return bool(self.host and self.usr and self.passwd and self.recipient)

    def _build_msg(self, a: Alert, offs: list[Offer]) -> EmailMessage:
        msg = EmailMessage()
        msg["Subject"] = f"[CurrelaBot] '{a.keywords}': {len(offs)} new offer(s) for you."
        msg["From"] = self.usr
        msg["To"] = self.recipient

        body = [
            f"Grettings! CurrelaBot has fetched {len(offs)} new offer(s) for your alert.",
            f"  > Key Words: {a.keywords}",
            f"  > Location: {a.location or 'Any'} | Tipo: {a.type or 'Any'}",
            ""
        ]

        for i, o in enumerate(offs, start=1):
            body.append(f"{i}. [{o.src}] {o.title}")
            body.append(f"  > Company: {o.comp} | Location: {o}")
            if o.salary:
                body.append(f"  > Salary: {o.salary}")
            body.append(f"  > Link: {o.url}")
            body.append("")

        msg.set_content("\n".join(body))
        return msg

    def send_alert_matches(self, a: Alert, offs: list[Offer]) -> bool:
        if not a.send_email or not offs:
            return False

        if not self.is_configured():
            logger.warning("SMTP not configured; omitting mail")
            return False

        msg = self._build_msg(a, offs)
        context = ssl.create_default_context()

        if self.port == 465:
            with smtplib.SMTP_SSL(self.host, self.port, timeout=self.timeout, context=context) as server:
                server.login(self.usr, self.passwd)
                server.send_message(msg)
        else:
            with smtplib.SMTP(self.host, self.port, timeout=self.timeout) as server:
                server.ehlo()
                server.starttls(context=context)
                server.ehlo()
                server.login(self.usr, self.passwd)
                server.send_message(msg)

        return True

    def notify_matches(self, matches: list[tuple[Alert, list[Offer]]]) -> int:
        sent_count = 0

        for a, offs in matches:
            try:
                if self.send_alert_matches(a, offs):
                    sent_count += 1
            except (smtplib.SMTPException, OSError) as exc:
                logger.warning("Couldn't send email for alert '%s': %s", a.keywords, exc)

        return sent_count
