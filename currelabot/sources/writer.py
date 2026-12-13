import json
import re
from pathlib import Path
from typing import Any


def slugify_source_name(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")
    return slug or "custom_source"


def build_source_dict(
    name: str,
    url: str,
    mapping: dict[str, str],
    method: str = "GET",
    params: dict[str, Any] | None = None,
    json_body: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    api_key: str | None = None,
    auth_env: list[str] | None = None,
    enabled: bool = True,
) -> dict[str, Any]:
    clean_name = name.strip()
    clean_url = url.strip()
    clean_method = method.strip().upper()

    if not clean_name:
        raise ValueError("Source name can't be empty.")
    if not clean_url:
        raise ValueError("URL source can't be empty.")
    if clean_method not in {"GET", "POST"}:
        raise ValueError(f"Method HTTP not supported: '{clean_method}'. Use GET or POST.")
    if "{api_key}" in clean_url and not api_key:
        raise ValueError("URL uses '{api_key}', but environment variable isn't specified on 'api_key'.")

    data: dict[str, Any] = {
        "name": clean_name,
        "type": "rest_api",
        "method": clean_method,
        "url": clean_url,
    }

    if api_key:
        data["api_key"] = api_key.strip()
    if auth_env:
        data["auth_env"] = auth_env
    if headers:
        data["headers"] = headers
    if params:
        data["params"] = params
    if json_body:
        data["json_body"] = json_body

    data["mapping"] = mapping
    data["enabled"] = enabled
    return data


def save_source_config(
    source_data: dict[str, Any],
    sources_dir: Path,
    overwrite: bool = False,
) -> Path:
    sources_dir.mkdir(parents=True, exist_ok=True)
    file_path = sources_dir / f"{slugify_source_name(source_data['name'])}.json"

    if file_path.exists() and not overwrite:
        raise FileExistsError(f"Already exists '{file_path.name}'.")

    with file_path.open("w", encoding="utf-8") as f:
        json.dump(source_data, f, indent=2, ensure_ascii=False)

    return file_path
