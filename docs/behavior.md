# Behavior

What happens at runtime, step by step. For structure see [architecture.md](architecture.md).

## Document lifecycle

```mermaid
stateDiagram-v2
    [*] --> queued: upload accepted
    queued --> processing: worker starts
    processing --> processing: reclaimed after worker crash
    processing --> completed: pages + summary stored
    queued --> failed: permanent error / attempts exhausted
    processing --> failed: permanent error / attempts exhausted / timeout
    completed --> [*]
    failed --> [*]
```

`completed` and `failed` are **terminal**: the domain raises `InvalidTransitionError` on any further change, and a redelivered job for a terminal document is a no-op.

| Status | `pages` | `summary` | `error` | `completed_at` |
|---|---|---|---|---|
| `queued` | null | null | null | null |
| `processing` | null | null | null | null |
| `completed` | list | text | null | set |
| `failed` | null | null | safe message | set |

## Upload

```mermaid
sequenceDiagram
    autonumber
    participant C as Client
    participant A as API
    participant R as Redis
    C->>A: POST /api/v1/documents (files[], parser)
    A->>A: body cap, file count, parser allowed?
    A->>A: validate every file (size, %PDF- magic)
    loop each file
        A->>R: SET doc:id:pdf (TTL)
        A->>R: HSET doc:id status=queued (TTL)
        A->>R: XADD documents:jobs
    end
    A-->>C: 202 documents[{document_id, status: queued}]
```

All files are validated **before** anything is stored, so a bad file never leaves a partial upload. (A Redis failure midway is the exception; see [Known limitations](../README.md#known-limitations).)

## Processing

```mermaid
sequenceDiagram
    autonumber
    participant W as Worker
    participant R as Redis
    participant P as Parser
    participant L as Gemini
    W->>R: XAUTOCLAIM stale jobs (idle > CLAIM_IDLE_MS)
    W->>R: XREADGROUP one new job
    W->>R: HSET status=processing
    W->>R: GET doc:id:pdf
    W->>P: parse(pdf)
    P-->>W: pages
    W->>L: summarize(text)
    L-->>W: summary
    W->>R: HSET status=completed, pages, summary
    W->>R: XACK + XDEL (one transaction)
```

- **Summaries** use the whole text when it fits `SUMMARY_MAX_CHARS`. Otherwise the text is split on paragraph boundaries, each chunk is summarized concurrently, and the partial summaries are combined by one more call.
- A document with no extractable text completes with the summary "No text content could be extracted from this document." without calling the LLM.
- `LlmPdfParser` asks the model for Markdown with `<<<PAGE n>>>` markers. If the model ignores them, the whole output becomes page 1.

## Delivery policy (retry, fail, recover)

`ProcessJob.handle` decides what happens after each delivery.

```mermaid
flowchart TD
    start([job delivered]) --> over{delivery_count ><br/>MAX_ATTEMPTS?}
    over -- yes --> failrep[mark failed:<br/>Processing failed repeatedly] --> ack
    over -- no --> run[ProcessDocument<br/>with JOB_TIMEOUT_SECONDS]
    run -- success --> ack
    run -- document missing --> drop[log, drop job] --> ack
    run -- error --> retry{retryable and<br/>attempts left?}
    retry -- yes --> pending[leave unacked in<br/>pending list]
    retry -- no --> failmsg[mark failed with<br/>safe message] --> ack
    ack([XACK + XDEL])
    pending -.-> reclaim[[another delivery after CLAIM_IDLE_MS]] -.-> start
```

### Error classification

| Error | Retryable | Result message |
|---|---|---|
| Unreadable PDF (`UnreadablePdfError`) | no | `Could not read the PDF` |
| Unsupported parser | no | `Unsupported parser '<name>'` |
| Source file expired | yes | `Source file is no longer available` |
| AI parser failure (`ParsingError`) | yes | `The AI parser could not process the PDF` |
| Summary failure (`SummarizationError`) | yes | `Summary could not be generated` |
| Job exceeded `JOB_TIMEOUT_SECONDS` | yes | `Processing timed out` |
| Any other exception | yes | `Unexpected processing error` |
| Redelivered more than `MAX_ATTEMPTS` | n/a | `Processing failed repeatedly` |

Messages are always safe for clients: raw exception text and provider details go to logs only.

### Crash recovery

```mermaid
sequenceDiagram
    participant W1 as Worker 1
    participant R as Redis (pending list)
    participant W2 as Worker 2
    W1->>R: XREADGROUP job
    Note over W1: crashes mid-job, no ACK
    Note over R: entry stays pending, idle time grows
    W2->>R: XAUTOCLAIM (idle > CLAIM_IDLE_MS)
    R-->>W2: job, times_delivered = 2
    W2->>R: process, then XACK + XDEL
```

`times_delivered` is the retry counter, so a PDF that kills every worker is failed after `MAX_ATTEMPTS` instead of looping forever. `CLAIM_IDLE_MS` must exceed `JOB_TIMEOUT_SECONDS * 1000` (enforced by settings validation) so a healthy worker's job is never taken over.

### Shutdown

On `SIGTERM`/`SIGINT` the worker finishes the current polling step, closes Redis and exits. Kubernetes gives workers a 60 s grace period.

## Polling from a client

```mermaid
flowchart LR
    up[POST] --> id[document_id] --> get[GET /documents/id]
    get --> st{status}
    st -- queued / processing --> wait[wait 2s, back off to 15s] --> get
    st -- completed --> done([show pages + summary])
    st -- failed --> err([show error])
    get -- 404 --> gone([expired or unknown id])
```

The React UI does exactly this and keeps ids in `localStorage` (key `docproc.history`) because the API has no list endpoint.
