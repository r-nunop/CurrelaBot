from pathlib import Path

from currelabot.analytics.filters import filter_offs_for_alerts
from currelabot.models import Alert, Offer
from currelabot.sources.loader import build_srcs, load_src_configs


def main() -> None:
    cfgs = load_src_configs(Path("data/sources"))
    assert len(cfgs) >= 1

    sources = build_srcs(cfgs)

    assert len(sources) >= 1
    assert sources[0].cfg.name == "DemoAPI"

    a = Alert(
        id=1,
        keywords="robotica, python",
        location="Madrid",
        type="practicas",
        send_email=False,
        active=True,
    )

    o = [
        Offer(
            ext_id="1",
            src="DemoAPI",
            title="Prácticas de Robótica Móvil",
            comp="RoboLab",
            location="Madrid, España",
            url="https://ejemplo.com/1",
            type="Prácticas",
            salary=None,
            pub_at=None,
        ),
        Offer(
            ext_id="2",
            src="DemoAPI",
            title="Desarrollador Java",
            comp="OtraEmpresa",
            location="Barcelona",
            url="https://ejemplo.com/2",
            type="full-time",
            salary=None,
            pub_at=None,
        ),
    ]

    matched = filter_offs_for_alerts(o, a)

    assert len(matched) == 1
    assert matched[0].ext_id == "1"

    print("JSON Loaders & filters OK. Matched Offers:", len(matched))

if __name__ == "__main__":
    main()
