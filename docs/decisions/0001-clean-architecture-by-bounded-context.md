# 0001. Clean Architecture organized by bounded context
- Status: Accepted
- Date: 2026-12-04

## Context
The async document processing platform (FastAPI, Redis Streams, PyPDF, Gemini, optional GPT-5 Mini) must keep API, orchestration, parsers, queue, worker, storage and AI integrations separate, and must allow parsers and AI providers to be swapped. The user requires Clean Architecture with folders per domain concept, for example `llm/domain`, `llm/application`, `llm/infrastructure`, `llm/presentation`, and the same for `document`.

## Options considered
1. Flat layers at the top level (`domain/`, `application/`, ...) - simple, but mixes unrelated concepts and grows tangled.
2. Bounded context first, then layers (chosen) - matches the user's requirement; each concept owns its layers; AI providers and parsers sit behind ports.
3. Minimal modules without layers - fastest, but does not meet the stated separation or swap requirements.

## Decision
Option 2. Layout and dependency rules are in `.claude/rules/architecture.md`. Initial contexts: `document` and `llm`, plus a small `shared` kernel and a composition root.

## Consequences
- More folders and ports than a flat design; mitigated by creating layer folders only when they hold code.
- Cross-context calls (for example a Gemini-based document parser using `llm`) go through `llm.application` ports.
- Tests mirror the structure: domain and application tests need no Redis or network.
- Revisit if a context stays a single module with no second adapter.
