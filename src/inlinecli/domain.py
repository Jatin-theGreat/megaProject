"""Domain entities used by the first three InlineCLI objectives."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import time
from typing import Any


@dataclass(slots=True)
class ShellContext:
    """Runtime shell state captured for one suggestion request."""

    partial_cmd: str
    working_dir: str
    history: list[str]
    env_vars: dict[str, str]
    exit_status: int
    shell: str = "zsh"
    cursor_pos: int = 0
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation of the context."""

        return asdict(self)

    def to_query_text(self) -> str:
        """Flatten context into retrieval text for the RAG query."""

        history_text = " ; ".join(self.history[-5:])
        env_text = " ".join(
            f"{key}={value}" for key, value in sorted(self.env_vars.items())
        )
        return " ".join(
            [
                self.partial_cmd,
                self.working_dir,
                history_text,
                env_text,
                f"exit_status={self.exit_status}",
                f"shell={self.shell}",
            ]
        ).strip()


@dataclass(slots=True)
class CommandRecord:
    """One command pattern from the command knowledge base."""

    command: str
    description: str = ""
    usage: str = ""
    category: str = "general"
    tags: list[str] = field(default_factory=list)
    source: str = "local"

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "CommandRecord":
        """Create a command record from either normalized or scraped JSON."""

        tags = raw.get("tags") or []
        if isinstance(tags, str):
            tags = [tags]
        return cls(
            command=str(raw.get("command", "")).strip(),
            description=str(raw.get("description", "")).strip(),
            usage=str(raw.get("usage", "")).strip(),
            category=str(raw.get("category", "general") or "general").strip(),
            tags=[str(tag).strip() for tag in tags if str(tag).strip()],
            source=str(raw.get("source", raw.get("tool", "local"))).strip() or "local",
        )

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation."""

        return asdict(self)

    def searchable_text(self) -> str:
        """Return all text that should participate in retrieval."""

        return " ".join(
            [
                self.command,
                self.description,
                self.usage,
                self.category,
                " ".join(self.tags),
                self.source,
            ]
        ).strip()


@dataclass(slots=True)
class CacheRecord:
    """One accepted suggestion stored in the fast prefix cache."""

    prefix_key: str
    suggested_command: str
    confidence_score: float = 1.0
    acceptance_count: int = 1
    last_used: float = field(default_factory=time.time)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "CacheRecord":
        """Create a cache record from persisted JSON."""

        return cls(
            prefix_key=str(raw["prefix_key"]),
            suggested_command=str(raw["suggested_command"]),
            confidence_score=float(raw.get("confidence_score", 1.0)),
            acceptance_count=int(raw.get("acceptance_count", 1)),
            last_used=float(raw.get("last_used", time.time())),
        )

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation."""

        return asdict(self)


@dataclass(slots=True)
class RetrievedCommand:
    """A command returned by the retrieval stage."""

    record: CommandRecord
    score: float

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation."""

        return {"score": self.score, "record": self.record.to_dict()}


@dataclass(slots=True)
class SuggestionResult:
    """Final output from the cache/RAG suggestion pipeline."""

    suggestion: str
    completion: str
    source: str
    confidence: float
    retrieved: list[RetrievedCommand] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation."""

        return {
            "suggestion": self.suggestion,
            "completion": self.completion,
            "source": self.source,
            "confidence": self.confidence,
            "retrieved": [item.to_dict() for item in self.retrieved],
        }
