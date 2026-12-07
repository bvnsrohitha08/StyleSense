"""Compatibility bridge to ``backend/app/config.py``.

An earlier Flask scaffold created an empty ``app/config/`` package directory,
which takes precedence over ``app/config.py`` in Python's module resolution.
This bridge preserves existing placeholder files while exposing ``app/config.py``.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

_CONFIG_FILE = Path(__file__).resolve().parent.parent / "config.py"
_SPEC = importlib.util.spec_from_file_location("app._config_module", _CONFIG_FILE)
if _SPEC is None or _SPEC.loader is None:  # pragma: no cover
    raise ImportError(f"Unable to load configuration module at {_CONFIG_FILE}")

_module = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _module
_SPEC.loader.exec_module(_module)

BACKEND_DIR = _module.BACKEND_DIR
Settings = _module.Settings
get_settings = _module.get_settings
is_insecure_jwt_secret = _module.is_insecure_jwt_secret
resolve_sqlite_database_url = _module.resolve_sqlite_database_url
settings = _module.settings

__all__ = [
    "BACKEND_DIR",
    "Settings",
    "get_settings",
    "is_insecure_jwt_secret",
    "resolve_sqlite_database_url",
    "settings",
]
