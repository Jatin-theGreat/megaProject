# InlineCLI Assistant Zsh integration for objectives 1-3.
#
# Usage:
#   source /path/to/inlinecli-assistant/zsh/inlinecli.zsh
#   type a partial command, then press Ctrl-X Ctrl-S

if [[ -z "${ZSH_VERSION:-}" ]]; then
  echo "inlinecli.zsh must be sourced from zsh" >&2
  return 1 2>/dev/null || exit 1
fi

export INLINECLI_LAST_STATUS="${INLINECLI_LAST_STATUS:-0}"
export INLINECLI_CACHE_PATH="${INLINECLI_CACHE_PATH:-$HOME/.cache/inlinecli/prefix_cache.json}"
export INLINECLI_KB_PATH="${INLINECLI_KB_PATH:-$HOME/.config/inlinecli/kali_commands.jsonl}"

_inlinecli_script="${${(%):-%N}:A}"
_inlinecli_root="${_inlinecli_script:h:h}"
if [[ -x "$_inlinecli_root/.venv/bin/inlinecli" ]]; then
  path=("$_inlinecli_root/.venv/bin" $path)
fi

_inlinecli_precmd() {
  export INLINECLI_LAST_STATUS="$?"
}

if [[ -z "${precmd_functions[(r)_inlinecli_precmd]:-}" ]]; then
  precmd_functions+=(_inlinecli_precmd)
fi

_inlinecli_suggest_widget() {
  local current suggestion status_code
  current="$BUFFER"

  suggestion="$(
    INLINECLI_LAST_STATUS="${INLINECLI_LAST_STATUS:-0}" \
    inlinecli suggest \
      --partial "$current" \
      --cursor-pos "$CURSOR" \
      --shell zsh \
      --cache "$INLINECLI_CACHE_PATH" \
      --kb "$INLINECLI_KB_PATH" \
      --plain 2>/dev/null
  )"
  status_code=$?

  if [[ $status_code -eq 0 && -n "$suggestion" ]]; then
    inlinecli accept \
      --partial "$current" \
      --suggestion "$suggestion" \
      --cache "$INLINECLI_CACHE_PATH" >/dev/null 2>&1
    BUFFER="$suggestion"
    CURSOR=${#BUFFER}
  else
    zle -M "InlineCLI: no suggestion"
  fi

  zle redisplay
}

zle -N inlinecli_suggest_widget _inlinecli_suggest_widget
bindkey '^X^S' inlinecli_suggest_widget
