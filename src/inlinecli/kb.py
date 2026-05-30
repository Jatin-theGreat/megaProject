"""Knowledge-base loading and Kali JSON normalization."""

from __future__ import annotations

import json
from pathlib import Path
import re
from urllib.parse import urlparse

from inlinecli.domain import CommandRecord
from inlinecli.text import ascii_clean, command_tool, normalize_space

PROMPT_RE = re.compile(r"(?:^|\n)[^\n#]{0,80}#\s*([^\n]+)")


class CommandKnowledgeBase:
    """Collection wrapper for command records used by the RAG engine."""

    def __init__(self, records: list[CommandRecord]):
        self.records = [record for record in records if record.command.strip()]

    @classmethod
    def load_jsonl(cls, path: str | Path) -> "CommandKnowledgeBase":
        """Load normalized command records from a JSONL file."""

        records: list[CommandRecord] = []
        path_obj = Path(path).expanduser()
        with path_obj.open("r", encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                raw = json.loads(line)
                record = CommandRecord.from_dict(raw)
                if record.command:
                    records.append(record)
        return cls(records)

    def save_jsonl(self, path: str | Path) -> None:
        """Save records as normalized JSONL."""

        path_obj = Path(path).expanduser()
        path_obj.parent.mkdir(parents=True, exist_ok=True)
        with path_obj.open("w", encoding="utf-8", newline="\n") as handle:
            for record in self.records:
                handle.write(json.dumps(record.to_dict(), sort_keys=True) + "\n")

    def __len__(self) -> int:
        return len(self.records)


class KaliJsonNormalizer:
    """Convert scraped Kali documentation JSON into command records."""

    def __init__(self, max_examples_per_tool: int = 6):
        self.max_examples_per_tool = max_examples_per_tool

    def normalize_file(self, source: str | Path) -> CommandKnowledgeBase:
        """Normalize either raw JSON list data or already-cleaned JSONL data."""

        source_path = Path(source).expanduser()
        if source_path.suffix.lower() == ".jsonl":
            return self._normalize_cleaned_jsonl(source_path)
        return self._normalize_raw_json(source_path)

    def _normalize_cleaned_jsonl(self, source: Path) -> CommandKnowledgeBase:
        records: list[CommandRecord] = []
        seen: set[str] = set()

        with source.open("r", encoding="utf-8", errors="ignore") as handle:
            for line in handle:
                if not line.strip():
                    continue
                raw = json.loads(line)
                command = normalize_space(ascii_clean(raw.get("command", "")))
                if not command or command in seen:
                    continue
                seen.add(command)
                records.append(
                    CommandRecord(
                        command=command,
                        description=ascii_clean(raw.get("description", ""))[:300],
                        usage=ascii_clean(raw.get("usage", ""))[:300],
                        category=ascii_clean(raw.get("category", "kali")) or "kali",
                        tags=[ascii_clean(tag) for tag in raw.get("tags", [])],
                        source=ascii_clean(raw.get("tool", "kali")),
                    )
                )
        return CommandKnowledgeBase(records)

    def _normalize_raw_json(self, source: Path) -> CommandKnowledgeBase:
        payload = json.loads(source.read_text(encoding="utf-8", errors="ignore"))
        if not isinstance(payload, list):
            raise ValueError("expected the Kali JSON root to be a list")

        records: list[CommandRecord] = []
        seen: set[str] = set()

        for item in payload:
            if not isinstance(item, dict):
                continue
            tool = self._tool_from_link(str(item.get("link", "")))
            syntax_items = item.get("syntax") or []
            examples = self._extract_examples(syntax_items, tool)

            if not examples and tool:
                examples = [tool]

            for example in examples[: self.max_examples_per_tool]:
                command = normalize_space(ascii_clean(example))
                if not command or command in seen:
                    continue
                seen.add(command)
                records.append(
                    CommandRecord(
                        command=command,
                        description=f"Kali command pattern for {tool or command_tool(command)}",
                        usage=command,
                        category="kali",
                        tags=[tool] if tool else [],
                        source="kali_tools_full",
                    )
                )

        return CommandKnowledgeBase(records)

    def _extract_examples(self, syntax_items: list[object], tool: str) -> list[str]:
        examples: list[str] = []
        for syntax in syntax_items:
            text = str(syntax)
            for match in PROMPT_RE.finditer(text):
                command = normalize_space(match.group(1))
                if not command:
                    continue
                if tool and command_tool(command) != tool.lower():
                    continue
                examples.append(command)
        return self._dedupe(examples)

    def _tool_from_link(self, link: str) -> str:
        parsed = urlparse(link)
        fragment = parsed.fragment.strip("/")
        if fragment:
            return fragment.lower()
        parts = [part for part in parsed.path.split("/") if part]
        return parts[-1].lower() if parts else ""

    def _dedupe(self, values: list[str]) -> list[str]:
        seen: set[str] = set()
        output: list[str] = []
        for value in values:
            key = value.lower()
            if key in seen:
                continue
            seen.add(key)
            output.append(value)
        return output
