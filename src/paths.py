"""Project path and runtime-environment helpers.

Every writable runtime location is deliberately kept below ``PROJECT_ROOT``.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = PROJECT_ROOT / "config"
DATA_DIR = PROJECT_ROOT / "data"
RESULTS_DIR = PROJECT_ROOT / "results"
LOGS_DIR = PROJECT_ROOT / "logs"
CACHE_DIR = PROJECT_ROOT / ".cache"
TMP_DIR = PROJECT_ROOT / ".tmp"


def ensure_project_directories() -> None:
    """Create every project-owned runtime directory if it is missing."""

    for directory in (
        CONFIG_DIR,
        DATA_DIR,
        RESULTS_DIR,
        LOGS_DIR,
        CACHE_DIR,
        TMP_DIR,
        CACHE_DIR / "pip",
        CACHE_DIR / "matplotlib",
        CACHE_DIR / "jupyter",
        CACHE_DIR / "ipython",
        TMP_DIR / "jupyter-runtime",
    ):
        directory.mkdir(parents=True, exist_ok=True)


def configure_runtime_environment() -> None:
    """Redirect common cache and temporary locations into the project root."""

    ensure_project_directories()
    project_paths = {
        "PIP_CACHE_DIR": CACHE_DIR / "pip",
        "MPLCONFIGDIR": CACHE_DIR / "matplotlib",
        "XDG_CACHE_HOME": CACHE_DIR,
        "JUPYTER_CONFIG_DIR": CACHE_DIR / "jupyter",
        "JUPYTER_DATA_DIR": CACHE_DIR / "jupyter" / "data",
        "JUPYTER_RUNTIME_DIR": TMP_DIR / "jupyter-runtime",
        "IPYTHONDIR": CACHE_DIR / "ipython",
        "TMP": TMP_DIR,
        "TEMP": TMP_DIR,
    }
    for variable, path in project_paths.items():
        path.mkdir(parents=True, exist_ok=True)
        os.environ[variable] = str(path)


def project_path(*parts: str) -> Path:
    """Return a resolved path guaranteed to remain inside the project root."""

    candidate = PROJECT_ROOT.joinpath(*parts).resolve()
    if candidate != PROJECT_ROOT and PROJECT_ROOT not in candidate.parents:
        raise ValueError(f"Path escapes project root: {candidate}")
    return candidate


def load_config(path: Path | None = None) -> dict[str, Any]:
    """Load the YAML project configuration."""

    config_path = (path or CONFIG_DIR / "default.yaml").resolve()
    if config_path != PROJECT_ROOT and PROJECT_ROOT not in config_path.parents:
        raise ValueError("Configuration must be stored inside the project root")
    with config_path.open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle)
    if not isinstance(config, dict):
        raise ValueError(f"Invalid configuration file: {config_path}")
    return config
