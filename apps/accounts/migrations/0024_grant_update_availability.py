from django.db import migrations


PERMISSION_NAME = "employee:update_availability"
DEFAULT_ROLE_CODES = ("SUPERVISOR", "SYSTEM_ADMIN")


def _grant_update_availability(apps, schema_editor):
    Roles = apps.get_model("apps_accounts", "Roles")
    Permissions = apps.get_model("apps_accounts", "Permissions")

    permission, _ = Permissions.objects.get_or_create(
        permission_name=PERMISSION_NAME,
        defaults={
            "description": "Allows the role to UPDATE a report handler's availability",
            "module": "employees",
        },
    )

    roles = Roles.objects.filter(role_code__in=DEFAULT_ROLE_CODES)
    for role in roles:
        role.permissions.add(permission)


def _revoke_update_availability(apps, schema_editor):
    Roles = apps.get_model("apps_accounts", "Roles")
    Permissions = apps.get_model("apps_accounts", "Permissions")

    permission = Permissions.objects.filter(permission_name=PERMISSION_NAME).first()
    if permission is None:
        return

    roles = Roles.objects.filter(role_code__in=DEFAULT_ROLE_CODES)
    for role in roles:
        role.permissions.remove(permission)


class Migration(migrations.Migration):

    dependencies = [
        ("apps_accounts", "0023_users_is_available"),
    ]

    operations = [
        migrations.RunPython(
            _grant_update_availability,
            _revoke_update_availability,
        ),
    ]
