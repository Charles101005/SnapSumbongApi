from django.db import migrations


PERMISSION_NAME = "analytic:read_all_metrics"
ROLE_CODE = "REPORT_OFFICER"


def _grant_read_all_metrics(apps, schema_editor):
    # Report Officers now see every report (report:read_all), so their summary
    # chips and dashboard totals must be scoped the same way. Without this the
    # table shows all reports while every count shows only their own queue.
    Roles = apps.get_model("apps_accounts", "Roles")
    Permissions = apps.get_model("apps_accounts", "Permissions")

    permission, _ = Permissions.objects.get_or_create(
        permission_name=PERMISSION_NAME,
        defaults={
            "description": "Allows the role to READ system-wide metrics",
            "module": "analytics",
        },
    )

    role = Roles.objects.filter(role_code=ROLE_CODE).first()
    if role is not None:
        role.permissions.add(permission)


def _revoke_read_all_metrics(apps, schema_editor):
    Roles = apps.get_model("apps_accounts", "Roles")
    Permissions = apps.get_model("apps_accounts", "Permissions")

    role = Roles.objects.filter(role_code=ROLE_CODE).first()
    permission = Permissions.objects.filter(permission_name=PERMISSION_NAME).first()

    if role is None or permission is None:
        return

    role.permissions.remove(permission)


class Migration(migrations.Migration):

    dependencies = [
        ("apps_accounts", "0025_grant_report_officer_report_read_all"),
    ]

    operations = [
        migrations.RunPython(
            _grant_read_all_metrics,
            _revoke_read_all_metrics,
        ),
    ]
