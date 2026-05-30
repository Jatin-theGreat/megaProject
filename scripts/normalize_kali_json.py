#!/usr/bin/env python3
"""Normalize scraped Kali JSON into InlineCLI JSONL records."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="scraped JSON or JSONL path")
    parser.add_argument("--out", required=True, help="output JSONL path")
    parser.add_argument("--max-examples-per-tool", type=int, default=6)
    args = parser.parse_args()

    repo_src = Path(__file__).resolve().parents[1] / "src"
    sys.path.insert(0, str(repo_src))

    from inlinecli.kb import KaliJsonNormalizer

    normalizer = KaliJsonNormalizer(max_examples_per_tool=args.max_examples_per_tool)
    kb = normalizer.normalize_file(args.source)
    kb.save_jsonl(args.out)
    print(f"wrote {len(kb)} records to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
