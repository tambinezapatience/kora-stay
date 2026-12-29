from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("tenants", "0002_tenant_rls")]

    operations = [
        migrations.RunSQL(
            """
            DROP POLICY IF EXISTS audit_auditevent_hotel_isolation ON audit_auditevent;
            CREATE POLICY audit_auditevent_hotel_isolation ON audit_auditevent
                USING (
                    hotel_id IS NOT NULL
                    AND hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint
                )
                WITH CHECK (
                    hotel_id IS NULL
                    OR hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint
                );
            """,
            """
            DROP POLICY IF EXISTS audit_auditevent_hotel_isolation ON audit_auditevent;
            CREATE POLICY audit_auditevent_hotel_isolation ON audit_auditevent
                USING (hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint)
                WITH CHECK (hotel_id IS NULL OR hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint);
            """,
        )
    ]
