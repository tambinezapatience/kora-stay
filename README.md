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

   Generate the MFA encryption key independently:

   ```bash
   python3 -c 'import base64,secrets; print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())'
   ```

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

Run schema migrations through the separate migration role:

```bash
docker compose --profile migrations run --rm migrate
```

Create the initial privileged account from the command line:

```bash
docker compose exec backend python manage.py createsuperuser
```

There is no public account-registration endpoint or Django admin login. Staff MFA is required before protected API operations are available.

Default privileges grant the runtime role DML access to tables and sequences created by the migration role, but not schema ownership or DDL rights.

## Authentication foundation

The Django user model authenticates by normalized email and uses Argon2id for new password hashes. Session-based login, logout, current-user and password-change endpoints are available under `/api/auth/`. The `GET /api/auth/csrf` endpoint returns a CSRF token for browser clients; unsafe API methods require it.

Privileged staff accounts are required to enroll TOTP MFA. MFA secrets are encrypted at rest using the independently generated `MFA_ENCRYPTION_KEY`. Recovery codes are not implemented yet; use an owner-managed recovery process until that workflow is added.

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
docker compose exec -e DJANGO_SETTINGS_MODULE=config.settings.test backend pytest
docker compose exec ai_service pytest
```

Python dependencies are pinned in `backend/requirements/` and `ai_service/requirements.txt`. Both containers use Python 3.12.3; Django 5.2 is selected as the current supported LTS line, while FastAPI and Django Ninja are independently versioned and pinned.

## Current Phase 1 boundary

Phase 1 identity and tenant foundation plus Phase 2 room-management Milestone 1 are implemented. Hotels, branches, memberships, branch restrictions, roles, permissions, membership role assignments, audit events, room types and rooms have tenant-scoped models. Request tenant context derives from active membership and is transaction-local. Tenant data is protected by PostgreSQL RLS and cross-tenant foreign relationships are blocked by database triggers.

Verify tenant isolation with:

```bash
./infrastructure/scripts/test-tenant-isolation.sh
```

## Room management (Phase 2, Milestone 1)

Room types and physical rooms use the active membership’s hotel; callers cannot set the hotel ID in write payloads. Room/room-type operations require their separate RBAC capabilities (`room.view`, `room.manage`, `room_type.view`, `room_type.manage`). `GET /api/memberships/active/{hotel_id}` sets the active hotel only after verifying membership. Branch-restricted memberships can access only their explicitly allowed branches.

Endpoints:

- `GET /api/room-types?limit=100&offset=0`
- `POST /api/room-types`
- `GET /api/room-types/{id}`
- `PATCH /api/room-types/{id}` (set `is_active=false` to deactivate)
- `GET /api/rooms?branch_id={id}&limit=100&offset=0`
- `POST /api/rooms`
- `GET /api/rooms/{id}`
- `PATCH /api/rooms/{id}`

Room operational state and housekeeping state remain separate. The response’s `availability_status` is derived: a room must be operationally active and housekeeping-ready/inspected to report available. Reservation occupancy is not implemented yet.
