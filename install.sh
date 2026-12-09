#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TS="$(date +%Y%m%d_%H%M%S)"
BACKUP_ROOT="$HOME/.config-restore-backup-$TS"

DO_ARCHCRAFT=false
DO_DOTFILES=false
DO_NVIM=false
DO_ANTIGRAVITY=false
DO_JCODE=false
DO_SKILLS=false
FORCE_MCP=false
DRY_RUN=false

usage() {
  cat <<'EOF'
Usage: ./install.sh [OPTIONS]

Restore backed-up Linux (Archcraft bspwm + dotfiles), Neovim, Antigravity,
Jcode, and unified skills/plugins/MCP configs.

Options:
  --all           Restore everything (Linux + Neovim + shared skills + Antigravity + Jcode)
  --linux         Restore Archcraft bspwm + dotfiles + Neovim + extra configs + scripts
  --archcraft     Restore only Archcraft bspwm, rofi, icons, wallpapers, custom icon fonts
  --dotfiles      Restore only shell/terminal/app dotfiles, extra-config, and scripts
  --nvim          Restore only Neovim config (~/.config/nvim)
  --skills        Restore shared skill vault (1,180 skills), templates, AGENTS.md, GEMINI.md
  --antigravity   Restore Antigravity config, 50 plugins, and MCP template (implies --skills)
  --jcode         Restore Jcode config, plugins, scripts, active skills, and MCP template (implies --skills)
  --force-mcp     Overwrite existing mcp_config.json / mcp.json even if already present
  --dry-run       Print actions without modifying files
  -h, --help      Show this help message
EOF
}

if [[ $# -eq 0 ]]; then
  usage
  exit 0
fi

while [[ $# -gt 0 ]]; do
  case "$1" in
    --all)
      DO_ARCHCRAFT=true
      DO_DOTFILES=true
      DO_NVIM=true
      DO_SKILLS=true
      DO_ANTIGRAVITY=true
      DO_JCODE=true
      shift
      ;;
    --linux)
      DO_ARCHCRAFT=true
      DO_DOTFILES=true
      DO_NVIM=true
      shift
      ;;
    --archcraft)
      DO_ARCHCRAFT=true
      shift
      ;;
    --dotfiles)
      DO_DOTFILES=true
      shift
      ;;
    --nvim)
      DO_NVIM=true
      shift
      ;;
    --skills)
      DO_SKILLS=true
      shift
      ;;
    --antigravity)
      DO_SKILLS=true
      DO_ANTIGRAVITY=true
      shift
      ;;
    --jcode)
      DO_SKILLS=true
      DO_JCODE=true
      shift
      ;;
    --force-mcp)
      FORCE_MCP=true
      shift
      ;;
    --dry-run)
      DRY_RUN=true
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage
      exit 1
      ;;
  esac
done

run() {
  if $DRY_RUN; then
    printf '[dry-run] %s\n' "$*"
  else
    "$@"
  fi
}

backup_path() {
  local target="$1"
  if [[ -e "$target" || -L "$target" ]]; then
    local rel="${target#"$HOME/"}"
    local dest="$BACKUP_ROOT/$rel"
    run mkdir -p "$(dirname "$dest")"
    run cp -a "$target" "$dest"
  fi
}

render_home_template() {
  local src="$1"
  local dst="$2"
  if $DRY_RUN; then
    printf '[dry-run] render %s -> %s (__HOME__ => %s)\n' "$src" "$dst" "$HOME"
  else
    mkdir -p "$(dirname "$dst")"
    sed "s|__HOME__|$HOME|g" "$src" > "$dst"
  fi
}

install_archcraft() {
  echo "==> Restoring Archcraft BSPWM config, rofi, icons, wallpapers, custom icon fonts..."
  backup_path "$HOME/.config/bspwm"
  backup_path "$HOME/.config/rofi"
  run mkdir -p "$HOME/.config" "$HOME/.local/share/icons/archcraft" \
    "$HOME/.local/share/backgrounds/archcraft" "$HOME/.local/share/fonts/archcraft/icon-fonts"

  run rm -rf "$HOME/.config/bspwm"
  run cp -a "$REPO_DIR/linux/archcraft/bspwm" "$HOME/.config/bspwm"
  render_home_template \
    "$REPO_DIR/linux/archcraft/bspwm/themes/networkmenu_config.ini" \
    "$HOME/.config/bspwm/themes/networkmenu_config.ini"

  run rm -rf "$HOME/.config/rofi"
  run cp -a "$REPO_DIR/linux/archcraft/rofi" "$HOME/.config/rofi"
  run cp -a "$REPO_DIR/linux/archcraft/icons/." "$HOME/.local/share/icons/archcraft/"
  run cp -a "$REPO_DIR/linux/archcraft/backgrounds/." "$HOME/.local/share/backgrounds/archcraft/"

  for f in "$REPO_DIR/linux/archcraft/fonts"/*.ttf "$REPO_DIR/linux/archcraft/fonts"/*.bdf; do
    [[ -f "$f" ]] && run cp -a "$f" "$HOME/.local/share/fonts/archcraft/icon-fonts/"
  done

  if command -v fc-cache >/dev/null 2>&1; then
    run fc-cache -f "$HOME/.local/share/fonts" || true
  fi
}

install_dotfiles() {
  echo "==> Restoring Linux dotfiles, ~/.config entries, systemd units, and scripts..."
  run mkdir -p "$HOME/.config" "$HOME/bin" "$HOME/.local/bin" "$HOME/.config/systemd/user"

  # Home dotfiles (never overwrite existing ~/.gitconfig automatically)
  for item in "$REPO_DIR/linux/dotfiles/home"/.* "$REPO_DIR/linux/dotfiles/home"/*; do
    [[ -e "$item" ]] || continue
    local base
    base="$(basename "$item")"
    [[ "$base" == "." || "$base" == ".." || "$base" == ".gitconfig.example" ]] && continue
    backup_path "$HOME/$base"
    run rm -rf "$HOME/$base"
    run cp -a "$item" "$HOME/$base"
  done
  if [[ ! -f "$HOME/.gitconfig" ]]; then
    run cp "$REPO_DIR/linux/dotfiles/home/.gitconfig.example" "$HOME/.gitconfig"
    echo "    Created ~/.gitconfig from template (edit user.name & user.email)."
  fi

  # ~/.config entries from dotfiles
  for item in "$REPO_DIR/linux/dotfiles/config"/*; do
    [[ -e "$item" ]] || continue
    local base
    base="$(basename "$item")"
    backup_path "$HOME/.config/$base"
    run rm -rf "$HOME/.config/$base"
    run cp -a "$item" "$HOME/.config/$base"
  done
  # Keep ~/.zshrc pointing at ~/.config/zsh/.zshrc
  if [[ -f "$HOME/.config/zsh/.zshrc" ]]; then
    run ln -sfn "$HOME/.config/zsh/.zshrc" "$HOME/.zshrc"
  fi

  # bash_scripts -> ~/bin/bash_scripts
  backup_path "$HOME/bin/bash_scripts"
  run rm -rf "$HOME/bin/bash_scripts"
  run cp -a "$REPO_DIR/linux/dotfiles/bash_scripts" "$HOME/bin/bash_scripts"

  # Extra ~/.config directories
  for item in "$REPO_DIR/linux/extra-config"/*; do
    [[ -e "$item" ]] || continue
    local base
    base="$(basename "$item")"
    if [[ "$base" == "systemd-user" ]]; then
      for svc in "$item"/*.service; do
        [[ -f "$svc" ]] && run cp -a "$svc" "$HOME/.config/systemd/user/"
      done
    elif [[ "$base" == "user-dirs.dirs" ]]; then
      backup_path "$HOME/.config/user-dirs.dirs"
      run cp -a "$item" "$HOME/.config/user-dirs.dirs"
    else
      backup_path "$HOME/.config/$base"
      run mkdir -p "$HOME/.config/$base"
      run cp -a "$item/." "$HOME/.config/$base/"
    fi
  done

  # ~/scripts & ~/.local/bin helper scripts
  backup_path "$HOME/scripts"
  run rm -rf "$HOME/scripts"
  run cp -a "$REPO_DIR/linux/scripts/home-scripts" "$HOME/scripts"

  for script in "$REPO_DIR/linux/scripts/local-bin"/*; do
    [[ -f "$script" ]] || continue
    run cp -a "$script" "$HOME/.local/bin/"
    run chmod +x "$HOME/.local/bin/$(basename "$script")"
  done
}

install_skills() {
  echo "==> Restoring unified skill base (1,180 skills), templates, AGENTS.md, GEMINI.md..."
  run mkdir -p "$HOME/.agents/skills-vault" "$HOME/.agents/templates" \
    "$HOME/.gemini/config/skills" "$HOME/.gemini/config/templates" "$HOME/jcode_cfg"

  run cp -a "$REPO_DIR/shared/skills/." "$HOME/.agents/skills-vault/"
  run cp -a "$REPO_DIR/shared/templates/." "$HOME/.agents/templates/"
  run cp -a "$REPO_DIR/shared/templates/." "$HOME/.gemini/config/templates/"

  # Link ~/.gemini/config/skills entries and ~/jcode_cfg/skills to the single vault copy
  if ! $DRY_RUN; then
    ln -sfn "$HOME/.agents/skills-vault" "$HOME/jcode_cfg/skills"
    for entry in "$HOME/.agents/skills-vault"/*; do
      [[ -e "$entry" || -L "$entry" ]] || continue
      ln -sfn "$entry" "$HOME/.gemini/config/skills/$(basename "$entry")"
    done
  else
    printf '[dry-run] link %s -> %s and %s/*\n' \
      "$HOME/.agents/skills-vault" "$HOME/jcode_cfg/skills" "$HOME/.gemini/config/skills"
  fi

  for doc in AGENTS.md GEMINI.md; do
    if [[ ! -f "$HOME/$doc" ]]; then
      run cp "$REPO_DIR/shared/$doc" "$HOME/$doc"
    else
      echo "    ~/$doc already exists (kept; see $REPO_DIR/shared/$doc to merge)."
    fi
  done
}

install_antigravity() {
  echo "==> Restoring Antigravity config, 50 plugins, and MCP template..."
  local target="$HOME/.gemini/config"
  backup_path "$target/config.json"
  run mkdir -p "$target/plugins" "$HOME/.gemini/antigravity-cli"

  run cp -a "$REPO_DIR/antigravity/plugins/." "$target/plugins/"
  run cp "$REPO_DIR/antigravity/config/config.json" "$target/config.json"
  run cp "$REPO_DIR/antigravity/config/skills_config.json" "$target/skills_config.json"
  render_home_template "$REPO_DIR/antigravity/config/skills.json" "$target/skills.json"

  if $FORCE_MCP || [[ ! -f "$target/mcp_config.json" ]]; then
    render_home_template "$REPO_DIR/antigravity/config/mcp_config.json" "$target/mcp_config.json"
    echo "    Installed ~/.gemini/config/mcp_config.json (fill in YOUR_FIGMA_API_KEY if using Figma MCP)."
  else
    echo "    Kept existing ~/.gemini/config/mcp_config.json (pass --force-mcp to overwrite)."
  fi

  if [[ ! -f "$HOME/.gemini/antigravity-cli/settings.json" && -f "$REPO_DIR/antigravity/config/cli-settings.json" ]]; then
    run cp "$REPO_DIR/antigravity/config/cli-settings.json" "$HOME/.gemini/antigravity-cli/settings.json"
  fi

  # Re-link builtin swarm plugin if Antigravity CLI is installed
  if [[ -d "$HOME/.gemini/antigravity-cli/builtin/plugins/swarm" && ! -e "$target/plugins/swarm" ]]; then
    run ln -s "$HOME/.gemini/antigravity-cli/builtin/plugins/swarm" "$target/plugins/swarm"
  fi

  if command -v agy-skills >/dev/null 2>&1; then
    run agy-skills --index || true
  fi
}

install_jcode() {
  echo "==> Restoring Jcode config, plugins, helper scripts, active skills, and MCP template..."
  local jdir="$HOME/.jcode"
  local cfg_repo="$HOME/jcode_cfg"
  local jcfg_xdg="$HOME/.config/jcode"

  run mkdir -p "$jdir/skills" "$cfg_repo/config" "$cfg_repo/plugins" "$cfg_repo/scripts" \
    "$jcfg_xdg" "$HOME/.agents/plugins" "$HOME/.local/bin"

  backup_path "$jdir/config.toml"
  backup_path "$jdir/prompt-overlay.md"

  run cp -a "$REPO_DIR/jcode/config/." "$cfg_repo/config/"
  run cp -a "$REPO_DIR/jcode/plugins/." "$cfg_repo/plugins/"
  run cp -a "$REPO_DIR/jcode/scripts/." "$cfg_repo/scripts/"
  run cp "$REPO_DIR/jcode/manifest.json" "$cfg_repo/manifest.json"

  run ln -sfn "$cfg_repo/config/config.toml" "$jdir/config.toml"
  run ln -sfn "$cfg_repo/config/prompt-overlay.md" "$jdir/prompt-overlay.md"
  run cp "$cfg_repo/config/keymap-snapshot.json" "$jdir/keymap-snapshot.json"
  run cp "$cfg_repo/config/setup_hints.json" "$jdir/setup_hints.json"

  if $FORCE_MCP || [[ ! -f "$jdir/mcp.json" ]]; then
    render_home_template "$REPO_DIR/jcode/config/mcp.json" "$jdir/mcp.json"
    echo "    Installed ~/.jcode/mcp.json (fill in YOUR_FIGMA_API_KEY if using Figma MCP)."
  else
    echo "    Kept existing ~/.jcode/mcp.json (pass --force-mcp to overwrite)."
  fi

  # Pin the 23 active skills into ~/.jcode/skills/
  if ! $DRY_RUN; then
    while IFS= read -r sname; do
      [[ -n "$sname" ]] || continue
      if [[ -e "$HOME/.agents/skills-vault/$sname" || -L "$HOME/.agents/skills-vault/$sname" ]]; then
        ln -sfn "$HOME/.agents/skills-vault/$sname" "$jdir/skills/$sname"
      fi
    done < "$REPO_DIR/jcode/active-skills.txt"
  else
    printf '[dry-run] pin active skills from %s into %s/skills\n' "$REPO_DIR/jcode/active-skills.txt" "$jdir"
  fi

  # Link jcode CLI helpers & obsidian-workflow plugin
  run chmod +x "$cfg_repo/scripts"/*.sh "$cfg_repo/scripts"/*.py "$cfg_repo/scripts/jcode-graphify-hook" || true
  run ln -sfn "$cfg_repo/scripts/jcode_kit.py" "$HOME/.local/bin/jcode-kit"
  run ln -sfn "$cfg_repo/scripts/jcode_local.sh" "$HOME/.local/bin/jcode-local"
  run ln -sfn "$cfg_repo/scripts/jcode_turbo.sh" "$HOME/.local/bin/jcode-turbo"
  run ln -sfn "$cfg_repo/scripts/jcode-graphify-hook" "$HOME/.local/bin/jcode-graphify-hook"
  if [[ -d "$cfg_repo/plugins/obsidian-workflow" ]]; then
    run ln -sfn "$cfg_repo/plugins/obsidian-workflow" "$HOME/.agents/plugins/obsidian-workflow"
    run chmod +x "$cfg_repo/plugins/obsidian-workflow/cli.py" "$cfg_repo/plugins/obsidian-workflow/server.py"
    run ln -sfn "$cfg_repo/plugins/obsidian-workflow/cli.py" "$HOME/.local/bin/obsidian-wf"
  fi

  # Place example env files if missing
  for ex in atomic_chat.env.example fableai.env.example; do
    run cp "$REPO_DIR/jcode/config/$ex" "$jcfg_xdg/$ex"
  done
}

install_nvim() {
  echo "==> Restoring Neovim config (~/.config/nvim)..."
  backup_path "$HOME/.config/nvim"
  run mkdir -p "$HOME/.config"
  run rm -rf "$HOME/.config/nvim"
  run cp -a "$REPO_DIR/nvim" "$HOME/.config/nvim"
  run rm -f "$HOME/.config/nvim/mason-packages.txt"
  run mkdir -p "$HOME/.config/nvim/tempdir/undodir"
  echo "    Plugins auto-bootstrap via lazy.nvim on first launch."
  echo "    Mason packages list saved at: $REPO_DIR/nvim/mason-packages.txt"
}

$DO_ARCHCRAFT && install_archcraft
$DO_DOTFILES && install_dotfiles
$DO_NVIM && install_nvim
$DO_SKILLS && install_skills
$DO_ANTIGRAVITY && install_antigravity
$DO_JCODE && install_jcode

echo ""
echo "Done!"
if [[ -d "$BACKUP_ROOT" ]]; then
  echo "Previous files backed up to: $BACKUP_ROOT"
fi
