# Linux (Archcraft BSPWM) + Antigravity + Jcode Config Backup

Personal configuration backup for Arch Linux (Archcraft BSPWM base + customized dotfiles), Antigravity, and Jcode, sharing one deduplicated skill base.

## Repository Layout

```text
.
├── install.sh                 # Modular restore script (--all, --linux, --nvim, --antigravity, --jcode, --dry-run)
├── linux/
│   ├── archcraft/             # Archcraft BSPWM base (~/.config/bspwm, rofi, icons, 10 theme wallpapers, custom icon fonts)
│   ├── dotfiles/              # Customized dotfiles (home/, config/, bash_scripts/) including zsh, kitty, alacritty, sxhkd, polybar
│   ├── extra-config/          # Additional ~/.config setups (btop, cava, cmus, fcitx5, gtk-3.0, pipewire, systemd-user, zed, antislop)
│   ├── scripts/               # ~/scripts and custom helper scripts from ~/.local/bin (cwr-autorun-hook, steam-dpi-proxy, etc.)
│   └── packages/              # Arch Linux package snapshots (pkglist-native.txt, pkglist-aur.txt)
├── nvim/                      # Standalone Neovim config (~/.config/nvim): init.lua, lazy-lock.json, lsp/, lua/ (incl. lua/ai/), ftplugin/, mason-packages.txt
├── shared/
│   ├── AGENTS.md              # Global agent guidelines
│   ├── GEMINI.md              # Global Gemini instructions
│   ├── skills/                # Unified, deduplicated vault of 1,180 skills (1,158 canonical + 22 relative aliases)
│   └── templates/             # Project templates (python, js/ts, go, rust, ruby, common)
├── antigravity/
│   ├── config/                # Sanitized config.json, mcp_config.json, skills.json, skills_config.json, cli-settings.json
│   └── plugins/               # 50 Antigravity plugins (antislop, claude-code-templates, figma, gdocs, gslides, ponytail, quota-optimizer, skills-enhancer, superpowers, watermark-remover, LSPs, etc.)
└── jcode/
    ├── config/                # config.toml, prompt-overlay.md, sanitized mcp.json, keymap-snapshot.json, setup_hints.json, env/auth templates
    ├── active-skills.txt      # 23 skills pinned into ~/.jcode/skills/
    ├── plugins/               # obsidian-workflow plugin & MCP server
    ├── scripts/               # jcode_kit.py, jcode-graphify-hook, jcode_local.sh, jcode_turbo.sh, install/sync helpers
    └── manifest.json          # Skill catalog summary
```

## Quick Restore

```bash
git clone https://github.com/thien-z3d3r/backup_linux-and-agy_jcode.git
cd backup_linux-and-agy_jcode
chmod +x install.sh

# Preview first
./install.sh --all --dry-run

# Restore everything (backs up existing configs automatically)
./install.sh --all

# Or restore components individually
./install.sh --linux
./install.sh --nvim
./install.sh --antigravity
./install.sh --jcode
```

### Restore Neovim Plugins & Mason Tools (Optional)

`lazy.nvim` bootstraps plugins from `nvim/lazy-lock.json` on first launch. To reinstall Mason LSPs/linters/formatters:

```bash
nvim --headless "+MasonInstall $(tr '\n' ' ' < nvim/mason-packages.txt)" +qa
```

### Restore Arch Packages (Optional)

```bash
sudo pacman -S --needed - < linux/packages/pkglist-native.txt
yay -S --needed - < linux/packages/pkglist-aur.txt
```

Nerd Fonts and standard fonts used by Archcraft themes are listed in `linux/archcraft/fonts/fonts-manifest.txt` (install via `ttf-iosevka-nerd`, `ttf-jetbrains-mono-nerd`, `ttf-fira-code-nerd`, `ttf-material-symbols-variable`, etc.). Archcraft-specific custom icon fonts (`Archcraft.ttf`, `IcomoonFeather.ttf`, `IcomoonTypicons.ttf`, `BitmapSiji.bdf`, `BitmapWaffle.bdf`) are bundled directly.

## Post-Restore Secrets Setup

No live credentials, OAuth tokens, API keys, chat histories, or `.env` files are stored in this repository. After restoring, fill in your own secrets locally:

1. **Antigravity MCP (`~/.gemini/config/mcp_config.json`)**:
   - Replace `YOUR_FIGMA_API_KEY` if you use `figma-developer-mcp`.
   - Configured servers: `polyhaven-3d-assets`, `blender-mcp`, `figma`, `noxi`, `powerpoint`.
2. **Jcode MCP (`~/.jcode/mcp.json`)**:
   - Replace `YOUR_FIGMA_API_KEY` if you use `figma-developer-mcp`.
   - Configured servers: `3dvalley`, `blender`, `figma`, `obsidian-workflow`, `graphify`.
3. **Jcode Custom Providers (`~/.config/jcode/`)**:
   - Copy `atomic_chat.env.example` to `atomic_chat.env` and `fableai.env.example` to `fableai.env`, then set your API keys.
4. **Git (`~/.gitconfig`)**:
   - Update `user.name` and `user.email` if generated from `.gitconfig.example`.
5. **Google Workspace Plugins (`gdocs`, `gslides`)**:
   - `auth.json` OAuth client IDs/secrets are redacted. Reinstall `gdocs` and `gslides` from the Antigravity Marketplace on a new machine (or supply your own OAuth client credentials).
6. **Sign in**:
   - Re-authenticate Antigravity and Jcode on the new machine (OAuth tokens are excluded).

## Credits & Upstream Bases

- Window manager base: [Archcraft BSPWM](https://github.com/archcraft-os/archcraft-bspwm) by Aditya Shakya (customized locally; standalone copy without upstream git history/remotes).
- Dotfiles base: [Zulqarnain-cc34/dotfiles](https://github.com/Zulqarnain-cc34/dotfiles) (customized locally; standalone copy without upstream git history/remotes).
