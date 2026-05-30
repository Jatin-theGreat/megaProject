"""Objective 2: fast prefix cache for accepted command suggestions."""

from __future__ import annotations

from collections import OrderedDict
import json
from pathlib import Path
import time

from inlinecli.domain import CacheRecord
from inlinecli.text import completion_for, normalize_prefix


class PrefixCache:
    """LRU cache keyed by partial command prefixes."""

    def __init__(self, max_size: int = 1000, persist_path: str | Path | None = None):
        self.max_size = max_size
        self.persist_path = Path(persist_path).expanduser() if persist_path else None
        self.store: OrderedDict[str, CacheRecord] = OrderedDict()
        if self.persist_path:
            self.load_from_disk()

    def lookup(self, prefix: str) -> CacheRecord | None:
        """Return a cached suggestion for an exact or compatible prefix."""

        key = normalize_prefix(prefix)
        if not key:
            return None

        if key in self.store:
            record = self.store.pop(key)
            record.last_used = time.time()
            self.store[key] = record
            return record

        compatible = self._find_compatible_record(prefix)
        if compatible:
            compatible.last_used = time.time()
            self.store.move_to_end(compatible.prefix_key)
        return compatible

    def update(
        self,
        prefix: str,
        suggested_command: str,
        confidence_score: float = 1.0,
    ) -> CacheRecord:
        """Insert or refresh a cache record after user acceptance."""

        key = normalize_prefix(prefix)
        if not key:
            raise ValueError("prefix cannot be empty")

        command = str(suggested_command).strip()
        if not command:
            raise ValueError("suggested_command cannot be empty")

        existing = self.store.pop(key, None)
        if existing:
            existing.suggested_command = command
            existing.acceptance_count += 1
            existing.confidence_score = max(existing.confidence_score, confidence_score)
            existing.last_used = time.time()
            record = existing
        else:
            record = CacheRecord(
                prefix_key=key,
                suggested_command=command,
                confidence_score=confidence_score,
            )

        self.store[key] = record
        self._evict_if_needed()
        return record

    def save_to_disk(self) -> None:
        """Persist the cache as JSON."""

        if not self.persist_path:
            return
        self.persist_path.parent.mkdir(parents=True, exist_ok=True)
        payload = [record.to_dict() for record in self.store.values()]
        self.persist_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def load_from_disk(self) -> None:
        """Load persisted cache records if the JSON file exists."""

        if not self.persist_path or not self.persist_path.exists():
            return

        try:
            payload = json.loads(self.persist_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return

        self.store.clear()
        for item in payload:
            try:
                record = CacheRecord.from_dict(item)
            except (KeyError, TypeError, ValueError):
                continue
            self.store[record.prefix_key] = record
        self._evict_if_needed()

    def completion_for_prefix(self, prefix: str, record: CacheRecord) -> str:
        """Return the command suffix represented by a cache hit."""

        return completion_for(prefix, record.suggested_command)

    def _find_compatible_record(self, prefix: str) -> CacheRecord | None:
        key = normalize_prefix(prefix)
        best: CacheRecord | None = None
        best_len = -1

        for cached_key, record in self.store.items():
            command = normalize_prefix(record.suggested_command)
            if command.startswith(key) and len(cached_key) > best_len:
                best = record
                best_len = len(cached_key)

        return best

    def _evict_if_needed(self) -> None:
        while len(self.store) > self.max_size:
            self.store.popitem(last=False)
