"""Configuration loader from config.yaml."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml


class Config:
    """Singleton config loaded from config.yaml, overridable via env vars."""

    _instance: Config | None = None

    def __init__(self, config_path: str | Path | None = None) -> None:
        if config_path is None:
            config_path = Path(__file__).parent.parent / "config.yaml"
        self._path = Path(config_path)
        self._data: dict[str, Any] = {}
        self.reload()

    def reload(self) -> None:
        if self._path.exists():
            with open(self._path, "r", encoding="utf-8") as f:
                self._data = yaml.safe_load(f) or {}
        else:
            self._data = {}

    # -- Convenience accessors -------------------------------------------------

    @property
    def app_name(self) -> str:
        return self._data.get("app", {}).get("name", "IELTS Tutor")

    @property
    def band_min(self) -> float:
        return self._data.get("difficulty", {}).get("band_min", 6.5)

    @property
    def band_max(self) -> float:
        return self._data.get("difficulty", {}).get("band_max", 7.5)

    @property
    def fk_mapping(self) -> list[dict[str, float]]:
        return self._data.get("difficulty", {}).get("fk_mapping", [])

    @property
    def awl_adjustment(self) -> list[dict[str, float]]:
        return self._data.get("difficulty", {}).get("awl_adjustment", [])

    @property
    def scraping_sources(self) -> dict[str, Any]:
        return self._data.get("scraping", {}).get("sources", {})

    @property
    def scheduler_interval_hours(self) -> int:
        return self._data.get("scraping", {}).get("scheduler", {}).get("interval_hours", 24)

    @property
    def ai_provider(self) -> str:
        return self._data.get("ai", {}).get("provider", "deepseek")

    @property
    def ai_model(self) -> str:
        return self._data.get("ai", {}).get("model", "deepseek-chat")

    @property
    def ai_base_url(self) -> str:
        return self._data.get("ai", {}).get("base_url", "https://api.deepseek.com")

    @property
    def ai_api_key(self) -> str | None:
        ai_cfg = self._data.get("ai", {})
        # Direct key takes priority
        direct_key = ai_cfg.get("api_key", "")
        if direct_key:
            return direct_key
        # Fallback to env var
        env_var = ai_cfg.get("api_key_env", "ANTHROPIC_API_KEY")
        return os.environ.get(env_var)

    @property
    def ai_self_review_enabled(self) -> bool:
        return self._data.get("ai", {}).get("self_review_enabled", True)

    @property
    def db_path(self) -> str:
        return self._data.get("database", {}).get("path", "data/ielts_tutor.db")

    @property
    def ui_config(self) -> dict[str, Any]:
        return self._data.get("ui", {})

    @property
    def module_config(self) -> dict[str, Any]:
        return self._data.get("modules", {})

    def get(self, key: str, default: Any = None) -> Any:
        """Deep get via dot-notation: config.get('ai.model')."""
        keys = key.split(".")
        node = self._data
        for k in keys:
            if isinstance(node, dict):
                node = node.get(k)
            else:
                return default
            if node is None:
                return default
        return node

    def __getitem__(self, key: str) -> Any:
        return self._data[key]


_config_singleton: Config | None = None


def get_config(config_path: str | None = None) -> Config:
    global _config_singleton
    if _config_singleton is None:
        _config_singleton = Config(config_path)
    return _config_singleton
