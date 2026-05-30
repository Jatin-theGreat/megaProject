"""Text helpers for command retrieval and normalization."""

from __future__ import annotations

import re
import unicodedata

TOKEN_RE = re.compile(r"--?[a-z0-9][a-z0-9_-]*|[a-z0-9_./:@-]+", re.IGNORECASE)


def ascii_clean(value: str) -> str:
    """Convert text to printable ASCII for stable CLI output."""

    normalized = unicodedata.normalize("NFKD", str(value))
    encoded = normalized.encode("ascii", "ignore").decode("ascii")
    return " ".join(encoded.replace("\x00", " ").split())


def normalize_space(value: str) -> str:
    """Collapse whitespace while preserving command punctuation."""

    return " ".join(str(value).strip().split())


def normalize_prefix(value: str) -> str:
    """Normalize a user prefix for cache lookups."""

    return normalize_space(value).lower()


def tokenize(value: str) -> list[str]:
    """Tokenize shell-like text into stable lowercase tokens."""

    cleaned = ascii_clean(value).lower()
    return TOKEN_RE.findall(cleaned)


def command_tool(command: str) -> str:
    """Return the executable/tool portion of a command string."""

    parts = normalize_space(command).split()
    return parts[0].lower() if parts else ""


def completion_for(partial: str, suggestion: str) -> str:
    """Return the suffix that should be inserted after a partial command."""

    partial_norm = str(partial)
    suggestion_norm = str(suggestion)
    if suggestion_norm.startswith(partial_norm):
        return suggestion_norm[len(partial_norm) :]
    return suggestion_norm
