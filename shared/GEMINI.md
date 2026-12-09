# Agent Guidelines & Skills Inventory

## Core Behavioral Guidelines (Karpathy Principles)

1. **Think Before Coding**: Don't assume. State assumptions explicitly. Surface trade-offs and clarify ambiguity before writing code.
2. **Simplicity First**: Minimum code that solves the problem. Nothing speculative. No unnecessary abstractions or unused flexibility.
3. **Surgical Changes**: Touch only what you must. Match existing codebase style. Do not refactor unrelated code.
4. **Goal-Driven Execution**: Define concrete, verifiable success criteria. Loop with tests until verified.

---

## Universal Engineering Standards (from Claude Code Templates)

- **Security & Secrets Hygiene**: NEVER hardcode API keys, tokens, passwords, or cloud credentials. Always load from environment variables (`.env`).
- **MCP Policy**: MCP servers are strictly disabled/not connected. Rely entirely on native Antigravity CLI tools (`run_command`, file tools, subagents, and skills).
- **Code Quality**: Functions must be focused and single-purpose. Maintain clean architecture and explicit error handling.
- **Git Hygiene**: Use conventional commits (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`), keep commits atomic, and preserve clean history.
- **Testing & Verification**: Always verify code changes with existing test suites or newly added tests before declaring completion.

---

## Project Templates & Architectural Patterns

Templates are installed in `~/.agents/templates/` (and `~/.gemini/config/templates/`). Use the `project-templates` skill to inspect or apply:
- **Common**: Universal baseline for code quality, git workflows, testing, and security.
- **JavaScript / TypeScript**: Strict TypeScript, ESLint, Prettier, Vitest/Jest; extensions for React, Vue 3, Angular, and Node.js REST APIs.
- **Python**: uv, ruff, mypy, pytest; extensions for FastAPI, Flask, and Django.
- **Go**: Idiomatic Go layout (`cmd/`, `internal/`), error wrapping, table-driven tests.
- **Rust**: Cargo conventions, Clippy, `thiserror`/`anyhow`, safe abstractions.
- **Ruby**: Ruby 3.x, Bundler, RuboCop, RSpec; extensions for Rails 8 and Sinatra.

---

## Installed Skills & Plugins Catalog

Over 1,060+ specialized skills and 40 plugins are installed globally in `~/.gemini/config/` and locally in `.agents/`.

### Key Suites:
- **Claude Code Templates Suite (davila7/claude-code-templates & aitmpl.com)**:
  - 860+ specialized skills:
    - *Development*: `api-design-principles`, `architecture-patterns`, `backend-architect`, `async-python-patterns`, `react-best-practices`, `fastapi-endpoint`, `drizzle-orm-expert`, `tailwind-design-system`, `zustand-store-ts`
    - *AI Research & LLMs*: 130+ skills including `fine-tuning-unsloth`, `rag-evaluation`, `prompt-engineering`, `llm-evaluation`
    - *Scientific Computing*: 138 scientific skills (K-Dense-AI) across bioinformatics, computational chemistry, genomics, and medicine
    - *Document Processing*: `pdf`, `docx`, `xlsx`, `pptx` automation and forms handling
    - *Security & DevSecOps*: `sast-configuration`, `ethical-hacking-methodology`, `sql-injection-testing`, `webapp-testing`, `secrets-management`
    - *Workflow & Automation*: `github-actions-templates`, `gitops-workflow`, `linear-automation`, `n8n-workflow-patterns`, `planning-with-files`
  - 420+ AI Agent Personas (in plugin `claude-code-templates/agents/`): architects, code reviewers, security auditors, database specialists, devops engineers
  - 340+ Custom Commands (in plugin `claude-code-templates/commands/`)
- **Matt Pocock Skills**:
  - Engineering: `tdd`, `code-review`, `codebase-design`, `diagnosing-bugs`, `implement`, `implement-spec`, `domain-modeling`, `to-spec`, `to-tickets`, `wayfinder`, `research`, `wizard`, `improve-codebase-architecture`, `grill-with-docs`, `prototype`, `resolving-merge-conflicts`, `triage`, `ask-matt`
  - Productivity: `grill-me`, `grilling`, `writing-for-agents`, `handoff`, `to-questionnaire`, `teach`, `wait-what`
- **Superpowers (Jesse Vincent)**:
  - `systematic-debugging`, `test-driven-development`, `executing-plans`, `writing-plans`, `subagent-driven-development`, `requesting-code-review`, `receiving-code-review`, `verification-before-completion`, `using-git-worktrees`, `brainstorming`, `writing-skills`, `finishing-a-development-branch`, `dispatching-parallel-agents`
- **Cognitive Frameworks (Thinking Skills)**:
  - 28 mental models including: `thinking-first-principles`, `thinking-systems`, `thinking-second-order`, `thinking-pre-mortem`, `thinking-red-team`, `thinking-steel-manning`, `thinking-scientific-method`, `thinking-ooda`, `thinking-theory-of-constraints`, `thinking-model-router`
- **Official Plugins (Anthropic)**:
  - `feature-dev`, `pr-review-toolkit`, `claude-security`, `code-modernization`, `code-review`, `code-simplifier`, `commit-commands`, `hookify`, `mcp-server-dev`, `playground`, `plugin-dev`, `project-artifact`, `ralph-loop`, `security-guidance`, `session-report`, `skill-creator`, `frontend-design`, `math-olympiad`
- **Trail of Bits Security Skills**:
  - `differential-review`, `semgrep-rule-creator`, `sarif-parsing`, `codeql`, `semgrep`, `variant-analysis`, `building-secure-contracts`, `spec-to-code-compliance`, `constant-time-analysis`, `vulnerability-triage-brocards`
