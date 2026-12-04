# Configuration

All settings are environment variables (case-insensitive), loaded from `.env` when present. Source of truth: [`app/shared/settings.py`](../app/shared/settings.py). Never commit `.env`; `.env.example` lists the names.

## Secrets

| Variable | Required | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | yes | Summaries and the `gemini` parser |
| `OPENAI_API_KEY` | no | Setting it enables the `openai` parser. Unset: requests for it get `400`. |

## Tunables

| Variable | Default | Group | Meaning |
|---|---|---|---|
| `REDIS_URL` | `redis://localhost:6379/0` | infra | Redis connection |
| `GEMINI_MODEL` | `gemini-3.1-flash-lite` | LLM | Gemini model id |
| `GEMINI_TIMEOUT_SECONDS` | `90` | LLM | Per request |
| `OPENAI_MODEL` | `gpt-5-mini` | LLM | OpenAI model id |
| `OPENAI_TIMEOUT_SECONDS` | `90` | LLM | Per request |
| `AI_MAX_CONCURRENCY` | `4` | LLM | Concurrent calls per client, per worker process |
| `SUMMARY_MAX_CHARS` | `200000` | LLM | Longer text is summarized in chunks, then combined |
| `MAX_UPLOAD_MB` | `10` | upload | Per file |
| `MAX_FILES_PER_REQUEST` | `10` | upload | Per request |
| `RESULT_TTL_SECONDS` | `86400` | storage | Lifetime of the PDF and its result |
| `MAX_ATTEMPTS` | `3` | delivery | Deliveries before a job is failed |
| `JOB_TIMEOUT_SECONDS` | `240` | delivery | Hard cap per job |
| `CLAIM_IDLE_MS` | `300000` | delivery | Idle time before another worker takes over a pending job |
| `WORKER_BLOCK_MS` | `5000` | delivery | How long a worker waits for new work per poll |

## Constraints

- `CLAIM_IDLE_MS` must be greater than `JOB_TIMEOUT_SECONDS * 1000`; otherwise startup fails. This stops a healthy, slow job from being taken over and run twice.
- The Redis socket timeout is derived as `WORKER_BLOCK_MS / 1000 + 10` seconds so blocking reads are not cut off.

## Where values come from

```mermaid
flowchart LR
    defaults[Defaults in settings.py] --> env[Process environment]
    dotenv[".env (local, Compose)"] --> env
    cm["ConfigMap docproc-config (Kubernetes)"] --> env
    secret["Secret docproc-secrets (Kubernetes)"] --> env
    env --> settings[Settings object]
```

Precedence: real environment variables beat `.env`, which beats defaults. In Compose, `REDIS_URL` is overridden to `redis://redis:6379/0`.
