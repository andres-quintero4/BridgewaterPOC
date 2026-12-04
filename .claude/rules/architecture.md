# Architecture (Clean Architecture by bounded context)

Decision and rationale: `docs/decisions/0001-clean-architecture-by-bounded-context.md`.

## Layout
Code is organized by **bounded context** (a domain concept), then by **layer**:

```
app/
  <context>/            e.g. document, llm
    domain/             entities, value objects, domain errors, state rules. No I/O, no frameworks.
    application/        use cases and ports (Protocols) the use cases need.
    infrastructure/     adapters implementing ports: Redis, PyPDF, Gemini/OpenAI SDKs.
    presentation/       driving adapters: FastAPI routes and schemas, worker entrypoint.
  shared/               cross-cutting kernel only (settings, logging, Redis connection factory).
  main.py, container.py composition root: the only place that wires adapters to ports.
```

Current contexts: `document` (upload, parse, status, results) and `llm` (text generation and summarization behind provider-agnostic ports). Add a context only when a distinct domain concept appears; a new context needs a note in the ADR index, not speculative folders. Create layer folders only when they contain code.

## Dependency rules (enforced in review)
1. `domain` imports nothing from the project except its own context's `domain`.
2. `application` imports its own `domain` and its own ports; never `infrastructure` or `presentation`.
3. `infrastructure` and `presentation` may import `application` and `domain`; they never import each other.
4. Contexts interact only through another context's `application` layer (use case or port). Never reach into another context's `domain` internals or `infrastructure`.
5. Only the composition root instantiates concrete adapters. Use cases receive dependencies through constructors.
6. Framework and SDK types (FastAPI, Redis, Gemini, OpenAI, PyPDF) never appear in `domain` or `application`.

## Naming
Ports are `Protocol`s named for the capability (`DocumentRepository`, `JobQueue`, `DocumentParser`, `TextGenerator`). Adapters are named for the technology (`RedisDocumentRepository`, `GeminiTextGenerator`).
