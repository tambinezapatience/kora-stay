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

2. Replace every `change-me-*` value in `.env`. In shared or production environments, generate strong random secrets.

3. Start PostgreSQL and Redis:

   ```bash
   docker compose up -d postgres redis
   ```

4. Confirm service health:

   ```bash
   docker compose ps
   docker compose exec postgres pg_isready -U postgres -d kora_stay
   docker compose exec redis redis-cli -a "$REDIS_PASSWORD" ping
   ```

   Read `REDIS_PASSWORD` from `.env`; do not write real secrets into shell history or source files.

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
