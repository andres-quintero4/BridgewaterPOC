# Async Document Processing Platform

Upload PDFs over HTTP. Workers parse them (PyPDF, Gemini or GPT-5 Mini), summarize each document with Gemini, and store the result in Redis for polling.

```mermaid
flowchart LR
    Client([Client / React UI]) -->|POST PDFs| API[FastAPI]
    API -->|202 + document_id| Client
    API -->|PDF, status, job| Redis[(Redis Streams)]
    Redis --> Worker[Workers xN]
    Worker -->|pages, summary| Redis
    Worker --> LLM{{Gemini / OpenAI}}
    Client -->|GET status| API
```

**Highlights**
- Asynchronous: the API answers `202` immediately; work happens in horizontally scalable workers.
- Reliable: Redis consumer groups, at-least-once delivery, bounded retries, per-job timeout, crash recovery. See [behavior](docs/behavior.md).
- Clean Architecture by bounded context, built test-first ([architecture](docs/architecture.md)).
- Runs on Docker Compose or Kubernetes; CI on GitHub Actions; responsive React UI.

## Quick start

```bash
cp .env.example .env        # then set GEMINI_API_KEY (optionally OPENAI_API_KEY)
make up                     # redis + api on :8000 + worker
```

```bash
curl -F "files=@a.pdf" -F "parser=pypdf" http://localhost:8000/api/v1/documents
curl http://localhost:8000/api/v1/documents/<document_id>   # poll until completed or failed
```

Statuses: `queued` -> `processing` -> `completed` | `failed`. Parsers: `pypdf` (text), `gemini` (Markdown), `openai` (Markdown, only when `OPENAI_API_KEY` is set). More workers: `docker compose up --scale worker=3`.

UI: `make frontend-setup && make frontend-dev`, then open http://localhost:5173 (needs the API running).

## Documentation

| | |
|---|---|
| [Architecture](docs/architecture.md) | Context, layers, ports and adapters, Redis data |
| [Behavior](docs/behavior.md) | Lifecycle, upload and processing flows, retries, recovery |
| [API](docs/api.md) | Endpoints, payloads, errors |
| [Configuration](docs/configuration.md) | Every setting and its constraints |
| [Development](docs/development.md) | Setup, TDD workflow, recipes, troubleshooting |
| [Operations](docs/operations.md) | Compose, Kubernetes, CI/CD, scaling, observability |
| [Decisions](docs/decisions/README.md) | ADRs |

## Everyday commands

`make help` lists all targets. The common ones: `make check` (ruff, mypy, pytest: the CI gates), `make test`, `make up`, `make frontend-check`.

## Known limitations
- No heartbeat: a job that outlives `CLAIM_IDLE_MS` despite the timeout (for example a stalled event loop) could be processed twice, and writes are not conditional on status.
- Upload is not atomic: if Redis fails midway through a multi-file request, earlier files stay queued and the client gets a 500 without their ids.
- A Redis error while acknowledging a job aborts that polling step; the remaining jobs are retried after `CLAIM_IDLE_MS`.
- Not implemented: a Docker service for the frontend, an Ingress and Redis persistence in Kubernetes.
- The Kubernetes manifests run on a local Docker Desktop cluster using the `local` overlay (pods reach Running). The GHCR image path (`k8s/base`) has not been pulled successfully yet because the package is private.
- The frontend has unit and component tests but has not been checked in a browser at phone, tablet and desktop widths.
- Verified on Docker Compose with a real Gemini key and real Redis: a 2-page PDF reached `completed` with pages and a summary through the `pypdf`, `gemini` and `openai` parsers. GitHub Actions (lint, types, tests, image build and push to GHCR) passes on `main`.
- Summaries are LLM output and can include details absent from the source (one summary named a skill the document does not list).
