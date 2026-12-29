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
INSERT INTO rooms_roomtype (
    hotel_id, name, description, max_occupancy, adult_capacity, child_capacity,
    bed_configuration, base_price, currency, amenities, is_active, created_at, updated_at
)
SELECT id, 'RLS Test Type', '', 2, 2, 0, '', 100.00, 'RWF', '[]'::jsonb, true, now(), now()
FROM tenants_hotel WHERE slug='tenant-a'
ON CONFLICT DO NOTHING;
INSERT INTO rooms_room (
    hotel_id, branch_id, room_type_id, number, floor, operational_status,
    housekeeping_status, created_at, updated_at
)
SELECT h.id, b.id, rt.id, 'RLS-TEST-A', '', 'active', 'ready', now(), now()
FROM tenants_hotel h
JOIN tenants_branch b ON b.hotel_id = h.id AND b.code = 'A-MAIN'
JOIN rooms_roomtype rt ON rt.hotel_id = h.id AND rt.name = 'RLS Test Type'
WHERE h.slug = 'tenant-a'
ON CONFLICT DO NOTHING;

SELECT set_config('app.hotel_id', (SELECT id::text FROM tenants_hotel WHERE slug='tenant-a'), false);
DO $$
BEGIN
    IF (SELECT count(*) FROM tenants_branch) <> 1 THEN
        RAISE EXCEPTION 'Tenant A did not see exactly its own branch';
    END IF;
    IF (SELECT count(*) FROM rooms_room) <> 1 THEN
        RAISE EXCEPTION 'Tenant A did not see its room';
    END IF;
END $$;

SELECT set_config('app.hotel_id', (SELECT id::text FROM tenants_hotel WHERE slug='tenant-b'), false);
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM tenants_branch) THEN
        RAISE EXCEPTION 'Tenant B could read Tenant A branch';
    END IF;
    IF EXISTS (SELECT 1 FROM rooms_room) OR EXISTS (SELECT 1 FROM rooms_roomtype) THEN
        RAISE EXCEPTION 'Tenant B could read Tenant A room data';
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

BRANCH_ID=$(docker compose exec -T postgres psql -U postgres -d kora_stay -tAc \
  "SELECT b.id FROM tenants_branch b JOIN tenants_hotel h ON h.id=b.hotel_id WHERE h.slug='tenant-a' AND b.code='A-MAIN'")
ROOM_TYPE_ID=$(docker compose exec -T postgres psql -U postgres -d kora_stay -tAc \
  "SELECT rt.id FROM rooms_roomtype rt JOIN tenants_hotel h ON h.id=rt.hotel_id WHERE h.slug='tenant-a' AND rt.name='RLS Test Type'")

docker compose exec -T -e PGPASSWORD="$APP_PASSWORD" postgres \
  psql -v ON_ERROR_STOP=1 -v branch_id="$BRANCH_ID" -v room_type_id="$ROOM_TYPE_ID" \
  -U kora_app -d kora_stay >/tmp/kora-cross-tenant-room.out 2>&1 <<'SQL' || true
SELECT set_config('app.hotel_id', (SELECT id::text FROM tenants_hotel WHERE slug='tenant-b'), false);
INSERT INTO rooms_room (
    hotel_id, branch_id, room_type_id, number, floor, operational_status,
    housekeeping_status, created_at, updated_at
)
VALUES (
    (SELECT id FROM tenants_hotel WHERE slug = 'tenant-a'),
    :'branch_id'::bigint,
    :'room_type_id'::bigint,
    'RLS-CROSS', '', 'active', 'ready', now(), now()
);
SQL

grep -Eq 'row-level security policy|Room branch belongs to another hotel|Room type belongs to another hotel' \
  /tmp/kora-cross-tenant-room.out || {
    echo "Cross-tenant room write was not rejected" >&2
    exit 1
}
rm -f /tmp/kora-cross-tenant-room.out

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
