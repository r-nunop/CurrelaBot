import json
from pathlib import Path

from currelabot.models import SrcConfig
from currelabot.sources.base import BaseSrc
from currelabot.sources.rest_api import RestApiSrc


def load_src_configs(src_dir: Path) -> list[SrcConfig]:
    if not src_dir.exists():
        return[]

    cfgs: list[SrcConfig] = []

    for f_path in sorted(src_dir.glob("*.json")):
        with f_path.open("r", encoding="utf-8") as f:
            data = json.load(f)

        cfgs.append(
            SrcConfig(
                name=data["name"],
                type=data["type"],
                url=data["url"],
                params=data.get("params", {}),
                mapping=data.get("mapping", {}),
                enabled=data.get("enabled", True),
                method=data.get("method", "GET"),
                json_body=data.get("json_body", {}),
                headers=data.get("headers", {}),
                auth_env=data.get("auth_env", []),
                api_key=data.get("api_key")
            )
        )
    return cfgs

def build_srcs(cfgs: list[SrcConfig]) -> list[BaseSrc]:
    sources: list[BaseSrc] = []

    for cfg in cfgs:
        if not cfg.enabled:
            continue

        if cfg.type == "rest_api":
            sources.append(RestApiSrc(cfg))
        else:
            raise ValueError(f"Type of source not supported: '{cfg.type}' (en '{cfg.name}').")

    return sources
