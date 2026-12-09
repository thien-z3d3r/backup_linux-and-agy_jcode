#!/usr/bin/env bash
# jcode-turbo: Manage standalone llama.cpp TurboQuant (b10298-2.1.0) and sync Atomic Chat models into Jcode
set -euo pipefail

TURBO_BIN="$HOME/.local/share/atomic-chat-cli/data/llamacpp-upstream/backends/b12532/linux-cuda-13.5-x64/build/bin/llama-server"
TURBO_LIB="$HOME/.local/share/atomic-chat-cli/data/llamacpp-upstream/backends/b12532/linux-cuda-13.5-x64/build/bin"
MODELS_ROOT="$HOME/.local/share/atomic-chat-cli/data/llamacpp/models"
PID_FILE="/tmp/jcode-turbo-llama.pid"
LOG_FILE="$HOME/.jcode/logs/turboquant-server.log"
PORT="${JCODE_TURBO_PORT:-11435}"
KV_TYPE="${JCODE_TURBO_KV:-q8_0}"

discover_models() {
  find "${MODELS_ROOT}" -type f -name "*.gguf" ! -iname "*DFlash*" | sort
}

resolve_gguf() {
  local query="${1:-qwen36}"
  case "${query,,}" in
    qwen|35b|qwen36|qwen3.6)
      find "${MODELS_ROOT}" -type f -iname "*Qwen3.6-35B-A3B*.gguf" ! -iname "*DFlash*" | head -n1
      ;;
    9b|qwen35|qwen3.5)
      find "${MODELS_ROOT}" -type f -iname "*qwen35-9b*.gguf" | head -n1
      ;;
    *)
      if [ -f "${query}" ]; then
        echo "${query}"
      else
        find "${MODELS_ROOT}" -type f -iname "*${query}*.gguf" ! -iname "*DFlash*" | head -n1
      fi
      ;;
  esac
}

cmd_models() {
  echo "Atomic Chat downloaded GGUF models under ${MODELS_ROOT}:"
  while IFS= read -r gguf; do
    local sz rel
    sz=$(du -h "$gguf" | awk '{print $1}')
    rel="${gguf#${MODELS_ROOT}/}"
    echo "  - ${rel%/*} (${sz}) -> ${gguf}"
  done < <(discover_models)
}

cmd_sync() {
  echo "Syncing Atomic Chat downloaded models into Jcode config..."
  python3 - <<'PY'
import subprocess, json, pathlib

models_root = pathlib.Path("$HOME/.local/share/atomic-chat-cli/data/llamacpp/models")
ggufs = sorted(p for p in models_root.rglob("*.gguf") if "dflash" not in p.name.lower())

# Get or create atc API key without printing it
api_key = None
try:
    r = subprocess.run(["atc", "api", "key", "show", "--reveal", "--json"], capture_output=True, text=True)
    if r.returncode == 0:
        data = json.loads(r.stdout)
        def find_secret(obj):
            if isinstance(obj, dict):
                for k in ("secret", "key", "value", "token", "apiKey", "plaintext"):
                    v = obj.get(k)
                    if isinstance(v, str) and len(v) > 8 and "*" not in v:
                        return v
                for v in obj.values():
                    f = find_secret(v)
                    if f: return f
            elif isinstance(obj, list):
                for x in obj:
                    f = find_secret(x)
                    if f: return f
            return None
        api_key = find_secret(data.get("result"))
except Exception:
    pass

for gguf in ggufs:
    model_id = str(gguf.parent.relative_to(models_root))
    slug = model_id.split("/")[-1].lower().replace(".", "-").replace("_", "-")
    ctx = "65536" if "9b" in slug else "32768"
    if api_key:
        prof = f"atc-{slug[:24]}"
        subprocess.run([
            "jcode", "--no-update", "provider", "add", prof,
            "--base-url", "http://127.0.0.1:1339/v1",
            "--model", model_id,
            "--context-window", ctx,
            "--api-key-env", "ATOMIC_CHAT_API_KEY",
            "--env-file", "atomic_chat.env",
            "--api-key-stdin", "--overwrite", "--quiet"
        ], input=api_key + "\n", text=True, check=False)
        print(f"  Logged in jcode (atc): {prof} -> {model_id} (ctx={ctx})")
    prof_t = f"turbo-{slug[:22]}"
    subprocess.run([
        "jcode", "--no-update", "provider", "add", prof_t,
        "--base-url", "http://127.0.0.1:11435/v1",
        "--model", model_id,
        "--context-window", ctx,
        "--no-api-key", "--auth", "none",
        "--overwrite", "--quiet"
    ], text=True, check=False)
    print(f"  Logged in jcode (direct turbo): {prof_t} -> {model_id} (ctx={ctx})")
PY
}

cmd_start() {
  local sel="${1:-qwen36}"
  local gguf
  gguf=$(resolve_gguf "$sel")
  if [ -z "${gguf}" ] || [ ! -f "${gguf}" ]; then
    echo "Model not found for '${sel}'." >&2
    exit 1
  fi
  if [ -f "${PID_FILE}" ] && kill -0 "$(cat "${PID_FILE}")" 2>/dev/null; then
    echo "jcode-turbo llama-server already running (pid $(cat "${PID_FILE}")) on :${PORT}"
    exit 0
  fi
  local alias_name ctx draft_gguf
  alias_name="$(basename "$(dirname "$(dirname "$gguf")")")/$(basename "$(dirname "$gguf")")"
  ctx="${JCODE_TURBO_CTX:-32768}"
  draft_gguf="$(find "$(dirname "$gguf")" -maxdepth 1 -type f -iname "*DFlash*.gguf" | head -n1 || true)"
  local extra_spec=()
  if [ -n "${draft_gguf}" ] && [ -f "${draft_gguf}" ]; then
    extra_spec=(--model-draft "${draft_gguf}" --spec-type draft-dflash --spec-draft-n-max 2 -ctkd q8_0 -ctvd q8_0 --spec-draft-n-ubatch 64)
  fi
  mkdir -p "$(dirname "${LOG_FILE}")"
  LD_LIBRARY_PATH="${TURBO_LIB}:${LD_LIBRARY_PATH:-}" \
    nohup "${TURBO_BIN}" \
      --host 127.0.0.1 --port "${PORT}" \
      --no-webui --jinja \
      -m "${gguf}" -a "${alias_name}" \
      -ngl -1 --threads 10 --threads-batch 12 --load-mode dio --poll 100 \
      --flash-attn on --cont-batching --parallel 1 \
      -kvu -ctk "${KV_TYPE}" -ctv "${KV_TYPE}" \
      --fit on --fit-ctx "${ctx}" --fit-target 850 \
      "${extra_spec[@]}" \
      > "${LOG_FILE}" 2>&1 &
  echo $! > "${PID_FILE}"
  echo "Started llama-server (${KV_TYPE}, ctx=${ctx}) for ${alias_name} on http://127.0.0.1:${PORT}/v1 (pid $!)"
}

cmd_stop() {
  if [ -f "${PID_FILE}" ]; then
    local pid
    pid=$(cat "${PID_FILE}")
    kill "$pid" 2>/dev/null || true
    rm -f "${PID_FILE}"
    echo "Stopped jcode-turbo server (pid ${pid})"
  else
    echo "jcode-turbo standalone server is not running."
  fi
}

cmd_status() {
  echo "=== TurboQuant Binary ==="
  echo "  ${TURBO_BIN}"
  echo "=== Standalone jcode-turbo (: ${PORT}) ==="
  if [ -f "${PID_FILE}" ] && kill -0 "$(cat "${PID_FILE}")" 2>/dev/null; then
    echo "  RUNNING (pid $(cat "${PID_FILE}"))"
  else
    echo "  stopped"
  fi
  echo "=== Atomic Chat (atc) ==="
  atc status 2>/dev/null || echo "  atc not running"
}

case "${1:-status}" in
  models) cmd_models ;;
  sync)   cmd_sync ;;
  start)  shift; cmd_start "${1:-qwen36}" ;;
  stop)   cmd_stop ;;
  status) cmd_status ;;
  *)
    echo "Usage: jcode-turbo {status|models|sync|start [qwen36]|stop}"
    exit 1
    ;;
esac
