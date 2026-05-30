"""Objective 1: context acquisition for Bash/Zsh terminal sessions."""

from __future__ import annotations

import os
from pathlib import Path

from inlinecli.config import DEFAULT_ENV_NAMES
from inlinecli.domain import ShellContext
from inlinecli.text import normalize_space


class ContextAcquisitionModule:
    """Capture shell state without executing or modifying user commands."""

    def __init__(
        self,
        shell_type: str = "zsh",
        history_depth: int = 7,
        env_names: tuple[str, ...] = DEFAULT_ENV_NAMES,
    ) -> None:
        self.shell_type = shell_type
        self.history_depth = history_depth
        self.env_names = env_names

    def capture_context(
        self,
        partial_cmd: str = "",
        cursor_pos: int | None = None,
        working_dir: str | None = None,
        history: list[str] | None = None,
        env: dict[str, str] | None = None,
        exit_status: int | None = None,
    ) -> ShellContext:
        """Capture and return a structured shell context object."""

        env_source = env or dict(os.environ)
        partial = str(partial_cmd)
        cwd = os.path.expanduser(str(working_dir or env_source.get("PWD") or os.getcwd()))
        selected_env = self._select_env_vars(env_source)
        captured_history = history if history is not None else self._read_history(env_source)
        status = self._resolve_exit_status(exit_status, env_source)
        resolved_cursor = len(partial) if cursor_pos is None else int(cursor_pos)

        return ShellContext(
            partial_cmd=partial,
            working_dir=cwd,
            history=captured_history[-self.history_depth :],
            env_vars=selected_env,
            exit_status=status,
            shell=self.shell_type,
            cursor_pos=resolved_cursor,
        )

    def serialise_to_json(self, ctx: ShellContext) -> str:
        """Serialize context as stable JSON."""

        import json

        return json.dumps(ctx.to_dict(), indent=2, sort_keys=True)

    def register_shell_hooks(self) -> None:
        """Document the shell-hook responsibility for the real Zsh layer."""

        raise NotImplementedError(
            "Source zsh/inlinecli.zsh in Zsh; Python does not mutate shell hooks."
        )

    def _select_env_vars(self, env: dict[str, str]) -> dict[str, str]:
        return {
            name: env[name]
            for name in self.env_names
            if name in env and str(env[name]).strip()
        }

    def _resolve_exit_status(
        self, exit_status: int | None, env: dict[str, str]
    ) -> int:
        if exit_status is not None:
            return int(exit_status)
        raw = env.get("INLINECLI_LAST_STATUS", "0")
        try:
            return int(raw)
        except ValueError:
            return 0

    def _read_history(self, env: dict[str, str]) -> list[str]:
        histfile = env.get("HISTFILE")
        if not histfile:
            histfile = str(Path.home() / ".zsh_history")
        return self._read_history_file(Path(histfile).expanduser())

    def _read_history_file(self, path: Path) -> list[str]:
        if not path.exists() or not path.is_file():
            return []

        commands: list[str] = []
        try:
            lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            return []

        for line in lines[-200:]:
            command = self._parse_history_line(line)
            if command:
                commands.append(command)
        return commands[-self.history_depth :]

    def _parse_history_line(self, line: str) -> str:
        raw = line.strip()
        if not raw:
            return ""

        # Zsh extended history format: ": 1710000000:0;command here"
        if raw.startswith(": ") and ";" in raw:
            raw = raw.split(";", 1)[1]

        return normalize_space(raw)
