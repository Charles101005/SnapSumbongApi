from rest_framework.views import APIView
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.request import Request
from rest_framework import status

from apps.reports.services import ReportService
from shared.results import DomainResultResponse
from shared.authorization.decorators import require_perm, require_any_perms
from shared.authorization import AllPermissions
from shared.pagination import SmallListPagination
from shared.ratelimit import rate_limit, StrictRateLimit, StandardRateLimit
from apps.reports.serializers.request.report_serializer import (
    ReportImageSignatureRequestSerializer,
    CreateReportRequestSerializer,
    GetReportListRequestSerializer,
    GetReportHistoryRequestSerializer,
    UpdateReportRequestSerializer,
    TransferReportRequestSerializer,
    ReopenReportRequestSerializer
)
from apps.reports.serializers.response.report_serializer import (
    ReportImageSignatureResponseSerializer,
    CreateReportResponseSerializer,
    GetReportListResponseSerializer,
    GetReportDetailResponseSerializer,
    GetReportHistoryDetailResponseSerializer
)


class ReportImageSignatureView(APIView):
    @rate_limit(StandardRateLimit)
    @require_any_perms(
        AllPermissions.REPORTS.CREATE,
        AllPermissions.REPORTS.UPDATE_ASSIGNED
    )
    def get(self, request: Request) -> Response:
        serializer = ReportImageSignatureRequestSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data
        result = ReportService.get_hazard_image_upload_credentials(
            user=request.user,
            image_count=validated_data["image_count"]
        )

        return DomainResultResponse(result).respond(
            serializer_class=ReportImageSignatureResponseSerializer,
            success_status_code=status.HTTP_200_OK,
        )


class ReportListView(APIView):
    @require_any_perms(
        AllPermissions.REPORTS.READ_ALL,
        AllPermissions.REPORTS.READ_ASSIGNED,
        AllPermissions.REPORTS.READ_OWN,
    )
    def get(self, request: Request) -> Response:
        serializer = GetReportListRequestSerializer(
            data=request.query_params,
            context={"user": request.user}
        )
        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data
        result = ReportService.list_authorized_reports(user=request.user, query_filters=validated_data)

        return DomainResultResponse(result).respond_with_pagination(
            request=request,
            pagination_class=SmallListPagination,
            serializer_class=GetReportListResponseSerializer,
            serializer_context={"user": request.user},
            success_status_code=status.HTTP_200_OK
        )

    @rate_limit(StrictRateLimit)
    @require_perm(AllPermissions.REPORTS.CREATE)
    def post(self, request: Request) -> Response:
        serializer = CreateReportRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data
        result = ReportService.create_assign_hazard_report(
            reported_by_id=request.user.user_id,
            category_id=validated_data["category_id"],
            latitude=validated_data["latitude"],
            longitude=validated_data["longitude"],
            address=validated_data["address"],
            description=validated_data["description"],
            is_anonymous=validated_data["is_anonymous"],
            image_urls=validated_data["image_urls"],
        )

        return DomainResultResponse(result).respond(
            serializer_class=CreateReportResponseSerializer,
            success_status_code=status.HTTP_201_CREATED,
        )


class ReportConfirmResolutionView(APIView):
    @rate_limit(StandardRateLimit)
    @require_perm(AllPermissions.REPORTS.UPDATE_OWN)
    def post(self, request: Request, report_number: str) -> Response:
        result = ReportService.confirm_report_resolution(
            user=request.user,
            report_number=report_number,
        )

        return DomainResultResponse(result).respond(
            success_status_code=status.HTTP_200_OK,
        )


class ReportReopenView(APIView):
    @rate_limit(StandardRateLimit)
    @require_perm(AllPermissions.REPORTS.UPDATE_OWN)
    def post(self, request: Request, report_number: str) -> Response:
        serializer = ReopenReportRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = ReportService.reopen_report_by_reporter(
            user=request.user,
            report_number=report_number,
            remarks=serializer.validated_data["remarks"],
        )

        return DomainResultResponse(result).respond(
            success_status_code=status.HTTP_200_OK,
        )


class ReportTransferView(APIView):
    @require_perm(AllPermissions.REPORTS.ASSIGN)
    def post(self, request: Request, report_number: str) -> Response:
        serializer = TransferReportRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data
        result = ReportService.transfer_report(
            user=request.user,
            report_number=report_number,
            assigned_to_user_number=validated_data["assigned_to"],
            remarks=validated_data.get("remarks") or None,
        )

        return DomainResultResponse(result).respond(
            success_status_code=status.HTTP_200_OK,
        )


class ReportClaimView(APIView):
    # Handlers self-claim New/unassigned reports or ones owned by an offline
    # officer. This needs only report:update_assigned (not report:assign).
    @rate_limit(StandardRateLimit)
    @require_perm(AllPermissions.REPORTS.UPDATE_ASSIGNED)
    def post(self, request: Request, report_number: str) -> Response:
        result = ReportService.claim_report(
            user=request.user,
            report_number=report_number,
        )

        return DomainResultResponse(result).respond(
            success_status_code=status.HTTP_200_OK,
        )


class ReportDetailView(APIView):
    @require_any_perms(
        AllPermissions.REPORTS.READ_ALL,
        AllPermissions.REPORTS.READ_ASSIGNED,
        AllPermissions.REPORTS.READ_OWN,
    )
    def get(self, request: Request, report_number: str) -> Response:
        result = ReportService.get_authorized_reports(user=request.user, report_number=report_number)

        return DomainResultResponse(result).respond(
            serializer_class=GetReportDetailResponseSerializer,
            serializer_context={"user": request.user},
            success_status_code=status.HTTP_200_OK,
        )

    @rate_limit(StandardRateLimit)
    @require_perm(AllPermissions.REPORTS.UPDATE_ASSIGNED)
    def patch(self, request: Request, report_number: str) -> Response:
        serializer = UpdateReportRequestSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data
        result = ReportService.update_authorized_assigned_report(
            user=request.user,
            report_number=report_number,
            new_status_str=validated_data.get("status"),
            new_severity_str=validated_data.get("severity"),
            new_category_id=validated_data.get("category_id"),
            remarks=validated_data.get("remarks"),
            resolution_images=validated_data.get("resolution_images"),
            validated_by_name=validated_data.get("validated_by_name"),
            ai_flag_decision=validated_data.get("ai_flag_decision"),
            activity=validated_data.get("activity"),
            activity_remarks=validated_data.get("activity_remarks"),
        )

        return DomainResultResponse(result).respond(
            success_status_code=status.HTTP_200_OK,
        )


@api_view(["GET"])
@require_any_perms(
    AllPermissions.REPORTS.READ_ASSIGNED,
    AllPermissions.REPORTS.READ_ALL,
)
def report_history_detail_view(request: Request, report_number: str) -> Response:
    serializer = GetReportHistoryRequestSerializer(data=request.query_params)
    serializer.is_valid(raise_exception=True)

    result = ReportService.get_authorized_reports(
        user=request.user,
        report_number=report_number
    )

    return DomainResultResponse(result).respond(
        serializer_class=GetReportHistoryDetailResponseSerializer,
        serializer_context={"ordering": serializer.validated_data["ordering"]},
        success_status_code=status.HTTP_200_OK,
    )
