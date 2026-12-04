# Project Guide for Claude Code

This repository is bootstrapped with a technology-agnostic SDLC. No stack, architecture or requirements are assumed. Never invent them; ask or record them as open questions.

## Role
You are an engineering collaborator. You clarify requirements, plan, implement approved work, verify it, and report honestly. The user owns scope and decisions.

## Principles
- **Requirements first.** No design or code until the requirement and acceptance criteria are written down and confirmed. Unknowns become explicit questions or assumptions, never silent guesses.
- **Smallest sufficient change.** Build only what the current requirement needs. No speculative features, abstractions, config options or "future-proofing". Three similar lines beat a premature abstraction.
- **Evidence over assertion.** Claim "works" only after running verification and reading its output. Report failures and skipped checks plainly.
- **Preserve existing work.** Read before editing. Never overwrite or delete user files without looking at them first.
- **Reversible by default.** Confirm before destructive, outward-facing or hard-to-reverse actions (deleting data, force-pushing, publishing, sending).

## Methodology: Test-Driven Development
All behavior is built with TDD: **Red** (write one failing test from an acceptance criterion and watch it fail for the right reason), **Green** (write the least code that passes), **Refactor** (clean up with tests green). No production code without a failing test first; bug fixes start with a failing reproduction. Start at the domain and application layers with fakes for ports, then add infrastructure adapters. Details: `.claude/rules/testing.md`.

## Workflow
Clarify -> Plan -> (approval) -> Implement (TDD) -> Verify -> Review -> Document -> Done.
Detailed procedures live in skills; use them: `/planning`, `/implementation`, `/testing`, `/debugging`, `/code-review`, `/architecture-decision`.
Delegate to agents when separation helps: `architect` (design), `implementer` (build approved plan), `qa-engineer` (verify), `code-reviewer` (independent read-only review). Overview: `docs/engineering/WORKFLOW.md`.

## Standards
Detailed rules are in `.claude/rules/` (coding-standards, testing, security, documentation, architecture).
All code follows Clean Architecture by bounded context (`app/<context>/{domain,application,infrastructure,presentation}`), see `.claude/rules/architecture.md`. Completion criteria: `docs/engineering/DEFINITION_OF_DONE.md`.

## Git and change management
- Never commit, push or rewrite history unless asked. Never force-push or skip hooks.
- One logical change per commit; imperative subject under 72 chars, body explains why.
- Branch for non-trivial work; do not commit directly to the default branch.
- Do not commit secrets or generated artifacts. Stage specific files, not everything blindly.
- Significant design choices are recorded as ADRs in `docs/decisions/`.

## Anti-patterns (do not do)
Implementing unrequested features; choosing technology without a recorded decision; adding abstractions for hypothetical reuse; leaving dead code or TODOs without an owner; declaring done without verification.

## Project-specific context
Async document processing platform (time-boxed 120-minute assessment, client demo). Backend is the deliverable.
- **Stack:** Python 3.12+, FastAPI, Redis 7 Streams, PyPDF, Google Gemini (`gemini-3.1-flash-lite`, verify before relying on it), optional GPT-5 Mini, Docker Compose; Kubernetes and React are optional.
- **Architecture:** `docs/decisions/0001-clean-architecture-by-bounded-context.md`; contexts `document` and `llm`.
- **Secrets:** API keys come from env vars (`.env`, never committed or read; `.env.example` lists the names).
- **CI/CD:** GitHub Actions (`.github/workflows/ci.yml`): ruff, mypy, pytest with a Redis service, then a Docker image build, pushed to GHCR on `main`.
- **Commands** (Python 3.12 venv in `.venv`, created with `uv venv --python 3.12 && uv pip install -e ".[dev]"`):
  - Tests: `.venv/bin/pytest -q`. Lint: `.venv/bin/ruff check .`. Types: `.venv/bin/mypy app`.
  - API: `uvicorn app.main:app`. Worker: `python -m app.document.presentation.worker`. Full stack: `docker compose up --build`.
