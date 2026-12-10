from currelabot import config as cfg
from currelabot.models import Alert, Offer, SrcConfig


def main() -> None:
    off = Offer(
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

    s1 = SrcConfig(
        name="API_1",
        type="rest_api",
        url="https://api1.example.com/jobs"
    )

    s2 = SrcConfig(
           name="API_2",
           type="rest_api",
           url="https://api2.example.com/jobs"
    )

    s1.params["q"] = "python"

    print("SMTP_PORT:", repr(cfg.SMTP_PORT), type(cfg.SMTP_PORT))

    assert off.salary is None
    assert s1.params == {"q": "python"}
    assert s2.params == {}
    assert isinstance(cfg.SMTP_PORT, int)

    print("Oferta:", off)
    print("Alerta:", alert)
    print("Params s1:", s1.params, "| Params s2", s2.params)
    print("Loaded Token:", cfg.TELEGRAM_BOT_TOKEN)
    print("Puerto SMTP(int):", cfg.SMTP_PORT, type(cfg.SMTP_PORT))

if __name__ == "__main__":
    main()
