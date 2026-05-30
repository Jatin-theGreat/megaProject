"""Tests for Objective 3: retrieval-augmented suggestion."""

from __future__ import annotations

import unittest

from inlinecli.cache import PrefixCache
from inlinecli.domain import CommandRecord
from inlinecli.context import ContextAcquisitionModule
from inlinecli.kb import CommandKnowledgeBase
from inlinecli.rag import RetrievalAugmentedCommandEngine


class RagEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        records = [
            CommandRecord(
                command="nmap -sV 192.168.1.1",
                description="Detect service versions on a target host.",
                tags=["nmap", "recon"],
            ),
            CommandRecord(
                command="hydra -l admin -P passwords.txt ssh://192.168.1.10",
                description="Try SSH login combinations.",
                tags=["hydra", "password"],
            ),
            CommandRecord(
                command="git status --short",
                description="Show compact Git status.",
                tags=["git"],
            ),
        ]
        self.kb = CommandKnowledgeBase(records)

    def test_retrieves_and_generates_prefix_completion(self) -> None:
        ctx = ContextAcquisitionModule().capture_context(
            partial_cmd="nmap -s",
            working_dir="/home/kali/lab",
            history=["ip addr", "ping 192.168.1.1"],
            env={"PATH": "/usr/bin", "HOME": "/home/kali", "USER": "kali"},
            exit_status=0,
        )
        engine = RetrievalAugmentedCommandEngine(self.kb, top_k=2)

        result = engine.get_suggestion(ctx)

        self.assertIsNotNone(result)
        assert result is not None
        self.assertEqual(result.source, "rag")
        self.assertEqual(result.suggestion, "nmap -sV 192.168.1.1")
        self.assertTrue(result.completion.startswith("V"))
        self.assertGreaterEqual(len(result.retrieved), 1)

    def test_cache_short_circuits_rag(self) -> None:
        cache = PrefixCache()
        cache.update("git s", "git status --short")
        ctx = ContextAcquisitionModule().capture_context(
            partial_cmd="git s",
            history=[],
            env={"PATH": "/usr/bin"},
        )
        engine = RetrievalAugmentedCommandEngine(self.kb, cache=cache, top_k=2)

        result = engine.get_suggestion(ctx)

        self.assertIsNotNone(result)
        assert result is not None
        self.assertEqual(result.source, "cache")
        self.assertEqual(result.suggestion, "git status --short")


if __name__ == "__main__":
    unittest.main()
