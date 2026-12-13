from unittest.mock import MagicMock, patch

from currelabot.models import SrcConfig
from currelabot.sources.rest_api import RestApiSrc


def main() -> None:
    config = SrcConfig(
        name="TestAPI",
        type="rest_api",
        url="https://api.example.com/jobs",
        params = {"what": "robotica"},
        mapping={
            "items_path": "data.jobs",
            "external_id": "id",
            "title": "title",
            "company": "company.name",
            "location": "location.city",
            "job_type": "contract_type",
            "url": "redirect_url",
        }
    )

    fake_resp = MagicMock()
    fake_resp.json.return_value = {
        "data": {
            "jobs": [
                {
                      "id": 901,
                      "title": "Prácticas Robótica Móvil",
                      "company": {"name": "RoboLab"},
                      "location": {"city": "Madrid"},
                      "redirect_url": "https://ejemplo.com/ofertas/901",
                      "contract_type": "practicas",
                },
                {
                      "id": 902,
                      "title": "Incomplete offer without URL",
                },
            ]
        }
    }

    with patch("currelabot.sources.rest_api.requests.request", return_value=fake_resp) as mock_get:
        src = RestApiSrc(config)
        offers = src.fetch_offers()

        mock_get.assert_called_once()

        assert len(offers) == 1
        assert offers[0].ext_id == "901"
        assert offers[0].comp == "RoboLab"
        assert offers[0].location == "Madrid"
        assert offers[0].salary is None

    print("Conector REST API OK. Offer: ", offers[0])

if __name__ == "__main__":
    main()
