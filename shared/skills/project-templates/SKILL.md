---
name: project-templates
description: >-
  Inspect and apply project architecture templates from claude-code-templates for JavaScript/TypeScript
  (React, Vue, Angular, Node), Python (FastAPI, Flask, Django), Ruby (Rails, Sinatra), Go, Rust,
  and language-agnostic Common standards. Use when starting a new project, standardizing a repository,
  or applying template guidelines to Antigravity CLI.
---

# Project Templates & Codebase Scaffolding

This skill provides ready-to-use project templates, conventions, and slash commands sourced from [claude-code-templates](https://github.com/davila7/claude-code-templates) (aitmpl.com), customized for Antigravity CLI without external MCP dependencies.

## Available Templates

Templates are stored locally in `~/.agents/templates/` (and `~/.gemini/config/templates/`):

1. **Common (Language-Agnostic)**:
   - Universal coding standards, git workflow, documentation, testing, and security principles.
   - Recommended base for any project.

2. **JavaScript / TypeScript**:
   - Modern TypeScript strictness, ESLint, Prettier, testing (Vitest/Jest).
   - Specialized frameworks:
     - `react-app`: React performance, component guidelines, custom hooks, state management.
     - `vue-app`: Composables, Vue 3 components, Pinia.
     - `angular-app`: Angular services, components, dependency injection.
     - `node-api`: REST endpoints, routing, middleware, database layer.

3. **Python**:
   - Modern Python tooling (uv, ruff, mypy, pytest), type annotations, PEP 8.
   - Specialized frameworks:
     - `fastapi-app`: Async endpoints, Pydantic schemas, dependency injection, authentication.
     - `flask-app`: Application factory, Blueprints, SQLAlchemy models.
     - `django-app`: Django models, views, admin, migrations.

4. **Go**:
   - Standard Go project layout (`cmd/`, `internal/`, `pkg/`), error handling, table-driven tests.

5. **Rust**:
   - Cargo workspace conventions, Clippy compliance, error handling (`thiserror`/`anyhow`), safety.

6. **Ruby**:
   - Ruby 3.x, Bundler, RuboCop, RSpec, with Rails 8 and Sinatra patterns.

---

## How to Apply a Template to a Project

When the user asks to apply a template to the current workspace or a subproject:

1. **Identify the Project Type**:
   - Detect primary language and framework from workspace files (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, etc.).
2. **Read Template Files**:
   - Inspect the corresponding template directory in `~/.agents/templates/<lang>/` (or framework subfolder).
3. **Generate/Update Project Guidelines**:
   - Adapt the template's guidelines into the target workspace's `AGENTS.md` (or `GEMINI.md`).
   - Merge with existing rules without overwriting custom team constraints.
4. **Copy Framework Commands & Agents** (if requested):
   - Commands can be added to `.agents/commands/` or `.claude/commands/`.
   - Agents can be added to `.agents/agents/` or used via the `claude-code-templates` plugin.
5. **Enforce MCP Isolation**:
   - Do NOT create or configure `.mcp.json` or external MCP servers unless explicitly instructed. Keep execution self-contained with Antigravity's native tools.
