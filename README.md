# Async Document Processing Platform

Upload PDFs through an HTTP API; workers parse them (PyPDF or Gemini), summarize each document with Gemini, and store results in Redis for polling.

```
Client -> FastAPI -> Redis (PDF bytes + status) + Redis Stream -> Worker(s) -> Redis (pages, summary)
```

Architecture: Clean Architecture by bounded context (`app/document`, `app/llm`); see `docs/decisions/0001-clean-architecture-by-bounded-context.md`.

## Configuration
Copy `.env.example` to `.env` and set `GEMINI_API_KEY`. Optionally set `OPENAI_API_KEY` to enable the `openai` parser (GPT-5 Mini, `OPENAI_MODEL`). Other settings and defaults are in `app/shared/settings.py`.

## Run with Docker Compose
```
docker compose up --build            # redis, api (:8000), worker
docker compose up --scale worker=3   # more workers
```

## Use it
```
curl -F "files=@a.pdf" -F "files=@b.pdf" -F "parser=pypdf" http://localhost:8000/api/v1/documents
curl http://localhost:8000/api/v1/documents/<document_id>     # poll until status is completed or failed
curl http://localhost:8000/health ; curl http://localhost:8000/ready
```
Parsers: `pypdf` (text), `gemini` (Markdown) and `openai` (Markdown, only when `OPENAI_API_KEY` is set; otherwise rejected with 400). Summaries always use Gemini. Statuses: `queued` -> `processing` -> `completed` | `failed`.

## Kubernetes
Plain manifests in `k8s/base` (namespace `docproc`: Redis, 2 API pods, 2 worker pods, ConfigMap). The image is the one CI pushes to GHCR; edit `k8s/base/kustomization.yaml` if your registry path differs.
```
kubectl apply -f k8s/base/namespace.yaml
kubectl -n docproc create secret generic docproc-secrets \
  --from-literal=GEMINI_API_KEY=... [--from-literal=OPENAI_API_KEY=...]
kubectl apply -k k8s/base
kubectl -n docproc port-forward svc/api 8000:80
kubectl -n docproc scale deployment/worker --replicas=5
```
If the GHCR package is private, either make it public or add an `imagePullSecret`. To skip the registry on a local cluster: `docker build -t docproc:local . && kubectl apply -k k8s/overlays/local`. Redis has no persistent volume (data is lost on restart); use a managed Redis or a StatefulSet for production. There is no Ingress.

## Frontend (React + Vite + TypeScript, Node 20+)
```
docker compose up --build             # API on :8000
cd frontend && npm install && npm run dev    # UI on http://localhost:5173 (proxies /api to :8000)
npm test && npm run build
```
Responsive (phone to desktop), light/dark, keyboard accessible. The API has no list endpoint, so the UI remembers uploaded ids in `localStorage`. Not served by Docker Compose; it runs with the Vite dev server.

## Develop (Python 3.12+)
```
uv venv --python 3.12 && uv pip install -e ".[dev]"
.venv/bin/pytest          # unit, integration and end-to-end tests (no Redis or network needed)
.venv/bin/ruff check . && .venv/bin/mypy app
```

## Behavior worth knowing
- PDFs are stored in Redis (no shared volume), capped at `MAX_UPLOAD_MB`, and expire with results after `RESULT_TTL_SECONDS`.
- Delivery is at-least-once. Permanent errors (unreadable PDF, unsupported parser) fail immediately. Transient errors are retried up to `MAX_ATTEMPTS` times, then marked `failed`. A job left unacknowledged by a crashed worker is taken over after `CLAIM_IDLE_MS`, and a job redelivered more than `MAX_ATTEMPTS` times is failed without running (so a PDF that kills workers cannot loop forever).
- Each job is capped at `JOB_TIMEOUT_SECONDS`. Settings validation requires `CLAIM_IDLE_MS` to exceed it, so a healthy worker's job is not taken over.
- The whole request body is capped at `MAX_FILES_PER_REQUEST x MAX_UPLOAD_MB` plus 1 MiB and rejected with 413 before parsing. Still put a reverse-proxy limit in front in production.

## Known limitations
- No heartbeat: a job that outlives `CLAIM_IDLE_MS` despite the timeout (for example a stalled event loop) could be processed twice, and writes are not conditional on status.
- Upload is not atomic: if Redis fails midway through a multi-file request, earlier files stay queued and the client gets a 500 without their ids.
- A Redis error while acknowledging a job aborts that polling step; the remaining jobs are retried after `CLAIM_IDLE_MS`.
- Not implemented: a Docker service for the frontend, an Ingress and Redis persistence in Kubernetes.
- The Kubernetes manifests run on a local Docker Desktop cluster using the `local` overlay (pods reach Running). The GHCR image path (`k8s/base`) has not been pulled successfully yet because the package is private.
- The frontend has unit and component tests but has not been checked in a browser at phone, tablet and desktop widths.
- Verified on Docker Compose with a real Gemini key and real Redis: a 2-page PDF reached `completed` with pages and a summary through the `pypdf`, `gemini` and `openai` parsers. GitHub Actions (lint, types, tests, image build and push to GHCR) passes on `main`.
- Summaries are LLM output and can include details absent from the source (one summary named a skill the document does not list).
