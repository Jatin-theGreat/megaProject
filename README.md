# InlineCLI Assistant

InlineCLI Assistant is a Kali/Zsh-ready implementation of the first three
objectives from the project SRS:

1. Context Acquisition
2. Fast Prefix Cache Layer
3. Retrieval-Augmented Command Suggestion Engine

This repository intentionally stops at those three objectives. Guardrails,
inline ghost rendering, and command execution are not implemented here.

## What Works Now

- Captures shell context from Kali/Zsh: partial command, working directory,
  recent history, selected environment variables, cursor position, and last
  exit status.
- Uses an OOP prefix cache with LRU eviction and JSON persistence.
- Uses a pure-Python TF-IDF vector retrieval backend to retrieve command
  patterns from a JSONL knowledge base.
- Generates a grounded command suggestion from retrieved records.
- Provides a Zsh widget so professors can see the system working inside a
  terminal with `Ctrl-X Ctrl-S`.
- Includes unit tests and a demo script.

## Project Structure

```text
inlinecli-assistant/
├── data/
│   └── kali_commands.jsonl          # generated/normalized command KB
├── scripts/
│   ├── demo_objectives.sh           # professor-facing objective demo
│   ├── install_kali.sh              # Kali/Zsh install helper
│   └── normalize_kali_json.py       # converts scraped Kali JSON to JSONL KB
├── src/inlinecli/
│   ├── cache.py                     # Objective 2: fast prefix cache
│   ├── cli.py                       # CLI entry point
│   ├── config.py                    # path/config helpers
│   ├── context.py                   # Objective 1: context acquisition
│   ├── domain.py                    # dataclasses/entities
│   ├── kb.py                        # KB loading/normalization support
│   ├── rag.py                       # Objective 3: RAG engine
│   ├── text.py                      # tokenization/text utilities
│   └── resources/
│       └── commands.sample.jsonl    # fallback KB
├── tests/
│   ├── test_cache.py
│   ├── test_context.py
│   └── test_rag.py
└── zsh/
    └── inlinecli.zsh                # Kali/Zsh integration widget
```

## Install On Kali

```bash
git clone https://github.com/YOUR_USERNAME/inlinecli-assistant.git
cd inlinecli-assistant
bash scripts/install_kali.sh
```

Restart the terminal, or run:

```bash
source .venv/bin/activate
source zsh/inlinecli.zsh
```

## Demo Commands

Run each objective separately:

```bash
inlinecli capture --partial "nmap -s" --json
inlinecli suggest --partial "nmap -s" --top-k 3
inlinecli accept --partial "nmap -s" --suggestion "nmap -sV 192.168.1.1"
inlinecli suggest --partial "nmap -s"
```

Run the full professor-facing demo:

```bash
bash scripts/demo_objectives.sh
```

Inside Zsh, type a partial command and press `Ctrl-X Ctrl-S`:

```text
nmap -s
```

The widget inserts the suggested full command into the current Zsh buffer.

## Build Knowledge Base From Kali JSON

If you have the original scraped file:

```bash
inlinecli build-kb \
  --source "/path/to/kali_tools_full.json" \
  --out data/kali_commands.jsonl
```

The app can also run with the compact sample KB included in the package.

## Run Checks

```bash
python -m compileall src tests
python -m unittest discover -s tests
```

## GitHub Upload Checklist

```bash
git init
git add .
git commit -m "Initial InlineCLI objectives 1-3 implementation"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/inlinecli-assistant.git
git push -u origin main
```
