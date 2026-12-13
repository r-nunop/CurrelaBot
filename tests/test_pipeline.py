from pathlib import Path
from unittest.mock import MagicMock, patch

from currelabot.models import Alert
from currelabot.pipeline import run_pipeline
from currelabot.storage.database import Database


def main() -> None:
    test_db_path = Path("data/test_pipeline.db")
    test_db_path.unlink(missing_ok=True)

    db = Database(test_db_path)
    db.init_db()
    db.add_alert(
        Alert(
            id=None,
            keywords="robotica",
            location="Madrid",
            type="practicas",
            send_email=True,
            active=True
        )
    )

    fake_resp = MagicMock()
    fake_resp.json.return_value = {
        "data": {
            "jobs": [
                {
                    "id": 101,
                    "title": "Prácticas Robótica Móvil",
                    "company": {"name": "RoboLab"},
                    "location": {"city": "Madrid"},
                    "redirect_url": "https://ejemplo.com/101",
                    "contract_type": "practicas",
                }
            ]
        }
    }

    with patch("currelabot.sources.rest_api.requests.request", return_value=fake_resp):
        first_r = run_pipeline(db, Path("data/sources"))
        assert first_r.fetched_c >= 1
        assert len(first_r.new_offs) == 1
        assert len(first_r.matches) == 1
        assert first_r.errs == []

        second_r = run_pipeline(db, Path("data/sources"))
        assert len(second_r.new_offs) == 0
        assert len(second_r.matches) == 0

    print("Pipeline OK, 1st execution: ", first_r)

if __name__ == "__main__":
    main()
