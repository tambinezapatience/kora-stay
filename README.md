# Kora Stay

Kora Stay is a multi-tenant hotel management SaaS platform. Phase 1 establishes the secure infrastructure and application foundation for Django, FastAPI, PostgreSQL, pgvector and Redis.

## Phase 1 directory structure

```text
kora-stay/
├── backend/
│   ├── apps/
│   │   ├── accounts/
│   │   ├── tenants/
│   │   ├── memberships/
│   │   ├── access_control/
│   │   ├── audit/
│   │   └── common/
│   ├── config/
│   │   └── settings/
│   └── tests/
├── ai_service/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── schemas/
│   │   └── services/
│   └── tests/
├── infrastructure/
│   ├── docker/
│   ├── postgres/init/
│   └── scripts/
├── docker-compose.yml
├── .env.example
└── .gitignore
```

## Local setup

1. Copy the environment template:

   ```bash
   cp .env.example .env
   ```

2. Replace every `change-me-*` value in `.env`. Generate a strong internal service token with:

   ```bash
   python3 -c 'import secrets; print(secrets.token_urlsafe(48))'
   ```

   In shared or production environments, generate strong random secrets and keep them in a secret manager.

3. Start PostgreSQL and Redis:

   ```bash
   docker compose up -d postgres redis
   ```

4. Confirm service health:

   ```bash
   docker compose ps
   docker compose exec postgres pg_isready -U postgres -d kora_stay
   docker compose exec redis sh -c 'REDISCLI_AUTH="$REDIS_PASSWORD" redis-cli ping'
   ```

5. Verify pgvector:

   ```bash
   docker compose exec postgres psql -U postgres -d kora_stay \
     -c "SELECT extname, extversion FROM pg_extension WHERE extname = 'vector';"
   ```

To stop the infrastructure:

```bash
docker compose down
```

Use `docker compose down -v` only when intentionally deleting the local PostgreSQL volume.

## Database roles

The PostgreSQL initializer creates:

- `postgres`: the container bootstrap/superuser role used only for initialization and controlled administrative tasks.
- `kora_migrate`: a migration role for schema and RLS migration work.
- `kora_app`: a non-superuser runtime role. Django application processes must use this role and must not use `postgres`.

PostgreSQL and Redis ports are published only on `127.0.0.1` for local development.

## Application foundation

The Django API uses the non-superuser `kora_app` database role. FastAPI receives only its internal service token and Redis connection settings; it does not receive PostgreSQL credentials.

Build and start both application services after starting the infrastructure:

```bash
docker compose --profile phase1 up --build -d
```

Verify readiness:

```bash
curl --fail http://localhost:8000/api/health/live
curl --fail http://localhost:8000/api/health/ready
curl --fail http://localhost:8001/health/live
curl --fail http://localhost:8001/health/ready
```

The Django Ninja OpenAPI documentation is available at `http://localhost:8000/api/docs` in development.

Run the current service tests inside the application containers:

```bash
docker compose exec backend pytest
docker compose exec ai_service pytest
```

Python dependencies are pinned in `backend/requirements/` and `ai_service/requirements.txt`. Both containers use Python 3.12.3; Django 5.2 is selected as the current supported LTS line, while FastAPI and Django Ninja are independently versioned and pinned.

## Current Phase 1 boundary

The application and dependency health foundation is in place. Identity, custom user model, MFA, hotel/branch/membership models, RBAC, request-scoped tenant context, RLS policies and audit records are not complete yet. The runtime PostgreSQL roles are prepared, but RLS cannot be considered effective until tenant-owned tables and policies are implemented and tested with `kora_app`.
