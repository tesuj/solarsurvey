from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class CountryConfig:
    code: str
    name: str
    file_name: str


@dataclass(frozen=True)
class AppSettings:
    app_host: str
    app_port: int
    data_dir: Path
    debug: bool


COUNTRIES: dict[str, CountryConfig] = {
    "luxembourg": CountryConfig(
        code="luxembourg",
        name="Люксембург",
        file_name="dbsm-luxembourg-R2025.gpkg",
    ),
    "bulgaria": CountryConfig(
        code="bulgaria",
        name="Болгария",
        file_name="dbsm-bulgaria-R2025.gpkg",
    ),
}


def _get_bool_env(name: str, default: bool) -> bool:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default
    return raw_value.strip().lower() in {"1", "true", "yes", "on"}


def get_settings() -> AppSettings:
    app_host = os.getenv("APP_HOST", "127.0.0.1")
    app_port = int(os.getenv("APP_PORT", "8000"))
    data_dir = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data"))).resolve()
    debug = _get_bool_env("DEBUG", False)

    return AppSettings(
        app_host=app_host,
        app_port=app_port,
        data_dir=data_dir,
        debug=debug,
    )


settings = get_settings()

