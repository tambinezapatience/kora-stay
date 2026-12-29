from django.db import migrations


TENANT_POLICY_SQL = """
ALTER TABLE tenants_branch ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenants_branch FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenants_branch_hotel_isolation ON tenants_branch;
CREATE POLICY tenants_branch_hotel_isolation ON tenants_branch
    USING (hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint)
    WITH CHECK (hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint);

ALTER TABLE memberships_hotelmembership ENABLE ROW LEVEL SECURITY;
ALTER TABLE memberships_hotelmembership FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS memberships_hotel_isolation ON memberships_hotelmembership;
CREATE POLICY memberships_hotel_isolation ON memberships_hotelmembership
    USING (hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint)
    WITH CHECK (hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint);

ALTER TABLE memberships_branchrestriction ENABLE ROW LEVEL SECURITY;
ALTER TABLE memberships_branchrestriction FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS memberships_branchrestriction_isolation ON memberships_branchrestriction;
CREATE POLICY memberships_branchrestriction_isolation ON memberships_branchrestriction
    USING (
        EXISTS (
            SELECT 1
            FROM memberships_hotelmembership hm
            JOIN tenants_branch b ON b.id = memberships_branchrestriction.branch_id
            WHERE hm.id = memberships_branchrestriction.membership_id
              AND hm.hotel_id = b.hotel_id
              AND hm.hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint
        )
    )
    WITH CHECK (
        EXISTS (
            SELECT 1
            FROM memberships_hotelmembership hm
            JOIN tenants_branch b ON b.id = memberships_branchrestriction.branch_id
            WHERE hm.id = memberships_branchrestriction.membership_id
              AND hm.hotel_id = b.hotel_id
              AND hm.hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint
        )
    );

ALTER TABLE access_control_role ENABLE ROW LEVEL SECURITY;
ALTER TABLE access_control_role FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS access_control_role_hotel_isolation ON access_control_role;
CREATE POLICY access_control_role_hotel_isolation ON access_control_role
    USING (hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint)
    WITH CHECK (hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint);

ALTER TABLE access_control_membershiprole ENABLE ROW LEVEL SECURITY;
ALTER TABLE access_control_membershiprole FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS access_control_membershiprole_isolation ON access_control_membershiprole;
CREATE POLICY access_control_membershiprole_isolation ON access_control_membershiprole
    USING (
        EXISTS (
            SELECT 1
            FROM memberships_hotelmembership hm
            JOIN access_control_role r ON r.id = access_control_membershiprole.role_id
            WHERE hm.id = access_control_membershiprole.membership_id
              AND hm.hotel_id = r.hotel_id
              AND hm.hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint
        )
    )
    WITH CHECK (
        EXISTS (
            SELECT 1
            FROM memberships_hotelmembership hm
            JOIN access_control_role r ON r.id = access_control_membershiprole.role_id
            WHERE hm.id = access_control_membershiprole.membership_id
              AND hm.hotel_id = r.hotel_id
              AND hm.hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint
        )
    );

ALTER TABLE audit_auditevent ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_auditevent FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS audit_auditevent_hotel_isolation ON audit_auditevent;
CREATE POLICY audit_auditevent_hotel_isolation ON audit_auditevent
    USING (
        hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint
    )
    WITH CHECK (
        hotel_id IS NULL
        OR hotel_id = NULLIF(current_setting('app.hotel_id', true), '')::bigint
    );

REVOKE UPDATE, DELETE ON TABLE audit_auditevent FROM kora_app;

CREATE OR REPLACE FUNCTION validate_membership_branch_tenant()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    membership_hotel bigint;
    branch_hotel bigint;
BEGIN
    SELECT hotel_id INTO membership_hotel FROM memberships_hotelmembership WHERE id = NEW.membership_id;
    SELECT hotel_id INTO branch_hotel FROM tenants_branch WHERE id = NEW.branch_id;
    IF membership_hotel IS NULL OR branch_hotel IS NULL OR membership_hotel <> branch_hotel THEN
        RAISE EXCEPTION 'Cross-tenant branch restriction';
    END IF;
    RETURN NEW;
END;
$$;
DROP TRIGGER IF EXISTS validate_membership_branch_tenant_trigger ON memberships_branchrestriction;
CREATE TRIGGER validate_membership_branch_tenant_trigger
BEFORE INSERT OR UPDATE ON memberships_branchrestriction
FOR EACH ROW EXECUTE FUNCTION validate_membership_branch_tenant();

CREATE OR REPLACE FUNCTION validate_membership_role_tenant()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    membership_hotel bigint;
    role_hotel bigint;
BEGIN
    SELECT hotel_id INTO membership_hotel FROM memberships_hotelmembership WHERE id = NEW.membership_id;
    SELECT hotel_id INTO role_hotel FROM access_control_role WHERE id = NEW.role_id;
    IF membership_hotel IS NULL OR role_hotel IS NULL OR membership_hotel <> role_hotel THEN
        RAISE EXCEPTION 'Cross-tenant role assignment';
    END IF;
    RETURN NEW;
END;
$$;
DROP TRIGGER IF EXISTS validate_membership_role_tenant_trigger ON access_control_membershiprole;
CREATE TRIGGER validate_membership_role_tenant_trigger
BEFORE INSERT OR UPDATE ON access_control_membershiprole
FOR EACH ROW EXECUTE FUNCTION validate_membership_role_tenant();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS validate_membership_role_tenant_trigger ON access_control_membershiprole;
DROP FUNCTION IF EXISTS validate_membership_role_tenant();
DROP TRIGGER IF EXISTS validate_membership_branch_tenant_trigger ON memberships_branchrestriction;
DROP FUNCTION IF EXISTS validate_membership_branch_tenant();
GRANT UPDATE, DELETE ON TABLE audit_auditevent TO kora_app;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("tenants", "0001_initial"),
        ("memberships", "0001_initial"),
        ("access_control", "0001_initial"),
        ("audit", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(TENANT_POLICY_SQL, REVERSE_SQL),
    ]
