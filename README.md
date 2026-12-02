# Proofline Sandbox API

A small FastAPI + PostgreSQL inventory service used as a sandbox for
evaluating deployment and pull request review tooling.

## What it does

It stores "items" (a name and an optional description) in PostgreSQL and
exposes them over a JSON API:

| Method | Path           | Purpose                                         |
|--------|----------------|-------------------------------------------------|
| GET    | `/health`      | Liveness: the process is up (no database call)  |
| GET    | `/ready`       | Readiness: the database is reachable            |
| POST   | `/items`       | Create an item                                  |
| GET    | `/items`       | List items                                      |
| GET    | `/items/{id}`  | Fetch one item                                  |

Interactive API docs are served at `/docs` when the app is running.

## Project layout

```
app/                 FastAPI application (config, DB pool, models, routes)
tests/               pytest suite (runs against in-memory SQLite)
k8s/                 Kubernetes Deployment, Service, ConfigMap, example Secret
docs/architecture.md Architecture and operational constraints
Dockerfile           Container image
docker-compose.yml   Local stack: API + PostgreSQL
.github/workflows/   CI: runs the test suite on every push and pull request
```

## Run the tests

```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest -q
```

The tests use an in-memory SQLite database, so no PostgreSQL server is needed.

## Run locally with Docker Compose

```bash
docker compose up --build
curl http://localhost:8080/health
curl http://localhost:8080/ready
```

## Configuration

| Variable          | Default                                           | Meaning                               |
|-------------------|---------------------------------------------------|---------------------------------------|
| `DATABASE_URL`    | `postgresql+psycopg2://app:app@localhost:5432/app` | SQLAlchemy database URL               |
| `DB_POOL_SIZE`    | `10`                                              | Persistent connections per process    |
| `DB_MAX_OVERFLOW` | `10`                                              | Extra burst connections per process   |
| `DB_POOL_TIMEOUT` | `30`                                              | Seconds to wait for a free connection |

## Deploying to Kubernetes

The manifests in `k8s/` are illustrative; this repository is not deployed
anywhere. Create the `proofline-db` secret out-of-band (see
`k8s/secret.example.yaml`), then:

```bash
kubectl apply -f k8s/configmap.yaml -f k8s/deployment.yaml -f k8s/service.yaml
```

See [docs/architecture.md](docs/architecture.md) for the operational
constraints (connection budget, probe semantics, ports) to respect when
changing these files.
