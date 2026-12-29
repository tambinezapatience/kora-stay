from django.db import migrations


PERMISSIONS = [
    ("room_type.view", "View room types"),
    ("room_type.manage", "Manage room types"),
    ("room.view", "View physical rooms"),
    ("room.manage", "Manage physical rooms"),
]


def seed_permissions(apps, schema_editor):
    permission_model = apps.get_model("access_control", "Permission")
    for code, name in PERMISSIONS:
        permission_model.objects.update_or_create(code=code, defaults={"name": name})


def remove_permissions(apps, schema_editor):
    permission_model = apps.get_model("access_control", "Permission")
    permission_model.objects.filter(code__in=[code for code, _ in PERMISSIONS]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("rooms", "0001_initial"),
        ("access_control", "0002_seed_permissions"),
    ]

    operations = [
        migrations.RunPython(seed_permissions, remove_permissions),
        migrations.RunSQL(
            """
            ALTER TABLE rooms_roomtype ENABLE ROW LEVEL SECURITY;
            ALTER TABLE rooms_roomtype FORCE ROW LEVEL SECURITY;
            CREATE POLICY rooms_roomtype_hotel_isolation ON rooms_roomtype
                USING (hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint)
                WITH CHECK (hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint);

            ALTER TABLE rooms_room ENABLE ROW LEVEL SECURITY;
            ALTER TABLE rooms_room FORCE ROW LEVEL SECURITY;
            CREATE POLICY rooms_room_hotel_isolation ON rooms_room
                USING (hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint)
                WITH CHECK (hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint);

            CREATE OR REPLACE FUNCTION validate_room_tenant()
            RETURNS trigger LANGUAGE plpgsql AS $$
            DECLARE
                branch_hotel bigint;
                room_type_hotel bigint;
            BEGIN
                SELECT hotel_id INTO branch_hotel FROM tenants_branch WHERE id = NEW.branch_id;
                SELECT hotel_id INTO room_type_hotel FROM rooms_roomtype WHERE id = NEW.room_type_id;
                IF branch_hotel IS NULL OR branch_hotel <> NEW.hotel_id THEN
                    RAISE EXCEPTION 'Room branch belongs to another hotel';
                END IF;
                IF room_type_hotel IS NULL OR room_type_hotel <> NEW.hotel_id THEN
                    RAISE EXCEPTION 'Room type belongs to another hotel';
                END IF;
                RETURN NEW;
            END;
            $$;
            CREATE TRIGGER validate_room_tenant_trigger
            BEFORE INSERT OR UPDATE ON rooms_room
            FOR EACH ROW EXECUTE FUNCTION validate_room_tenant();
            """,
            """
            DROP TRIGGER IF EXISTS validate_room_tenant_trigger ON rooms_room;
            DROP FUNCTION IF EXISTS validate_room_tenant();
            DROP POLICY IF EXISTS rooms_room_hotel_isolation ON rooms_room;
            DROP POLICY IF EXISTS rooms_roomtype_hotel_isolation ON rooms_roomtype;
            """,
        ),
    ]
