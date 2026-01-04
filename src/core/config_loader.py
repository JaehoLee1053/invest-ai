from __future__ import annotations

import os
from typing import Any, Dict

import yaml

from src.core.errors import ConfigError


def _merge_dicts(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    result = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge_dicts(result[key], value)
        else:
            result[key] = value
    return result


def _load_yaml(path: str) -> Dict[str, Any]:
    if not os.path.exists(path):
        raise ConfigError(f"Missing config file: {path}")
    with open(path, "r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ConfigError(f"Config must be a mapping: {path}")
    return data


def load_config(config_dir: str = "config") -> Dict[str, Any]:
    files = [
        "app.yaml",
        "report.yaml",
        "notify.yaml",
        "indicators.yaml",
        "sources.yaml",
        "watchlist.yaml",
        "llm.yaml",
    ]
    merged: Dict[str, Any] = {}
    for name in files:
        path = os.path.join(config_dir, name)
        merged = _merge_dicts(merged, _load_yaml(path))
    return merged
