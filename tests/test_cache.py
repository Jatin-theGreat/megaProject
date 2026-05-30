"""Tests for Objective 2: fast prefix cache."""

from __future__ import annotations

import tempfile
from pathlib import Path
import unittest

from inlinecli.cache import PrefixCache


class PrefixCacheTests(unittest.TestCase):
    def test_update_and_exact_lookup(self) -> None:
        cache = PrefixCache(max_size=10)
        cache.update("nmap -s", "nmap -sV 192.168.1.1", confidence_score=0.9)

        record = cache.lookup("nmap -s")

        self.assertIsNotNone(record)
        assert record is not None
        self.assertEqual(record.suggested_command, "nmap -sV 192.168.1.1")
        self.assertEqual(cache.completion_for_prefix("nmap -s", record), "V 192.168.1.1")

    def test_compatible_lookup(self) -> None:
        cache = PrefixCache(max_size=10)
        cache.update("nmap -s", "nmap -sV 192.168.1.1")

        record = cache.lookup("nmap -sV")

        self.assertIsNotNone(record)
        assert record is not None
        self.assertEqual(record.suggested_command, "nmap -sV 192.168.1.1")

    def test_lru_eviction(self) -> None:
        cache = PrefixCache(max_size=2)
        cache.update("a", "alpha")
        cache.update("b", "beta")
        cache.update("c", "charlie")

        self.assertIsNone(cache.lookup("a"))
        self.assertIsNotNone(cache.lookup("b"))
        self.assertIsNotNone(cache.lookup("c"))

    def test_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cache.json"
            cache = PrefixCache(max_size=10, persist_path=path)
            cache.update("git s", "git status --short")
            cache.save_to_disk()

            restored = PrefixCache(max_size=10, persist_path=path)
            record = restored.lookup("git s")

            self.assertIsNotNone(record)
            assert record is not None
            self.assertEqual(record.suggested_command, "git status --short")


if __name__ == "__main__":
    unittest.main()
