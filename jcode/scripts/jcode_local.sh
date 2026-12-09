#!/usr/bin/env bash
# jcode-local: Launch Jcode tuned for local models (TurboQuant / Atomic Chat / Ollama)
# Automatically routes prompts through jcode-kit (BM25 over 1,148 skills, 383 commands,
# 460 agents, 48 plugins), keeps tool schemas minimal, and avoids prompt/MCP bloat.
set -euo pipefail

PROFILE="atomic-local"
MODEL=""
TOOL_PROFILE="minimal"
MCP_MODE="deferred"
TOP_K=2
PIN_SKILLS=""
AUTO_ROUTE=true
MODE="tui"
EXTRA_ARGS=()

usage() {
  cat <<'EOF'
Usage: jcode-local [OPTIONS] [-- JCODE_ARGS...]
       jcode-local [OPTIONS] run "<prompt>"

Options:
  --35b | --qwen36       Use AtomicChat/Qwen3.6-35B-A3B-Q4_K_M (via atc DFlash, default)
  --9b | --qwen35        Use AtomicChat/qwen35-9b-Q4_K_M (via atc TurboQuant 64K+ ctx)
  --ollama               Use local Ollama (qwen2.5-coder:7b-32k)
  --turbo                Use standalone jcode-turbo server (:11435)
  --profile <name>       Explicit jcode provider profile
  --model <id>           Explicit model ID
  --skills <a,b>         Pin specific skill(s)/command(s) into workspace before launch
  --top-k <n>            Max auto-routed skills/commands per `run` prompt (default: 2)
  --no-route             Disable automatic BM25 skill/command injection on `run`
  --full-tools           Use full toolset instead of minimal
  -h, --help             Show this help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --35b|--qwen36)
      PROFILE="atomic-local"
      MODEL="AtomicChat/Qwen3.6-35B-A3B-Q4_K_M"
      shift ;;
    --9b|--qwen35)
      PROFILE="atomic-qwen35-9b"
      MODEL="AtomicChat/qwen35-9b-Q4_K_M"
      shift ;;
    --ollama)
      PROFILE="ollama-qwen"
      MODEL="qwen2.5-coder:7b-32k"
      shift ;;
    --turbo)
      PROFILE="turbo-qwen36"
      shift ;;
    --profile)
      PROFILE="$2"; shift 2 ;;
    --model)
      MODEL="$2"; shift 2 ;;
    --skills)
      PIN_SKILLS="$2"; shift 2 ;;
    --top-k)
      TOP_K="$2"; shift 2 ;;
    --no-route)
      AUTO_ROUTE=false; shift ;;
    --full-tools)
      TOOL_PROFILE="full"; shift ;;
    -h|--help)
      usage; exit 0 ;;
    run)
      MODE="run"; shift
      break ;;
    --)
      shift; EXTRA_ARGS+=("$@"); break ;;
    *)
      EXTRA_ARGS+=("$1"); shift ;;
  esac
done

# Pin explicit requested skills/commands into ./.jcode/skills if requested
if [ -n "$PIN_SKILLS" ]; then
  IFS=',' read -ra SK_ARR <<< "$PIN_SKILLS"
  jcode-kit pin "${SK_ARR[@]}" >/dev/null
fi

COMMON_ARGS=(
  --no-update
  --provider-profile "$PROFILE"
  --tool-profile "$TOOL_PROFILE"
  --mcp-tools "$MCP_MODE"
  --mcp-tools-token-threshold 1500
)
if [ -n "$MODEL" ]; then
  COMMON_ARGS+=(--model "$MODEL")
fi

if [ "$MODE" = "run" ]; then
  PROMPT="${1:-}"
  shift || true
  if [ -z "$PROMPT" ]; then
    echo "Error: 'run' requires a prompt string." >&2
    exit 1
  fi
  if [ "$AUTO_ROUTE" = true ] && [ "$TOP_K" -gt 0 ]; then
    ROUTED=$(jcode-kit route "$PROMPT" --top-k "$TOP_K" --max-chars 2600 || true)
    if [ -n "$ROUTED" ]; then
      PROMPT="${ROUTED}

User request:
${PROMPT}"
    fi
  fi
  exec jcode "${COMMON_ARGS[@]}" "${EXTRA_ARGS[@]}" run "$PROMPT" "$@"
else
  exec jcode "${COMMON_ARGS[@]}" "${EXTRA_ARGS[@]}"
fi
