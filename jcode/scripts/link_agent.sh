#!/usr/bin/env bash
# link_agent.sh - Quick link tool to share Jcode configuration & skills with other agents

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo "=== Agent Skill & Config Linker ==="
echo "Source: ${BASE_DIR}"

link_skills_to() {
  local target_dir="$1"
  local agent_name="$2"
  echo "Linking skills to ${agent_name} (${target_dir})..."
  mkdir -p "${target_dir}"
  for skill in "${BASE_DIR}/skills"/*; do
    local sname
    sname=$(basename "$skill")
    ln -sfn "$skill" "${target_dir}/${sname}"
  done
  echo "-> Linked $(ls "${target_dir}" | wc -l) skills for ${agent_name}."
}

# Auto-detect existing agent directories
FOUND=0

if [ -d "${HOME}/.claude" ]; then
  link_skills_to "${HOME}/.claude/skills" "Claude Code"
  FOUND=$((FOUND + 1))
fi

if [ -d "${HOME}/.hermes" ]; then
  link_skills_to "${HOME}/.hermes/skills" "Hermes Agent"
  FOUND=$((FOUND + 1))
fi

if [ -d "${HOME}/.gemini" ]; then
  link_skills_to "${HOME}/.gemini/skills" "Gemini Agent"
  FOUND=$((FOUND + 1))
fi

if [ -d "${HOME}/.agents" ]; then
  link_skills_to "${HOME}/.agents/skills" "Global Agents"
  FOUND=$((FOUND + 1))
fi

if [ "$FOUND" -eq 0 ]; then
  echo "No other agent directories detected automatically. You can specify one with install.sh:"
  echo "  ${BASE_DIR}/scripts/install.sh --target /path/to/agent/skills"
else
  echo ""
  echo "Successfully linked skills across ${FOUND} agent environment(s)!"
fi
