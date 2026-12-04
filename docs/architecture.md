# Architecture

How the system is built and why it is shaped this way. For runtime behavior see [behavior.md](behavior.md).

## System context

```mermaid
flowchart LR
    user([Client / React UI])
    subgraph platform[Platform]
        api[FastAPI API<br/>stateless, N replicas]
        redis[(Redis 7<br/>hashes, PDF bytes, Stream)]
        worker[Worker<br/>stateless, N replicas]
    end
    gemini{{Gemini<br/>summaries, Markdown parsing}}
    openai{{OpenAI GPT-5 Mini<br/>optional parser}}

    user -- "POST /api/v1/documents" --> api
    user -- "GET /api/v1/documents/id" --> api
    api -- "PDF + status + XADD" --> redis
    worker -- "XREADGROUP / XAUTOCLAIM / XACK" --> redis
    worker -- "pages, summary" --> redis
    api -- "read status/result" --> redis
    worker --> gemini
    worker -.-> openai
```

The API never does slow work: it validates, stores, enqueues and answers `202`. Workers do parsing and summarization. The two share nothing except Redis, so either side scales by adding replicas.

## Bounded contexts and layers

Code is organized by **bounded context**, then by **layer** (`app/<context>/{domain,application,infrastructure,presentation}`). Rationale: [ADR 0001](decisions/0001-clean-architecture-by-bounded-context.md).

```mermaid
flowchart TB
    subgraph document[Context: document]
        direction TB
        dp[presentation<br/>FastAPI routes, schemas, worker entrypoint]
        da[application<br/>UploadDocuments, GetDocument,<br/>ProcessDocument, ProcessJob, WorkerLoop<br/>+ ports]
        dd[domain<br/>Document, Page, DocumentStatus, errors, validate_pdf]
        di[infrastructure<br/>Redis repository / PDF store / Stream queue,<br/>PyPdfParser, LlmPdfParser]
        dp --> da --> dd
        di --> da
    end
    subgraph llm[Context: llm]
        direction TB
        la[application<br/>SummarizeText + LlmClient port]
        ld[domain<br/>split_text chunking]
        li[infrastructure<br/>GeminiLlmClient, OpenAiLlmClient]
        la --> ld
        li --> la
    end
    container[[app/container.py<br/>composition root]]
    container -. wires .-> document
    container -. wires .-> llm
    di -- "LlmPdfParser uses LlmClient port" --> la
```

### Dependency rules

| Layer | May import | Must never import |
|---|---|---|
| `domain` | its own context's `domain` | anything else, any framework |
| `application` | own `domain`, own ports | `infrastructure`, `presentation`, SDKs |
| `infrastructure` | `application`, `domain` | `presentation` |
| `presentation` | `application`, `domain` | `infrastructure` |
| `app/container.py` | everything | (only place that builds concrete adapters) |

Contexts talk only through another context's `application` layer: the `document` context's `LlmPdfParser` depends on the `llm` context's `LlmClient` port, never on Gemini or OpenAI types.

### Ports and adapters

| Port (Protocol) | Adapter(s) |
|---|---|
| `DocumentRepository` | `RedisDocumentRepository` |
| `PdfStore` | `RedisPdfStore` |
| `JobQueue` | `RedisStreamsJobQueue` |
| `DocumentParser` | `PyPdfParser`, `LlmPdfParser` (over any `LlmClient`) |
| `Summarizer` | `SummarizeText` (over `LlmClient`) |
| `LlmClient` | `GeminiLlmClient`, `OpenAiLlmClient` |

## Use cases

```mermaid
flowchart LR
    UploadDocuments --> PdfStore & DocumentRepository & JobQueue
    GetDocument --> DocumentRepository
    WorkerLoop --> JobQueue
    WorkerLoop --> ProcessJob
    ProcessJob --> ProcessDocument
    ProcessJob --> DocumentRepository
    ProcessJob --> JobQueue
    ProcessDocument --> DocumentRepository & PdfStore & DocumentParser & Summarizer
```

| Use case | Responsibility |
|---|---|
| `UploadDocuments` | Validate every file first (PDF magic bytes, size), then store, create the document and enqueue. |
| `GetDocument` | Load a document or raise `DocumentNotFoundError`. |
| `ProcessDocument` | One attempt at the pipeline: load, parse, summarize, complete. A finished document is a no-op. |
| `ProcessJob` | **Delivery policy** around `ProcessDocument`: timeout, retry vs fail, ack. |
| `WorkerLoop` | One polling step: recover stale jobs first, then read one new job. |

Splitting `ProcessDocument` (what to do) from `ProcessJob` (when to give up) keeps business rules free of queue semantics.

## Data in Redis

| Key | Type | Content | TTL |
|---|---|---|---|
| `doc:{id}` | hash | `filename`, `parser`, `status`, `created_at`, `completed_at`, `pages` (JSON), `summary`, `error` | `RESULT_TTL_SECONDS` |
| `doc:{id}:pdf` | string | raw PDF bytes (API and workers share no volume) | `RESULT_TTL_SECONDS` |
| `documents:jobs` | stream | one entry per job: `document_id` | entries deleted on ack |

Consumer group: `workers`. Each worker is a consumer named `<hostname>-<pid>`.

## Technology choices

| Concern | Choice | Why |
|---|---|---|
| Queue | Redis Streams + consumer group | Ack, pending list and `XAUTOCLAIM` give at-least-once delivery and crash recovery without another broker. |
| Storage | Redis hashes with TTL | One dependency; results are transient by design. |
| PDF parsing | PyPDF (text) or an LLM (Markdown) | Fast and free vs. layout-aware; chosen per request. |
| LLM access | Port + two SDK adapters | Providers are swappable; the domain never sees SDK types. |
| Frontend | React + Vite + TypeScript | Polling UI with no server of its own. Dev server proxies `/api`. |
