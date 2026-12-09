# Agent Guidelines

## Core Principles
1. **Think Before Coding**: State assumptions and trade-offs explicitly before editing.
2. **Simplicity First**: Minimum code that solves the problem cleanly; no speculative abstractions.
3. **Surgical Changes**: Touch only what is required; match existing project style.
4. **Goal-Driven Execution**: Define verifiable checks and test before finishing.

## Engineering Standards
- **Security**: Never hardcode API keys, tokens, or secrets; load from environment variables.
- **Git & Quality**: Keep functions focused, error handling explicit, and commits atomic (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`).
- **Frontend UI**: When building UI in projects using Astryx (`@astryxdesign/core`), scaffold from templates (`astryx build` / `astryx template`) and use Astryx tokens/components.
- **Watermark & Rubbish Hygiene (Autorun)**: Post-tool hooks automatically strip invisible Unicode, exotic spaces, and AI provenance metadata on file writes/edits. For user-facing prose or shell-generated docs/images, avoid formulaic AI filler/cadence and run `remove-claude-marks` (`clean_file.py`) before finishing.

## On-Demand Library (Skills, Commands, Plugins, Agents)
All 1,148+ skills, 383+ plugin commands, 460+ agent personas, and 48 plugins live in the vault and are accessed on demand via `jcode-kit` (templates in `~/.agents/templates/`):
- `jcode-kit search "<query>" [--type skill|command|agent|plugin]`
- `jcode-kit show <name> [--max-chars 2500]`
- `jcode-kit pin <name>` (mounts into workspace `./.jcode/skills/` for `/name` & `skill_manage`)
