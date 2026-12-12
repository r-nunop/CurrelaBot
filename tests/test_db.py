from pathlib import Path

from currelabot.models import Alert, Offer
from currelabot.storage.database import Database


def main() -> None:
    db_path = Path("test_db.sqlite")
    db_path.unlink(missing_ok=True)  # Remove the test database if it exists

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

    a_id = db.add_alert(alert)

    assert len(db.get_active_alerts()) >= 1

    # Retrieve recent offers and print them
    recent_offers = db.get_recent_offers()
    for off in recent_offers:
        print(off)

    assert len(db.get_recent_offers()) >= 1

    # 1. No se puede borrar una alerta mientras esté activa
    assert db.delete_alert(a_id) is False

    # 2. Al desactivarla, aparece en desactivadas y ya sí se puede borrar
    assert db.deactivate_alert(a_id) is True
    assert any(a.id == alert.id for a in db.get_deactivated_alerts())
    assert db.delete_alert(a_id) is True

    # 3. Método conjunto: desactiva primero y borra después
    id_combo = db.add_alert(Alert(id=None, keywords="python", location="Remoto"))
    assert db.delete_and_deactivate_alerts(id_combo) is True

    # 4. Vaciar todas las alertas desactivadas
    id_inactiva = db.add_alert(Alert(id=None, keywords="ia", location="Madrid"))
    assert db.deactivate_alert(id_inactiva) is True
    borradas = db.clear_deactivated_alerts()
    assert borradas >= 1
    assert db.get_deactivated_alerts() == []

    print("Gestión de desactivación y borrado de alertas OK. Borradas en lote:", borradas)

if __name__ == "__main__":
    main()
