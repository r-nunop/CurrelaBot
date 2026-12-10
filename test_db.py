from pathlib import Path

from currelabot.models import Alert, Offer
from currelabot.storage.database import Database


def main() -> None:
    db = Database(Path("test_db.sqlite"))
    db.init_db()

    offer = Offer(
        ext_id="123",
        src="LinkedIn",
        title="Software Engineer",
        comp="ACME",
        location="Madrid",
        url="https://www.linkedin.com/jobs/view/123",
    )

    alert = Alert(
        id=1,
        keywords="Python, Django",
        location="Madrid",
        type="full-time",
        send_email=True,
        active=True
    )

    # Save the offer and alert to the database
    db.save_offer(offer)
    db.save_offer(offer)

    db.add_alert(alert)

    assert len(db.get_active_alerts()) >= 1

    # Retrieve recent offers and print them
    recent_offers = db.get_recent_offers()
    for off in recent_offers:
        print(off)

    assert len(db.get_recent_offers()) >= 1

if __name__ == "__main__":
    main()
