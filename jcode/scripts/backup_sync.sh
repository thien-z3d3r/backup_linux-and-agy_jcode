#!/usr/bin/env bash
# backup_sync.sh - Pull latest configurations and skills from live ~/.jcode and system into this repository

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo "=== Syncing live Jcode settings to ${BASE_DIR} ==="

# 1. Sync config files (skip when source and destination resolve to the same symlink target)
echo "Syncing config files from ~/.jcode and home..."
sync_if_diff() {
  local src="$1" dst="$2"
  if [ -f "$src" ]; then
    if [ -e "$dst" ] && [ "$(readlink -f "$src")" = "$(readlink -f "$dst")" ]; then
      return 0
    fi
    cp -v "$src" "$dst"
  fi
}
sync_if_diff "${HOME}/.jcode/config.toml" "${BASE_DIR}/config/config.toml"
sync_if_diff "${HOME}/.jcode/prompt-overlay.md" "${BASE_DIR}/config/prompt-overlay.md"
sync_if_diff "${HOME}/.jcode/keymap-snapshot.json" "${BASE_DIR}/config/keymap-snapshot.json"
sync_if_diff "${HOME}/.jcode/setup_hints.json" "${BASE_DIR}/config/setup_hints.json"
sync_if_diff "${HOME}/AGENTS.md" "${BASE_DIR}/config/AGENTS.md"
sync_if_diff "${HOME}/GEMINI.md" "${BASE_DIR}/config/GEMINI.md"

# 2. Sync skills from vault/live and regenerate manifest over full jcode_cfg/skills vault
echo "Syncing skills & regenerating manifest..."
python3 "${SCRIPT_DIR}/sync_skills.py" "${BASE_DIR}/skills" "${BASE_DIR}/skills" "${BASE_DIR}/manifest.json"
command -v jcode-kit >/dev/null 2>&1 && jcode-kit index || true

# 3. Run verification
echo "Running verification..."
"${SCRIPT_DIR}/verify.sh"

echo "=== Sync completed successfully! ==="
