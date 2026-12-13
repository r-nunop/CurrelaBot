import os
from typing import Any

import requests

from currelabot.models import Offer, SrcConfig
from currelabot.sources.base import BaseSrc
from tests.test_models import cfg


class RestApiSrc(BaseSrc):
    def __init__(self, cfg: SrcConfig, timeout: float = 10.0) -> None:
        super().__init__(cfg)
        self.timeout = timeout

    def _build_url(self) -> str:
        if not self.cfg.url_key_env:
            return self.cfg.url

        api_key = os.getenv(self.cfg.url_key_env)

        if not api_key:
            raise ValueError(f"Missing Environment Variable '{self.cfg.url_key_env}' for source '{self.cfg.name}'.")

        return self.cfg.url.format(api_key=api_key)

    def _build_auth(self) -> tuple[str, str] | None:
        if not self.cfg.auth_env:
            return None

        if len(self.cfg.auth_env) != 2:
            raise ValueError(f"'auth_env' on {self.cfg.name} must have exactly [USR_ENV, PASS_ENV].")

        usr_env, pass_env = self.cfg.auth_env
        usr = os.getenv(usr_env)
        passwd = os.getenv(pass_env)

        if not usr or not passwd:
            raise ValueError(f"Missing Environment Variable '{usr_env}' or '{pass_env}' for source '{self.cfg.name}'.")

        return (usr, passwd)

    def fetch_offers(self) -> list[Offer]:
        if not self.cfg.enabled:
            return []

        url = self._build_url()
        auth = self._build_auth()

        resp = requests.request(
            method=self.cfg.method.upper(),
            url=url,
            params=self.cfg.params or None,
            json=self.cfg.json_body or None,
            headers=self.cfg.headers or None,
            auth=auth,
            timeout=self.timeout
        )

        resp.raise_for_status()  # Raise an error for bad responses
        payload = resp.json()

        items_path = self.cfg.mapping.get("items_path", "")
        raw_items = self._ext_path(payload, items_path) if items_path else payload

        if not isinstance(raw_items, list):
            raise ValueError(f"Source {self.cfg.name} didn't return any list of offers on '{items_path or 'raíz'}'.")  # noqa: TRY004

        offs: list[Offer] = []
        for i in raw_items:
            if not isinstance(i, dict):
                continue
            o = self._map_offer(i)
            if o is not None:
                offs.append(o)

        return offs

    @staticmethod
    def _ext_path(d: Any, p: str) -> Any:
        current = d
        for key in p.split("."):
            if not isinstance(current, dict) or key not in current:
                return None
            current = current[key]
        return current

    def _map_offer(self, raw_o: dict[str, Any]) -> Offer | None:
        map = self.cfg.mapping

        ext_id = self._ext_path(raw_o, map.get("external_id", "id"))
        title = self._ext_path(raw_o, map.get("title", "title"))
        url = self._ext_path(raw_o, map.get("url", "url"))

        if not ext_id or not title or not url:
            return None

        comp = self._ext_path(raw_o, map.get("company", "company")) or "Not Specified"
        location = self._ext_path(raw_o, map.get("location", "location")) or "Not Specified"
        type = self._ext_path(raw_o, map.get("job_type", "job_type")) or "Not Specified"
        salary = self._ext_path(raw_o, map.get("salary", "salary"))
        pub_at = self._ext_path(raw_o, map.get("published_at", "published_at"))

        return Offer(
            ext_id=str(ext_id),
            src=self.cfg.name,
            title=str(title),
            comp=str(comp),
            location=str(location),
            url=str(url),
            type=str(type),
            salary=str(salary) if salary is not None else None,
            pub_at=str(pub_at) if pub_at is not None else None
        )
