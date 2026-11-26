import pytest

from apps.analytics.services.analytic_service import AnalyticService
from apps.audits.models import AuditLogs
from apps.reports.models import HazardReports
from apps.reports.services import ReportService
from apps.reports.domain_errors.report_error import (
    AlreadyAssignedToSelfError,
    ReportNotClaimableError,
    TargetOfficerOnlineError,
)
from apps.reports.tests.factories import HazardReportFactory
from apps.accounts.tests.factories import UserFactory


@pytest.mark.django_db
class TestClaimReport:
    def _report(self, *, status, assigned_to=None, citizen_role=None):
        return HazardReportFactory(
            status=status,
            assigned_to=assigned_to,
            reported_by=UserFactory(role=citizen_role),
        )

    def test_claim_new_report_assigns_claimant_and_moves_to_assigned(
        self, report_officer_role, citizen_role
    ):
        claimant = UserFactory(role=report_officer_role, is_staff=True, is_available=True)
        report = self._report(
            status=HazardReports.Status.NEW,
            citizen_role=citizen_role,
        )

        result = ReportService.claim_report(user=claimant, report_number=report.report_number)

        assert result.is_success
        report.refresh_from_db()
        assert report.assigned_to_id == claimant.user_id
        assert report.status == HazardReports.Status.ASSIGNED
        assert report.audit_logs.filter(action=AuditLogs.ActionType.TRANSFER).count() == 1

    def test_claim_from_active_online_officer_is_refused(
        self, report_officer_role, citizen_role
    ):
        claimant = UserFactory(role=report_officer_role, is_staff=True, is_available=True)
        owner = UserFactory(
            role=report_officer_role, is_staff=True, is_active=True, is_available=True
        )
        report = self._report(
            status=HazardReports.Status.ASSIGNED,
            assigned_to=owner,
            citizen_role=citizen_role,
        )

        result = ReportService.claim_report(user=claimant, report_number=report.report_number)

        assert result.error is TargetOfficerOnlineError
        report.refresh_from_db()
        assert report.assigned_to_id == owner.user_id

    def test_claim_from_offline_officer_succeeds(self, report_officer_role, citizen_role):
        claimant = UserFactory(role=report_officer_role, is_staff=True, is_available=True)
        owner = UserFactory(
            role=report_officer_role, is_staff=True, is_active=True, is_available=False
        )
        report = self._report(
            status=HazardReports.Status.ASSIGNED,
            assigned_to=owner,
            citizen_role=citizen_role,
        )

        result = ReportService.claim_report(user=claimant, report_number=report.report_number)

        assert result.is_success
        report.refresh_from_db()
        assert report.assigned_to_id == claimant.user_id
        # A claim is a handoff, not a workflow transition.
        assert report.status == HazardReports.Status.ASSIGNED

    def test_claim_from_deactivated_officer_succeeds_even_if_still_available(
        self, report_officer_role, citizen_role
    ):
        # Regression: deactivation used to leave is_available=True, which made
        # the report permanently unclaimable ("owned" by a dead account).
        claimant = UserFactory(role=report_officer_role, is_staff=True, is_available=True)
        owner = UserFactory(
            role=report_officer_role, is_staff=True, is_active=False, is_available=True
        )
        report = self._report(
            status=HazardReports.Status.ASSIGNED,
            assigned_to=owner,
            citizen_role=citizen_role,
        )

        result = ReportService.claim_report(user=claimant, report_number=report.report_number)

        assert result.is_success
        report.refresh_from_db()
        assert report.assigned_to_id == claimant.user_id

    def test_claiming_own_report_is_refused(self, report_officer_role, citizen_role):
        owner = UserFactory(role=report_officer_role, is_staff=True, is_available=True)
        report = self._report(
            status=HazardReports.Status.ASSIGNED,
            assigned_to=owner,
            citizen_role=citizen_role,
        )

        result = ReportService.claim_report(user=owner, report_number=report.report_number)

        assert result.error is AlreadyAssignedToSelfError

    def test_claim_on_in_progress_report_is_refused(self, report_officer_role, citizen_role):
        claimant = UserFactory(role=report_officer_role, is_staff=True, is_available=True)
        owner = UserFactory(
            role=report_officer_role, is_staff=True, is_active=False, is_available=False
        )
        report = self._report(
            status=HazardReports.Status.IN_PROGRESS,
            assigned_to=owner,
            citizen_role=citizen_role,
        )

        result = ReportService.claim_report(user=claimant, report_number=report.report_number)

        assert result.error is ReportNotClaimableError


@pytest.mark.django_db
class TestClaimableFilter:
    def test_claimable_includes_deactivated_owners_reports(
        self, report_officer_role, citizen_role
    ):
        viewer = UserFactory(role=report_officer_role, is_staff=True, is_available=True)
        dead_owner = UserFactory(
            role=report_officer_role, is_staff=True, is_active=False, is_available=True
        )
        live_owner = UserFactory(
            role=report_officer_role, is_staff=True, is_active=True, is_available=True
        )

        claimable = HazardReportFactory(
            status=HazardReports.Status.ASSIGNED,
            assigned_to=dead_owner,
            reported_by=UserFactory(role=citizen_role),
        )
        HazardReportFactory(
            status=HazardReports.Status.ASSIGNED,
            assigned_to=live_owner,
            reported_by=UserFactory(role=citizen_role),
        )

        result = ReportService.list_authorized_reports(
            user=viewer, query_filters={"claimable": True}
        )

        assert result.value.count() == 1
        assert result.value.first().report_id == claimable.report_id


@pytest.mark.django_db
class TestMetricScopeParity:
    def test_handler_metrics_total_matches_visible_report_count(
        self, report_officer_role, citizen_role
    ):
        # The Operations chips read metrics while the table reads the list;
        # they must never disagree for the same viewer.
        viewer = UserFactory(role=report_officer_role, is_staff=True, is_available=True)
        reporter = UserFactory(role=citizen_role)
        HazardReportFactory(status=HazardReports.Status.NEW, reported_by=reporter)
        HazardReportFactory(
            status=HazardReports.Status.ASSIGNED,
            assigned_to=viewer,
            reported_by=reporter,
        )

        list_count = ReportService.list_authorized_reports(
            user=viewer, query_filters={}
        ).value.count()
        metrics_total = AnalyticService.get_authorized_report_metrics(viewer).value["total_count"]

        assert metrics_total == list_count
