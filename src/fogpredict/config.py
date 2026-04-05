"""Configuration management: loads settings from .env and YAML files."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic_settings import BaseSettings


_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def _load_yaml(filename: str) -> dict[str, Any]:
    path = _PROJECT_ROOT / "config" / filename
    if path.exists():
        with open(path) as f:
            return yaml.safe_load(f) or {}
    return {}


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    kis_app_key: str = ""
    kis_app_secret: str = ""
    kis_account_no: str = ""
    kis_is_paper: bool = True

    db_path: str = "data/fogpredict.db"
    log_level: str = "INFO"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    @property
    def db_full_path(self) -> Path:
        p = Path(self.db_path)
        if not p.is_absolute():
            p = _PROJECT_ROOT / p
        p.parent.mkdir(parents=True, exist_ok=True)
        return p


def load_settings_yaml() -> dict[str, Any]:
    return _load_yaml("settings.yaml")


def load_strategies_yaml() -> dict[str, Any]:
    return _load_yaml("strategies.yaml")


# Singleton
settings = Settings()
