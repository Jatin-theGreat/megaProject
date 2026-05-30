"""Command line interface for InlineCLI objectives 1-3."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from inlinecli.cache import PrefixCache
from inlinecli.config import default_cache_path, default_kb_path, ensure_runtime_dirs
from inlinecli.context import ContextAcquisitionModule
from inlinecli.kb import CommandKnowledgeBase, KaliJsonNormalizer
from inlinecli.rag import RetrievalAugmentedCommandEngine


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""

    parser = build_parser()
    args = parser.parse_args(argv)
    ensure_runtime_dirs()

    try:
        return int(args.func(args))
    except KeyboardInterrupt:
        return 130
    except Exception as exc:  # pragma: no cover - defensive CLI boundary
        print(f"inlinecli error: {exc}", file=sys.stderr)
        return 1


def build_parser() -> argparse.ArgumentParser:
    """Build the argparse command tree."""

    parser = argparse.ArgumentParser(
        prog="inlinecli",
        description="InlineCLI Assistant objectives 1-3 demo.",
    )
    sub = parser.add_subparsers(required=True)

    capture = sub.add_parser("capture", help="capture shell context")
    add_context_args(capture)
    capture.add_argument("--json", action="store_true", help="print full JSON")
    capture.set_defaults(func=cmd_capture)

    suggest = sub.add_parser("suggest", help="suggest a command from cache/RAG")
    add_context_args(suggest)
    suggest.add_argument("--kb", default=str(default_kb_path()), help="JSONL KB path")
    suggest.add_argument(
        "--cache", default=str(default_cache_path()), help="prefix cache JSON path"
    )
    suggest.add_argument("--top-k", type=int, default=3, help="retrieval result count")
    suggest.add_argument("--json", action="store_true", help="print full JSON")
    suggest.add_argument(
        "--plain",
        action="store_true",
        help="print only the suggested command for shell widgets",
    )
    suggest.add_argument(
        "--no-cache", action="store_true", help="skip the fast cache layer"
    )
    suggest.set_defaults(func=cmd_suggest)

    accept = sub.add_parser("accept", help="store an accepted suggestion in cache")
    accept.add_argument("--partial", required=True, help="user-typed prefix")
    accept.add_argument("--suggestion", required=True, help="accepted full command")
    accept.add_argument(
        "--cache", default=str(default_cache_path()), help="prefix cache JSON path"
    )
    accept.set_defaults(func=cmd_accept)

    build_kb = sub.add_parser("build-kb", help="normalize Kali JSON into JSONL KB")
    build_kb.add_argument("--source", required=True, help="scraped JSON or JSONL path")
    build_kb.add_argument("--out", required=True, help="output JSONL path")
    build_kb.add_argument(
        "--max-examples-per-tool",
        type=int,
        default=6,
        help="limit extracted examples per Kali tool page",
    )
    build_kb.set_defaults(func=cmd_build_kb)

    return parser


def add_context_args(parser: argparse.ArgumentParser) -> None:
    """Add reusable shell context arguments."""

    parser.add_argument("--partial", default="", help="current partial command")
    parser.add_argument("--cursor-pos", type=int, default=None, help="cursor position")
    parser.add_argument("--cwd", default=None, help="current working directory")
    parser.add_argument("--shell", default="zsh", help="shell type")
    parser.add_argument("--exit-status", type=int, default=None, help="last exit code")


def cmd_capture(args: argparse.Namespace) -> int:
    """Implement `inlinecli capture`."""

    module = ContextAcquisitionModule(shell_type=args.shell)
    ctx = module.capture_context(
        partial_cmd=args.partial,
        cursor_pos=args.cursor_pos,
        working_dir=args.cwd,
        exit_status=args.exit_status,
    )

    if args.json:
        print(module.serialise_to_json(ctx))
    else:
        print(f"partial_cmd: {ctx.partial_cmd}")
        print(f"working_dir: {ctx.working_dir}")
        print(f"history_count: {len(ctx.history)}")
        print(f"exit_status: {ctx.exit_status}")
        print(f"shell: {ctx.shell}")
    return 0


def cmd_suggest(args: argparse.Namespace) -> int:
    """Implement `inlinecli suggest`."""

    ctx = ContextAcquisitionModule(shell_type=args.shell).capture_context(
        partial_cmd=args.partial,
        cursor_pos=args.cursor_pos,
        working_dir=args.cwd,
        exit_status=args.exit_status,
    )
    kb = CommandKnowledgeBase.load_jsonl(args.kb)
    cache = None if args.no_cache else PrefixCache(persist_path=args.cache)
    engine = RetrievalAugmentedCommandEngine(kb, cache=cache, top_k=args.top_k)
    result = engine.get_suggestion(ctx)

    if result is None:
        return 2

    if args.plain:
        print(result.suggestion)
    elif args.json:
        print(json.dumps(result.to_dict(), indent=2, sort_keys=True))
    else:
        print(f"suggestion: {result.suggestion}")
        print(f"completion: {result.completion}")
        print(f"source: {result.source}")
        print(f"confidence: {result.confidence:.4f}")
        if result.retrieved:
            print("retrieved:")
            for item in result.retrieved:
                print(f"  - {item.score:.4f} :: {item.record.command}")
    return 0


def cmd_accept(args: argparse.Namespace) -> int:
    """Implement `inlinecli accept`."""

    cache = PrefixCache(persist_path=args.cache)
    record = cache.update(args.partial, args.suggestion, confidence_score=1.0)
    cache.save_to_disk()
    print(f"cached: {record.prefix_key} -> {record.suggested_command}")
    return 0


def cmd_build_kb(args: argparse.Namespace) -> int:
    """Implement `inlinecli build-kb`."""

    normalizer = KaliJsonNormalizer(max_examples_per_tool=args.max_examples_per_tool)
    kb = normalizer.normalize_file(args.source)
    output = Path(args.out).expanduser()
    kb.save_jsonl(output)
    print(f"wrote {len(kb)} records to {output}")
    return 0
