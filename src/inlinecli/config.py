"""Configuration and path helpers for InlineCLI."""

from __future__ import annotations

from importlib import resources
import os
from pathlib import Path


APP_NAME = "inlinecli"
DEFAULT_ENV_NAMES = ("PATH", "HOME", "USER", "VIRTUAL_ENV", "SHELL")


def user_config_dir() -> Path:
    """Return the per-user configuration directory."""

    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / APP_NAME


def user_cache_dir() -> Path:
    """Return the per-user cache directory."""

    return Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / APP_NAME


def default_cache_path() -> Path:
    """Return the default persisted prefix cache path."""

    return user_cache_dir() / "prefix_cache.json"


def default_kb_path() -> Path:
    """Return the preferred command knowledge base path."""

    env_path = os.environ.get("INLINECLI_KB_PATH")
    if env_path:
        return Path(env_path).expanduser()

    local_repo_kb = Path.cwd() / "data" / "kali_commands.jsonl"
    if local_repo_kb.exists():
        return local_repo_kb

    config_kb = user_config_dir() / "kali_commands.jsonl"
    if config_kb.exists():
        return config_kb

    return packaged_sample_kb_path()


def packaged_sample_kb_path() -> Path:
    """Return a filesystem path to the packaged fallback knowledge base."""

    return Path(str(resources.files("inlinecli.resources") / "commands.sample.jsonl"))


def ensure_runtime_dirs() -> None:
    """Create runtime directories if they do not already exist."""

    user_config_dir().mkdir(parents=True, exist_ok=True)
    user_cache_dir().mkdir(parents=True, exist_ok=True)
