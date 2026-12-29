#!/bin/sh
set -eu

cd "$(dirname "$0")/../.."

docker compose ps --format json >/dev/null

docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U postgres -d kora_stay \
  -tAc "SELECT extname FROM pg_extension WHERE extname = 'vector';" | grep -q '^vector$'

docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U postgres -d kora_stay \
  -tAc "SELECT 1 FROM pg_roles WHERE rolname = 'kora_app' AND NOT rolsuper AND NOT rolbypassrls;" | grep -q '^1$'

docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U postgres -d kora_stay \
  -tAc "SELECT 1 FROM pg_roles WHERE rolname = 'kora_migrate' AND NOT rolsuper AND NOT rolbypassrls;" | grep -q '^1$'

REDIS_PASSWORD="$(grep '^REDIS_PASSWORD=' .env | cut -d= -f2-)"; export REDIS_PASSWORD
docker compose exec -T -e REDISCLI_AUTH="$REDIS_PASSWORD" redis redis-cli ping \
  | grep -q PONG

echo "Phase 1 infrastructure smoke test passed"
