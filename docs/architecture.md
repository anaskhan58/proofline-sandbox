# Architecture

## Overview

```
            ┌──────────────┐
 client ───►│ k8s Service  │ port 80 ──► targetPort "http"
            └──────┬───────┘
                   │
     ┌─────────────┼─────────────┐
     ▼             ▼             ▼
 ┌────────┐   ┌────────┐   ┌────────┐     Deployment: 3 replicas
 │ api pod│   │ api pod│   │ api pod│     uvicorn, 1 worker, port 8000
 │ pool≤10│   │ pool≤10│   │ pool≤10│     SQLAlchemy QueuePool per pod
 └───┬────┘   └───┬────┘   └───┬────┘
     └────────────┼────────────┘
                  ▼
        ┌───────────────────┐
        │ PostgreSQL 17     │  max_connections = 100
        └───────────────────┘
```

- **API**: FastAPI served by uvicorn (one worker process per container).
- **Database**: PostgreSQL 17. In production this is a managed instance shared
  with other internal tools; its `max_connections` is **100**.
- **Packaging**: one container image (`Dockerfile`), run locally with Docker
  Compose and in production with the manifests in `k8s/`.
- **CI**: GitHub Actions runs `pytest` on every push to `main` and every pull
  request. CI does not build images, deploy, or talk to a real database.

## Operational constraints

### Database connection budget

Each uvicorn process owns one SQLAlchemy pool. Its worst-case number of open
connections is `DB_POOL_SIZE + DB_MAX_OVERFLOW`. Across the cluster:

```
total = replicas × workers_per_pod × (DB_POOL_SIZE + DB_MAX_OVERFLOW)
```

PostgreSQL `max_connections` is 100. We reserve 10 for superuser/admin
access, migrations and other tools, leaving **90** for this service. During a
rolling update `maxSurge: 1` adds one extra pod temporarily.

Current budget: `(3 + 1 surge) × 1 × (5 + 5) = 40` — well within 90.

### Probe semantics

- `/health` is the **liveness** probe. It never touches the database, so a
  database outage does not cause Kubernetes to restart healthy containers.
- `/ready` is the **readiness** probe. It checks the database, so a pod that
  cannot reach PostgreSQL stops receiving traffic but is not killed.

### Ports

The container listens on **8000** (`Dockerfile` `CMD`). The Deployment names
that port `http`; the Service `targetPort` and both probes refer to it by name.
If the application port changes, `containerPort` must change with it.

### Resources

Each pod requests 100m CPU / 128Mi memory, limited to 500m CPU / 256Mi.
