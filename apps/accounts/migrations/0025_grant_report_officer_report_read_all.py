from django.db import migrations


PERMISSION_NAME = "report:read_all"
ROLE_CODE = "REPORT_OFFICER"


def _grant_report_read_all(apps, schema_editor):
    # Report Officers keep report:update_assigned (their edit scope stays
    # limited to reports assigned to them / unassigned New), but now also gain
    # system-wide visibility so they can see the full queue and self-claim
    # reports from offline officers.
    Roles = apps.get_model("apps_accounts", "Roles")
    Permissions = apps.get_model("apps_accounts", "Permissions")

    permission, _ = Permissions.objects.get_or_create(
        permission_name=PERMISSION_NAME,
        defaults={
            "description": "Allows the role to READ all hazard reports",
            "module": "reports",
        },
    )

    role = Roles.objects.filter(role_code=ROLE_CODE).first()
    if role is not None:
        role.permissions.add(permission)


def _revoke_report_read_all(apps, schema_editor):
    Roles = apps.get_model("apps_accounts", "Roles")
    Permissions = apps.get_model("apps_accounts", "Permissions")

    role = Roles.objects.filter(role_code=ROLE_CODE).first()
    permission = Permissions.objects.filter(permission_name=PERMISSION_NAME).first()

    if role is None or permission is None:
        return

    role.permissions.remove(permission)


class Migration(migrations.Migration):

    dependencies = [
        ("apps_accounts", "0024_grant_update_availability"),
    ]

    operations = [
        migrations.RunPython(
            _grant_report_read_all,
            _revoke_report_read_all,
        ),
    ]
