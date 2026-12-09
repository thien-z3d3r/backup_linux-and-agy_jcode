#!/usr/bin/env bash
# Verify health and integrity of jcode_cfg repository

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo "=== Verifying Jcode Configuration Backup ==="
echo "Location: ${BASE_DIR}"

ERRORS=0

# 1. Check Config Files
echo -n "Checking config files... "
for f in config/config.toml config/prompt-overlay.md config/AGENTS.md config/keymap-snapshot.json config/setup_hints.json; do
  if [ ! -f "${BASE_DIR}/${f}" ]; then
    echo "FAILED: Missing ${f}"
    ERRORS=$((ERRORS + 1))
  fi
done
echo "OK"

# 2. Check TOML syntax with python
echo -n "Validating TOML syntax... "
python3 -c "
import tomllib
with open('${BASE_DIR}/config/config.toml', 'rb') as f:
    tomllib.load(f)
" 2>/dev/null && echo "OK" || { echo "FAILED: config.toml syntax error"; ERRORS=$((ERRORS + 1)); }

# 3. Check Skills Integrity
echo -n "Validating skills integrity... "
BROKEN_LINKS=$(find "${BASE_DIR}/skills" -xtype l | wc -l)
if [ "$BROKEN_LINKS" -ne 0 ]; then
  echo "FAILED: Found ${BROKEN_LINKS} broken symlinks in skills!"
  ERRORS=$((ERRORS + 1))
else
  TOTAL_SKILLS=$(ls "${BASE_DIR}/skills" | wc -l)
  echo "OK (${TOTAL_SKILLS} total skills, 0 broken symlinks)"
fi

# 4. Check Manifest
echo -n "Validating manifest.json... "
if [ -f "${BASE_DIR}/manifest.json" ]; then
  python3 -c "
import json
with open('${BASE_DIR}/manifest.json') as f:
    data = json.load(f)
assert data.get('total_skill_entries', 0) > 0
" 2>/dev/null && echo "OK" || { echo "FAILED: invalid manifest.json"; ERRORS=$((ERRORS + 1)); }
else
  echo "FAILED: Missing manifest.json"
  ERRORS=$((ERRORS + 1))
fi

echo "=========================================="
if [ "$ERRORS" -eq 0 ]; then
  echo "All integrity checks PASSED!"
  exit 0
else
  echo "${ERRORS} check(s) FAILED!"
  exit 1
fi
