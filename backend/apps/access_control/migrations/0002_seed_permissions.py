from django.db import migrations


PERMISSIONS = [
    ("hotel.view", "View hotel"),
    ("hotel.manage", "Manage hotel"),
    ("branch.view", "View branches"),
    ("branch.manage", "Manage branches"),
    ("employee.view", "View employees"),
    ("employee.manage", "Manage employees"),
    ("membership.manage", "Manage hotel memberships"),
    ("role.manage", "Manage roles"),
    ("permission.assign", "Assign permissions"),
    ("audit.view", "View audit history"),
]


def seed(apps, schema_editor):
    permission = apps.get_model("access_control", "Permission")
    for code, name in PERMISSIONS:
        permission.objects.update_or_create(code=code, defaults={"name": name})


def unseed(apps, schema_editor):
    permission = apps.get_model("access_control", "Permission")
    permission.objects.filter(code__in=[code for code, _ in PERMISSIONS]).delete()


class Migration(migrations.Migration):
    dependencies = [("access_control", "0001_initial")]

    operations = [migrations.RunPython(seed, unseed)]
