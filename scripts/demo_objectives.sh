#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"

if [[ -d ".venv" ]]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate
fi

CACHE_FILE="${PROJECT_DIR}/.inlinecli/demo_prefix_cache.json"
mkdir -p "${PROJECT_DIR}/.inlinecli"
rm -f "$CACHE_FILE"

echo "== Objective 1: Context Acquisition =="
inlinecli capture --partial "nmap -s" --shell zsh --cwd "$PROJECT_DIR" --json

echo
echo "== Objective 3: RAG Engine Before Cache =="
inlinecli suggest --partial "nmap -s" --shell zsh --cache "$CACHE_FILE" --top-k 3

echo
echo "== Objective 2: Fast Cache Update =="
inlinecli accept \
  --partial "nmap -s" \
  --suggestion "nmap -sV 192.168.1.1" \
  --cache "$CACHE_FILE"

echo
echo "== Objective 2: Fast Cache Hit =="
inlinecli suggest --partial "nmap -s" --shell zsh --cache "$CACHE_FILE" --top-k 3
