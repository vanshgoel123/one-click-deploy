# AutoDevOps Control Plane

Production-focused control plane to deploy Dockerized applications from public GitHub repositories onto AWS EC2, with asynchronous job execution, live deployment status, and lifecycle cleanup.

## Key Features

- FastAPI control-plane APIs with background execution via Celery + Redis.
- Frontend dashboard for deployment tracking and instance termination.
- Dynamic EC2 provisioning: key pair, security group, and instance lifecycle.
- Backend and frontend deployment from user-provided Dockerfiles.
- Input validation, API-token guard, and per-IP rate limiting.
- Health endpoints and container health checks for improved reliability.
- Persistent deployment metadata in SQLite (`database/db.sqlite3`).

## Architecture

```mermaid
flowchart LR
      U[User Browser] -->|HTTP| API[FastAPI Web]
      API -->|enqueue| Q[(Redis)]
      W[Celery Worker] -->|consume| Q
      W -->|AWS SDK| AWS[(EC2 / Security Group / Key Pair)]
      W -->|SSH| EC2[Provisioned EC2 Instance]
      API --> DB[(SQLite)]
      W --> DB
```

## Tech Stack

- Backend: FastAPI, Pydantic v2, Celery, boto3, Paramiko
- Async / Queue: Redis
- Data: SQLite
- Infra: Docker, Docker Compose, AWS EC2
- Frontend: HTML, CSS, vanilla JavaScript

## Quick Start (Local)

1. Create env file:

```bash
cp .env.example .env
```

2. Set required values in `.env`:

- `AWS_ACCESS_KEY`
- `AWS_SECRET_KEY`
- Optional but recommended: `DEPLOY_API_TOKEN`
- Restrict network access for production:
   - `SSH_ALLOWED_CIDR`
   - `APP_ALLOWED_CIDR`

3. Start services:

```bash
docker compose up --build
```

4. Open UI:

- Home: `http://localhost:8000`
- Dashboard: `http://localhost:8000/dashboard`
- Health: `http://localhost:8000/health`

## Environment Variables

| Variable | Purpose | Default |
|---|---|---|
| `REDIS_URL` | Celery broker/result backend | `redis://redis:6379/0` |
| `AWS_ACCESS_KEY` | AWS access key | empty |
| `AWS_SECRET_KEY` | AWS secret key | empty |
| `DEPLOY_API_TOKEN` | API guard token for deploy/delete endpoints | empty (disabled) |
| `ALLOWED_REPO_HOSTS` | Comma-separated git hosts | `github.com` |
| `SSH_ALLOWED_CIDR` | CIDR for inbound SSH on provisioned SG | `0.0.0.0/0` |
| `APP_ALLOWED_CIDR` | CIDR for inbound app ports | `0.0.0.0/0` |
| `DEPLOY_RATE_LIMIT_PER_MINUTE` | Deploy endpoint throttle | `5` |
| `DELETE_RATE_LIMIT_PER_MINUTE` | Delete endpoint throttle | `10` |
| `AWS_REGION` | EC2 region | `us-east-1` |
| `AMI_ID` | EC2 machine image | Ubuntu AMI |
| `INSTANCE_TYPE` | EC2 type | `t3.micro` |
| `ROOT_VOLUME_SIZE_GB` | Root disk size | `30` |

## API Overview

- `POST /deploy`
   - Starts async deployment task.
   - Requires payload with `repo_url`, optional dockerfiles/ports.
   - If `DEPLOY_API_TOKEN` is set, pass header `x-api-token`.
- `GET /status/{task_id}`
   - Poll task state and result metadata.
- `GET /apps`
   - Returns deployment records.
- `DELETE /delete/{instance_id}`
   - Terminates EC2 + related resources.
   - If `DEPLOY_API_TOKEN` is set, pass header `x-api-token`.

## Deployment Notes

- For internet-facing demo, put FastAPI behind a reverse proxy with TLS.
- Restrict inbound CIDRs (`SSH_ALLOWED_CIDR`, `APP_ALLOWED_CIDR`) before production.
- Rotate AWS credentials periodically.
- Remove/rotate any previously exposed PEM keys immediately.

## Demo / Screenshots

- Add your live demo URL here: `https://<your-domain-or-ip>`
- Suggested screenshots:
   - Home deployment form
   - In-progress deployment status
   - Dashboard with running and deleted instances

## CI/CD Recommendation

- Add GitHub Actions workflow:
   - Lint + type checks + security scan
   - Build image and push to registry
   - Deploy to target environment (staging then production)

## Future Improvements

- Move from SQLite to PostgreSQL for multi-user concurrency.
- Add JWT/RBAC with user accounts and audit logs.
- Add OpenTelemetry traces + Prometheus metrics + Grafana dashboards.
- Add task retry policies and dead-letter queue.
- Add Terraform for infrastructure provisioning.
- Add blue/green or canary rollout strategy.