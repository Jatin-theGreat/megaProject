"""Tests for Objective 1: context acquisition."""

from __future__ import annotations

import tempfile
from pathlib import Path
import unittest

from inlinecli.context import ContextAcquisitionModule


class ContextAcquisitionTests(unittest.TestCase):
    def test_capture_context_from_supplied_values(self) -> None:
        module = ContextAcquisitionModule(shell_type="zsh", history_depth=2)
        ctx = module.capture_context(
            partial_cmd="nmap -s",
            cursor_pos=7,
            working_dir="/tmp/project",
            history=["ls", "pwd", "git status"],
            env={"PATH": "/usr/bin", "HOME": "/home/kali", "USER": "kali"},
            exit_status=0,
        )

        self.assertEqual(ctx.partial_cmd, "nmap -s")
        self.assertEqual(ctx.cursor_pos, 7)
        self.assertEqual(ctx.working_dir, "/tmp/project")
        self.assertEqual(ctx.history, ["pwd", "git status"])
        self.assertEqual(ctx.env_vars["USER"], "kali")
        self.assertEqual(ctx.exit_status, 0)
        self.assertEqual(ctx.shell, "zsh")

    def test_parse_zsh_extended_history(self) -> None:
        module = ContextAcquisitionModule(history_depth=5)
        command = module._parse_history_line(": 1710000000:0;nmap -sV 127.0.0.1")
        self.assertEqual(command, "nmap -sV 127.0.0.1")

    def test_read_history_file_tail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ".zsh_history"
            path.write_text(
                ": 1:0;ls\n: 2:0;pwd\n: 3:0;nmap -sV 127.0.0.1\n",
                encoding="utf-8",
            )
            module = ContextAcquisitionModule(history_depth=2)
            self.assertEqual(
                module._read_history_file(path), ["pwd", "nmap -sV 127.0.0.1"]
            )


if __name__ == "__main__":
    unittest.main()
