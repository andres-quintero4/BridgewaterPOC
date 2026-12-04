# Operations

## Deployment topologies

```mermaid
flowchart TB
    subgraph compose[Docker Compose]
        c_api[api :8000] --> c_redis[(redis)]
        c_worker[worker xN] --> c_redis
    end
    subgraph k8s[Kubernetes: namespace docproc]
        svc[Service api :80] --> api_pods[api x2<br/>probes /health /ready]
        api_pods --> k_redis[(redis<br/>Deployment, no volume)]
        worker_pods[worker x2] --> k_redis
        cfg[ConfigMap docproc-config] -.-> api_pods & worker_pods
        sec[Secret docproc-secrets] -.-> api_pods & worker_pods
    end
```

Both run the **same image**; the worker only changes the command to `python -m app.document.presentation.worker`.

### Docker Compose

```bash
docker compose up --build            # redis, api (:8000), worker
docker compose up --scale worker=3   # more workers
```

### Kubernetes

```bash
kubectl apply -f k8s/base/namespace.yaml
kubectl -n docproc create secret generic docproc-secrets \
  --from-literal=GEMINI_API_KEY=... [--from-literal=OPENAI_API_KEY=...]
kubectl apply -k k8s/base
kubectl -n docproc port-forward svc/api 8000:80
kubectl -n docproc scale deployment/worker --replicas=5
```

The base pulls `ghcr.io/andres-quintero4/bridgewaterpoc:latest`, which is private by default; make the package public or add an `imagePullSecret`. For a local cluster, skip the registry:

```bash
docker build -t docproc:local . && kubectl apply -k k8s/overlays/local
```

| Manifest | Contents |
|---|---|
| `k8s/base/namespace.yaml` | Namespace `docproc` |
| `k8s/base/configmap.yaml` | Non-secret settings (must be valid `Settings` fields; tested) |
| `k8s/base/redis.yaml` | Redis Deployment + Service (no persistence) |
| `k8s/base/api.yaml` | 2 replicas, probes, ClusterIP Service 80 to 8000 |
| `k8s/base/worker.yaml` | 2 replicas, 60 s termination grace |
| `k8s/overlays/local` | Swaps the image for `docproc:local` |

### Scaling

| Scale | How | Notes |
|---|---|---|
| Throughput | More workers | Each is a consumer in group `workers`; Redis spreads jobs |
| LLM pressure | `AI_MAX_CONCURRENCY` | Per worker process, so total = workers x value |
| API | More API replicas | Stateless |

## CI/CD

```mermaid
flowchart LR
    push([push / PR to main]) --> test[test<br/>ruff, mypy, pytest + Redis service]
    push --> frontend[frontend<br/>npm ci, test, build]
    test --> image[image<br/>docker build]
    frontend --> image
    image -- "push to main only" --> ghcr[(GHCR<br/>:sha and :latest)]
```

Defined in `.github/workflows/ci.yml`. Pull requests build the image but do not push it. The image name is lowercased because registries reject uppercase repository names.

## Observability

- **Logs**: plain text on stdout (`time level logger message`). Failed jobs log the full exception; clients only see the safe message.
- **Liveness / readiness**: `/health` and `/ready`.
- **Inspect the queue**:

```bash
docker compose exec redis redis-cli XLEN documents:jobs
docker compose exec redis redis-cli XPENDING documents:jobs workers
docker compose exec redis redis-cli HGETALL doc:<document_id>
```

`XPENDING` showing entries that never clear means workers are failing or dead; they are reclaimed after `CLAIM_IDLE_MS`.

## Production notes

- Put a reverse-proxy body limit in front of the API; the in-app cap is a backstop.
- Redis here is a single instance with no persistence in Kubernetes. Use managed Redis (or a StatefulSet with AOF) if jobs must survive a Redis restart.
- Add an Ingress and TLS; none is provided.
- Summaries are LLM output and can contain details absent from the source.

See [Known limitations](../README.md#known-limitations) for the full list.
