# API reference

Base URL: `http://localhost:8000`. Interactive OpenAPI docs are served by FastAPI at `/docs` and `/redoc`.

| Method | Path | Purpose | Success |
|---|---|---|---|
| `POST` | `/api/v1/documents` | Upload one or more PDFs | `202` |
| `GET` | `/api/v1/documents/{document_id}` | Status and result | `200` |
| `GET` | `/health` | Liveness (process is up) | `200` |
| `GET` | `/ready` | Readiness (Redis reachable) | `200` / `503` |

## Upload documents

`POST /api/v1/documents`, `multipart/form-data`

| Field | Type | Required | Notes |
|---|---|---|---|
| `files` | file, repeatable | yes | PDF content (checked by `%PDF-` magic bytes, not by filename). Max `MAX_FILES_PER_REQUEST` files of `MAX_UPLOAD_MB` each. |
| `parser` | string | no, default `pypdf` | `pypdf`, `gemini`, or `openai` (only when `OPENAI_API_KEY` is set). |

```bash
curl -F "files=@a.pdf" -F "files=@b.pdf" -F "parser=gemini" \
  http://localhost:8000/api/v1/documents
```

```json
{
  "documents": [
    { "document_id": "7c9e...", "filename": "a.pdf", "parser": "gemini", "status": "queued" },
    { "document_id": "b41f...", "filename": "b.pdf", "parser": "gemini", "status": "queued" }
  ]
}
```

## Get a document

`GET /api/v1/documents/{document_id}`. Poll until `status` is `completed` or `failed`.

```bash
curl http://localhost:8000/api/v1/documents/7c9e...
```

```json
{
  "document_id": "7c9e...",
  "filename": "a.pdf",
  "parser": "gemini",
  "status": "completed",
  "created_at": "2026-12-04T10:00:00Z",
  "completed_at": "2026-12-04T10:00:07Z",
  "pages": [
    { "page_number": 1, "content": "# Title\n...", "format": "markdown" }
  ],
  "summary": "A concise summary...",
  "error": null
}
```

`pages[].format` is `text` for `pypdf` and `markdown` for `gemini`/`openai`. While `queued` or `processing`, `pages`, `summary`, `error` and `completed_at` are `null`. A `failed` document has a safe `error` message (see [behavior.md](behavior.md#error-classification)).

## Errors

All errors are `{"detail": "<message>"}`.

| Status | When |
|---|---|
| `400` | Not a PDF, unsupported or disabled parser, more than `MAX_FILES_PER_REQUEST` files |
| `404` | Unknown or expired `document_id` (results live `RESULT_TTL_SECONDS`) |
| `413` | A file exceeds `MAX_UPLOAD_MB`, or the whole body exceeds `MAX_FILES_PER_REQUEST x MAX_UPLOAD_MB + 1 MiB` |
| `422` | Missing `files` field (FastAPI validation) |
| `503` | `/ready` only: Redis is unreachable |

## Health and readiness

```bash
curl http://localhost:8000/health   # {"status":"ok"}
curl http://localhost:8000/ready    # {"status":"ready"} or 503 {"status":"unavailable"}
```

Kubernetes uses `/health` for the liveness probe and `/ready` for readiness.
