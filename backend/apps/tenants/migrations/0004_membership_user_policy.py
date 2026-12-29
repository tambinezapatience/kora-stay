from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("tenants", "0003_audit_read_policy")]

    operations = [
        migrations.RunSQL(
            """
            DROP POLICY IF EXISTS memberships_hotel_isolation ON memberships_hotelmembership;
            CREATE POLICY memberships_hotel_isolation ON memberships_hotelmembership
                USING (
                    hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint
                    OR user_id = NULLIF(current_setting('app.user_id', true), '')::bigint
                )
                WITH CHECK (
                    hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint
                );
            """,
            """
            DROP POLICY IF EXISTS memberships_hotel_isolation ON memberships_hotelmembership;
            CREATE POLICY memberships_hotel_isolation ON memberships_hotelmembership
                USING (hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint)
                WITH CHECK (hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint);
            """,
        )
    ]
