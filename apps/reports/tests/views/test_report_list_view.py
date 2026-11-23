import pytest

from apps.accounts.tests.factories import UserFactory
from apps.reports.models import HazardReports
from apps.reports.tests.factories import HazardReportFactory


@pytest.mark.django_db
class TestReportListView:
    def test_citizen_list_hides_staff_only_fields(self, api_client, citizen_role):
        reporter = UserFactory(role=citizen_role)
        HazardReportFactory(
            reported_by=reporter,
            severity="P1",
            address="Sampaloc, Manila, Metro Manila",
        )

        api_client.force_authenticate(user=reporter)
        response = api_client.get("/reports/")

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        row = data["results"][0]
        assert "severity" not in row
        assert "address" not in row
        assert "resolved_at" not in row
        assert row["report_number"].startswith("REPT-")

    def test_staff_status_filter_narrows_results(self, api_client, supervisor_role):
        supervisor = UserFactory(role=supervisor_role, is_staff=True)
        new_report = HazardReportFactory(
            status=HazardReports.Status.NEW, severity="P1"
        )
        HazardReportFactory(status=HazardReports.Status.IN_PROGRESS, severity="P2")

        api_client.force_authenticate(user=supervisor)
        response = api_client.get("/reports/", {"status": "NEW"})

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        assert data["results"][0]["report_number"] == new_report.report_number

    def test_staff_search_filters_by_report_number(
        self, api_client, supervisor_role
    ):
        supervisor = UserFactory(role=supervisor_role, is_staff=True)
        match = HazardReportFactory(severity="P1")
        HazardReportFactory(severity="P2")

        api_client.force_authenticate(user=supervisor)
        response = api_client.get("/reports/", {"q": match.report_number})

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        assert data["results"][0]["report_number"] == match.report_number

    def test_default_ordering_is_newest_first(self, api_client, supervisor_role):
        supervisor = UserFactory(role=supervisor_role, is_staff=True)
        first = HazardReportFactory(severity="P1")
        second = HazardReportFactory(severity="P2")

        api_client.force_authenticate(user=supervisor)
        response = api_client.get("/reports/")

        assert response.status_code == 200
        numbers = [row["report_number"] for row in response.json()["results"]]
        # Created later => newer created_at => appears first.
        assert numbers == [second.report_number, first.report_number]

    def test_ordering_severity_ascending(self, api_client, supervisor_role):
        supervisor = UserFactory(role=supervisor_role, is_staff=True)
        HazardReportFactory(severity="P3")
        HazardReportFactory(severity="P1")
        HazardReportFactory(severity="P2")

        api_client.force_authenticate(user=supervisor)
        response = api_client.get("/reports/", {"ordering": "severity"})

        assert response.status_code == 200
        severities = [row["severity"] for row in response.json()["results"]]
        assert severities == ["P1", "P2", "P3"]

    def test_ordering_severity_descending(self, api_client, supervisor_role):
        supervisor = UserFactory(role=supervisor_role, is_staff=True)
        HazardReportFactory(severity="P1")
        HazardReportFactory(severity="P2")
        HazardReportFactory(severity="P3")

        api_client.force_authenticate(user=supervisor)
        response = api_client.get("/reports/", {"ordering": "-severity"})

        assert response.status_code == 200
        severities = [row["severity"] for row in response.json()["results"]]
        assert severities == ["P3", "P2", "P1"]

    def test_ordering_flags_first(self, api_client, supervisor_role):
        supervisor = UserFactory(role=supervisor_role, is_staff=True)
        HazardReportFactory(is_ai_flagged=False, severity="P1")
        HazardReportFactory(is_ai_flagged=True, severity="P2")

        api_client.force_authenticate(user=supervisor)
        response = api_client.get("/reports/", {"ordering": "-is_ai_flagged"})

        assert response.status_code == 200
        flags = [row["is_ai_flagged"] for row in response.json()["results"]]
        assert flags == [True, False]

    def test_ordering_combines_with_filter(self, api_client, supervisor_role):
        supervisor = UserFactory(role=supervisor_role, is_staff=True)
        HazardReportFactory(status=HazardReports.Status.NEW, severity="P3")
        HazardReportFactory(status=HazardReports.Status.NEW, severity="P1")
        HazardReportFactory(status=HazardReports.Status.IN_PROGRESS, severity="P2")

        api_client.force_authenticate(user=supervisor)
        response = api_client.get(
            "/reports/",
            {"status": "NEW", "ordering": "severity"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 2
        assert [row["severity"] for row in data["results"]] == ["P1", "P3"]

    def test_unknown_ordering_is_rejected(self, api_client, supervisor_role):
        supervisor = UserFactory(role=supervisor_role, is_staff=True)
        HazardReportFactory(severity="P1")

        api_client.force_authenticate(user=supervisor)
        # A value outside the allow-list is a 400, not a silent fallback —
        # request input never reaches order_by.
        response = api_client.get("/reports/", {"ordering": "report_number; DROP"})

        assert response.status_code == 400

    def test_non_staff_ordering_is_ignored(self, api_client, citizen_role):
        reporter = UserFactory(role=citizen_role)
        HazardReportFactory(reported_by=reporter, severity="P3")
        HazardReportFactory(reported_by=reporter, severity="P1")

        api_client.force_authenticate(user=reporter)
        response = api_client.get("/reports/", {"ordering": "-severity"})

        assert response.status_code == 200
        # Citizen rows never expose severity; the request is simply accepted
        # with the default order rather than erroring on a staff-only param.
        assert response.json()["count"] == 2

    def test_ordering_pagination_has_no_overlap(self, api_client, supervisor_role):
        supervisor = UserFactory(role=supervisor_role, is_staff=True)
        for severity in ["P1", "P2", "P3", "P4", "P5"]:
            HazardReportFactory(severity=severity)

        api_client.force_authenticate(user=supervisor)
        page_one = api_client.get(
            "/reports/", {"ordering": "severity", "page": 1, "page_size": 2}
        ).json()["results"]
        page_two = api_client.get(
            "/reports/", {"ordering": "severity", "page": 2, "page_size": 2}
        ).json()["results"]

        seen = [row["report_number"] for row in page_one + page_two]
        assert len(seen) == len(set(seen))
        assert [row["severity"] for row in page_one] == ["P1", "P2"]
