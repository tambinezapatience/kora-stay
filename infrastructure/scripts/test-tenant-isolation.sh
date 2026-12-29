#!/bin/sh
set -eu

cd "$(dirname "$0")/../.."
APP_PASSWORD=$(grep '^POSTGRES_APP_PASSWORD=' .env | cut -d= -f2-)

docker compose exec -T -e PGPASSWORD="$APP_PASSWORD" postgres psql -v ON_ERROR_STOP=1 -U kora_app -d kora_stay >/dev/null <<'SQL'
INSERT INTO tenants_hotel (name, slug, is_active, timezone_name, created_at, updated_at)
SELECT 'Tenant A', 'tenant-a', true, 'Africa/Kigali', now(), now()
WHERE NOT EXISTS (SELECT 1 FROM tenants_hotel WHERE slug='tenant-a');
INSERT INTO tenants_hotel (name, slug, is_active, timezone_name, created_at, updated_at)
SELECT 'Tenant B', 'tenant-b', true, 'Africa/Kigali', now(), now()
WHERE NOT EXISTS (SELECT 1 FROM tenants_hotel WHERE slug='tenant-b');

SELECT set_config('app.hotel_id', (SELECT id::text FROM tenants_hotel WHERE slug='tenant-a'), false);
INSERT INTO tenants_branch (hotel_id, name, code, address, is_active, created_at, updated_at)
SELECT id, 'A Main', 'A-MAIN', '', true, now(), now()
FROM tenants_hotel WHERE slug='tenant-a'
ON CONFLICT DO NOTHING;

SELECT set_config('app.hotel_id', (SELECT id::text FROM tenants_hotel WHERE slug='tenant-a'), false);
DO $$
BEGIN
    IF (SELECT count(*) FROM tenants_branch) <> 1 THEN
        RAISE EXCEPTION 'Tenant A did not see exactly its own branch';
    END IF;
END $$;

SELECT set_config('app.hotel_id', (SELECT id::text FROM tenants_hotel WHERE slug='tenant-b'), false);
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM tenants_branch) THEN
        RAISE EXCEPTION 'Tenant B could read Tenant A branch';
    END IF;
END $$;

SELECT set_config('app.hotel_id', '', false);
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM tenants_branch) THEN
        RAISE EXCEPTION 'Empty tenant context could read tenant branches';
    END IF;
END $$;
SQL

docker compose exec -T -e PGPASSWORD="$APP_PASSWORD" postgres psql -v ON_ERROR_STOP=1 -U kora_app -d kora_stay >/tmp/kora-cross-tenant.out 2>&1 <<'SQL' || true
SELECT set_config('app.hotel_id', (SELECT id::text FROM tenants_hotel WHERE slug='tenant-b'), false);
INSERT INTO tenants_branch (hotel_id, name, code, address, is_active, created_at, updated_at)
SELECT id, 'Cross Tenant', 'A-CROSS', '', true, now(), now()
FROM tenants_hotel WHERE slug='tenant-a';
SQL

grep -q 'row-level security policy' /tmp/kora-cross-tenant.out || {
    echo "Cross-tenant write was not rejected" >&2
    exit 1
}
rm -f /tmp/kora-cross-tenant.out
echo "Tenant RLS isolation smoke test passed"
