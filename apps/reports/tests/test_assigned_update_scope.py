import pytest

from apps.accounts.models import Permissions
from apps.accounts.tests.factories import RoleFactory, UserFactory
from apps.reports.exceptions.report_exception import ReportDoesNotExistException
from apps.reports.models import HazardReports
from apps.reports.services import ReportService
from apps.reports.tests.factories import HazardReportFactory
from shared.authorization import AllPermissions


def _role_with_permissions(*permission_names):
    permissions = Permissions.objects.filter(permission_name__in=permission_names)
    return RoleFactory(permissions=list(permissions))


@pytest.mark.django_db
class TestUpdateAssignedReportScope:
    def test_read_all_does_not_widen_update_assigned_to_other_reports(
            self, seeded_rbac
    ):
        # A role with broad read access plus report:update_assigned must still
        # only be able to edit reports assigned to that user.
        actor_role = _role_with_permissions(
            AllPermissions.REPORTS.READ_ALL.name,
            AllPermissions.REPORTS.UPDATE_ASSIGNED.name,
        )
        actor = UserFactory(role=actor_role, is_staff=True)
        other_officer = UserFactory(
            role=_role_with_permissions(
                AllPermissions.REPORTS.UPDATE_ASSIGNED.name
            ),
            is_staff=True,
        )
        report = HazardReportFactory(
            assigned_to=other_officer,
            status=HazardReports.Status.ASSIGNED,
        )

        with pytest.raises(ReportDoesNotExistException):
            ReportService.update_authorized_assigned_report(
                user=actor,
                report_number=report.report_number,
                new_status_str=HazardReports.Status.IN_PROGRESS.value,
                new_severity_str="P2",
            )

        report.refresh_from_db()
        assert report.status == HazardReports.Status.ASSIGNED
        assert report.severity is None

    def test_assigned_officer_can_still_update_own_report(self, seeded_rbac):
        actor_role = _role_with_permissions(
            AllPermissions.REPORTS.READ_ALL.name,
            AllPermissions.REPORTS.UPDATE_ASSIGNED.name,
        )
        actor = UserFactory(role=actor_role, is_staff=True)
        report = HazardReportFactory(
            assigned_to=actor,
            status=HazardReports.Status.ASSIGNED,
        )

        result = ReportService.update_authorized_assigned_report(
            user=actor,
            report_number=report.report_number,
            new_status_str=HazardReports.Status.IN_PROGRESS.value,
            new_severity_str="P2",
        )

        assert result.is_success
        report.refresh_from_db()
        assert report.status == HazardReports.Status.IN_PROGRESS
        assert report.severity == "P2"
