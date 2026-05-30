#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"

python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .

mkdir -p "$HOME/.config/inlinecli" "$HOME/.cache/inlinecli"

if [[ -f "$PROJECT_DIR/data/kali_commands.jsonl" ]]; then
  cp "$PROJECT_DIR/data/kali_commands.jsonl" "$HOME/.config/inlinecli/kali_commands.jsonl"
else
  cp "$PROJECT_DIR/src/inlinecli/resources/commands.sample.jsonl" \
    "$HOME/.config/inlinecli/kali_commands.jsonl"
fi

ZSHRC="$HOME/.zshrc"
SOURCE_LINE="source \"$PROJECT_DIR/zsh/inlinecli.zsh\""
if [[ ! -f "$ZSHRC" ]] || ! grep -Fq "$SOURCE_LINE" "$ZSHRC"; then
  {
    echo ""
    echo "# InlineCLI Assistant objectives 1-3"
    echo "$SOURCE_LINE"
  } >> "$ZSHRC"
fi

echo "[OK] InlineCLI installed."
echo "[OK] Restart Zsh or run: source \"$PROJECT_DIR/zsh/inlinecli.zsh\""
echo "[OK] In Zsh, type a partial command and press Ctrl-X Ctrl-S."
