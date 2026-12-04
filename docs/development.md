# Development guide

## Quick start

```bash
make setup      # venv (Python 3.12) + dev dependencies
make check      # lint + types + tests: the same gates as CI
make up         # redis + api (:8000) + worker via Docker Compose
```

Run `make help` for every target. You need Python 3.12+, [uv](https://docs.astral.sh/uv/), Docker, and Node 20+ for the frontend. Put `GEMINI_API_KEY` in `.env` (see [configuration.md](configuration.md)).

| Target | What it does |
|---|---|
| `make setup` | Create `.venv` and install the package with dev extras |
| `make test` | Backend tests (no Redis or network needed: fakes and `fakeredis`) |
| `make lint` | `ruff check` |
| `make types` | `mypy --strict` on `app` |
| `make check` | lint, types, test |
| `make up` / `make down` | Compose stack up (build) / down |
| `make frontend-setup` | `npm ci` in `frontend/` |
| `make frontend-dev` | Vite dev server on :5173 (proxies `/api` to :8000) |
| `make frontend-check` | Frontend tests and production build |

## Repository map

```
app/
  document/           bounded context: upload, parse, status, results
    domain/           Document, Page, status, errors, validate_pdf
    application/      use cases + ports (Protocols)
    infrastructure/   Redis adapters, PyPDF and LLM parsers
    presentation/     FastAPI app, worker entrypoint
  llm/                bounded context: text generation behind a port
  shared/             settings, Redis factory (cross-cutting only)
  container.py        composition root: the only place adapters are built
  main.py             ASGI entrypoint (uvicorn app.main:app)
tests/                mirrors app/ (domain, application, infrastructure, presentation)
frontend/             React + Vite + TypeScript UI
k8s/                  Kustomize base + local overlay
docs/                 you are here
.github/workflows/    CI/CD
```

## Workflow: TDD, inside-out

```mermaid
flowchart LR
    red[Red<br/>one failing test] --> green[Green<br/>least code] --> refactor[Refactor<br/>tests stay green] --> red
```

1. Start in `domain`, then `application` with in-memory fakes (`tests/document/application/fakes.py`), then `infrastructure` adapters, then the API.
2. Watch each new test fail for the right reason before writing code.
3. Bug fixes start with a failing reproduction.
4. Never delete or loosen a test to get green.

Full rules: [`.claude/rules/testing.md`](../.claude/rules/testing.md), [`architecture.md`](../.claude/rules/architecture.md), and the [Definition of Done](engineering/DEFINITION_OF_DONE.md).

## Recipes

### Add a parser

1. **Test first** in `tests/document/infrastructure/`: given a fake `LlmClient` (or fixture PDF), `parse(pdf)` returns the expected `ParsedDocument`.
2. Implement `DocumentParser.parse` in `app/document/infrastructure/`. Raise `UnreadablePdfError` for input that can never work (not retried) and `ParsingError` for transient failures (retried). Keep messages client-safe.
3. Register it in `app/container.py` (`build_worker`) and add its name to `enabled_parsers`. Test both in `tests/test_container.py`.
4. Document it in [api.md](api.md).

### Add an LLM provider

Implement the `LlmClient` port (`generate`, `generate_from_pdf`) in `app/llm/infrastructure/`, following `openai_client.py`: a semaphore for concurrency, `asyncio.wait_for` for the timeout, and `LlmError` with a safe message (log the real exception). Then wire it in `container.py`. Nothing in `domain` or `application` changes.

### Add a setting

Add the field to `app/shared/settings.py` with a default, test any validation, then add it to [configuration.md](configuration.md) and, if deployed, `k8s/base/configmap.yaml`. `tests/test_k8s_manifests.py` fails if a ConfigMap key is not a real setting.

### Add an endpoint

Write the use case and its test with fakes first. Add the route in `presentation/api.py`, map new domain errors in `_STATUS_BY_ERROR`, and extend `tests/document/presentation/test_api.py`. Update [api.md](api.md).

## Testing map

| Layer | Where | Technique |
|---|---|---|
| Domain | `tests/document/domain` | Pure unit tests |
| Application | `tests/*/application` | In-memory fakes of ports |
| Infrastructure | `tests/*/infrastructure` | `fakeredis`, fake SDK clients |
| API | `tests/document/presentation` | `httpx` against the ASGI app |
| Manifests | `tests/test_k8s_manifests.py` | Parse YAML, validate against `Settings` |
| Frontend | `frontend/src/**/*.test.ts(x)` | vitest + Testing Library |

## Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| Every request returns 500 with a `get_logger` error | `opentelemetry-api` 1.46+ is incompatible with this FastAPI; keep the `<1.46` pin in `pyproject.toml` |
| Worker logs `Timeout reading from socket` | Socket timeout below the blocking read; use `build_redis` (adds a 10 s margin) |
| Upload returns 400 `Unsupported parser 'openai'` | `OPENAI_API_KEY` is not set in the API's environment |
| Settings fail on startup | `CLAIM_IDLE_MS` must exceed `JOB_TIMEOUT_SECONDS * 1000` |
| Document stuck in `processing` | Worker died; another worker reclaims it after `CLAIM_IDLE_MS` (default 5 min) |
| `404` for a document you just made | Result TTL expired, or the id is wrong |
| Frontend calls fail in dev | The API is not running on :8000 (`make up`) |
