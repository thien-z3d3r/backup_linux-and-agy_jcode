#!/usr/bin/env bash
# install.sh - Deploy Jcode config & skills to local or other agent directories

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

MODE="symlink"     # "symlink" or "copy"
TARGET_AGENT="jcode"
TARGET_DIR=""
BACKUP_EXISTING=true

print_usage() {
  cat << EOF
Usage: $0 [OPTIONS]

Options:
  --mode <symlink|copy>       Installation mode (default: symlink)
  --agent <name>              Target agent: jcode, claude, gemini, hermes, all (default: jcode)
  --target <dir>              Explicit custom target directory
  --no-backup                 Do not create backups of existing configuration
  --help                      Show this help message

Examples:
  # Install/symlink config to ~/.jcode:
  $0

  # Install skills to Claude Code (~/.claude/skills):
  $0 --agent claude

  # Install skills to Hermes Agent (~/.hermes/skills):
  $0 --agent hermes

  # Install to all detected agents on this machine:
  $0 --agent all

  # Copy (rather than symlink) to a custom container directory:
  $0 --target /opt/agent_env --mode copy
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --mode)
      MODE="$2"
      shift 2
      ;;
    --agent)
      TARGET_AGENT="$2"
      shift 2
      ;;
    --target)
      TARGET_DIR="$2"
      shift 2
      ;;
    --no-backup)
      BACKUP_EXISTING=false
      shift
      ;;
    --help)
      print_usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1"
      print_usage
      exit 1
      ;;
  esac
done

backup_if_needed() {
  local dir="$1"
  if [ "$BACKUP_EXISTING" = true ] && [ -e "$dir" ]; then
    local ts
    ts=$(date +%Y%m%d_%H%M%S)
    local bak="${dir}.bak.${ts}"
    echo "Creating backup of ${dir} -> ${bak}"
    cp -r "$dir" "$bak"
  fi
}

install_to_jcode() {
  local target="${1:-${HOME}/.jcode}"
  echo ">>> Installing to Jcode at: ${target}"
  mkdir -p "${target}"
  
  # 1. Config files
  for f in config.toml prompt-overlay.md keymap-snapshot.json setup_hints.json; do
    local src_file="${BASE_DIR}/config/${f}"
    local dst_file="${target}/${f}"
    if [ -f "$src_file" ]; then
      if [ -f "$dst_file" ] && [ "$BACKUP_EXISTING" = true ]; then
        cp "$dst_file" "${dst_file}.bak.$(date +%Y%m%d_%H%M%S)"
      fi
      if [ "$MODE" = "symlink" ]; then
        ln -sf "$src_file" "$dst_file"
      else
        cp "$src_file" "$dst_file"
      fi
      echo "  Deployed ${f} (${MODE})"
    fi
  done

  # 2. Skills (deploy curated core to jcode to avoid 40k+ prompt bloat; use jcode-kit for the full 2,000+ library)
  local skills_target="${target}/skills"
  if [ -d "$skills_target" ]; then
    backup_if_needed "$skills_target"
  fi
  rm -rf "$skills_target"
  mkdir -p "$skills_target"

  local core_skills=(
    library-router
    backend-architect
    systematic-debugging
    tdd
    code-review
    clean-code
    security-review
    frontend-design
    design-taste-frontend
    remove-claude-marks
    graphify
  )
  echo "  Deploying curated core skills into ${skills_target}..."
  for sname in "${core_skills[@]}"; do
    local skill="${BASE_DIR}/skills/${sname}"
    if [ -d "$skill" ]; then
      if [ "$MODE" = "symlink" ]; then
        ln -sfn "$skill" "${skills_target}/${sname}"
      else
        cp -r "$skill" "${skills_target}/${sname}"
      fi
    fi
  done
  mkdir -p "${HOME}/.local/bin"
  ln -sf "${BASE_DIR}/scripts/jcode_kit.py" "${HOME}/.local/bin/jcode-kit"
  ln -sf "${BASE_DIR}/scripts/jcode_local.sh" "${HOME}/.local/bin/jcode-local"
  ln -sf "${BASE_DIR}/scripts/jcode_turbo.sh" "${HOME}/.local/bin/jcode-turbo"
  ln -sf "${BASE_DIR}/scripts/jcode-graphify-hook" "${HOME}/.local/bin/jcode-graphify-hook"
  echo "  Deployed $(ls "${skills_target}" | wc -l) core skills to ${skills_target} (full library indexed via jcode-kit)"
}

install_skills_to_dir() {
  local target_skills_dir="$1"
  local agent_name="$2"
  echo ">>> Deploying skills to ${agent_name} at: ${target_skills_dir}"
  mkdir -p "${target_skills_dir}"
  
  if [ "$MODE" = "symlink" ]; then
    for skill in "${BASE_DIR}/skills"/*; do
      local sname
      sname=$(basename "$skill")
      ln -sfn "$skill" "${target_skills_dir}/${sname}"
    done
  else
    cp -r "${BASE_DIR}/skills"/* "${target_skills_dir}/"
  fi
  echo "  Deployed $(ls "${target_skills_dir}" | wc -l) skills to ${target_skills_dir}"
}

if [ -n "$TARGET_DIR" ]; then
  if [ "$TARGET_AGENT" = "jcode" ]; then
    install_to_jcode "$TARGET_DIR"
  else
    install_skills_to_dir "$TARGET_DIR" "custom"
  fi
  echo "Installation complete!"
  exit 0
fi

case "$TARGET_AGENT" in
  jcode)
    install_to_jcode "${HOME}/.jcode"
    ;;
  claude)
    install_skills_to_dir "${HOME}/.claude/skills" "Claude Code"
    ;;
  gemini)
    install_skills_to_dir "${HOME}/.gemini/skills" "Gemini / Antigravity"
    ;;
  hermes)
    install_skills_to_dir "${HOME}/.hermes/skills" "Hermes"
    ;;
  agents)
    install_skills_to_dir "${HOME}/.agents/skills" "Generic Agents"
    ;;
  all)
    echo "Installing to all detected agent directories..."
    install_to_jcode "${HOME}/.jcode"
    [ -d "${HOME}/.claude" ] && install_skills_to_dir "${HOME}/.claude/skills" "Claude Code"
    [ -d "${HOME}/.hermes" ] && install_skills_to_dir "${HOME}/.hermes/skills" "Hermes"
    [ -d "${HOME}/.gemini" ] && install_skills_to_dir "${HOME}/.gemini/skills" "Gemini / Antigravity"
    [ -d "${HOME}/.agents" ] && install_skills_to_dir "${HOME}/.agents/skills" "Agents"
    ;;
  *)
    echo "Unknown agent: ${TARGET_AGENT}"
    print_usage
    exit 1
    ;;
esac

echo ""
echo "=== Deployment to ${TARGET_AGENT} finished successfully! ==="
