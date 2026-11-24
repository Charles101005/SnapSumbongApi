from rest_framework import status
from rest_framework.response import Response
from rest_framework.request import Request
from rest_framework.views import APIView
from rest_framework.decorators import api_view

from shared.results import DomainResultResponse
from apps.accounts.services import UserService, EmailChangeService
from shared.authorization import AllPermissions
from shared.authorization.decorators import require_perm
from shared.ratelimit import rate_limit, StrictRateLimit, StandardRateLimit
from apps.accounts.serializers.response.profile_serializer import (
    GetProfileResponseSerializer,
    GetProfileImageSignatureResponseSerializer,
    VerifyEmailChangeResponseSerializer,
    UpdateReportAvailabilityResponseSerializer,
)
from apps.accounts.serializers.request.profile_serializer import (
    ChangePasswordRequestSerializer,
    UpdateProfileRequestSerializer,
    RequestEmailChangeRequestSerializer,
    VerifyEmailChangeRequestSerializer,
    ResendEmailChangeRequestSerializer,
    UpdateReportAvailabilityRequestSerializer,
)
from apps.accounts.serializers.response.verification_serializer import (
    VerificationSessionCreationResponseSerializer
)


@api_view(['GET'])
@rate_limit(StandardRateLimit)
@require_perm(AllPermissions.USERS.UPDATE_OWN)
def profile_image_signature_view(request: Request) -> Response:
    result = UserService.get_profile_image_upload_credentials(request.user)

    return DomainResultResponse(result).respond(
        serializer_class=GetProfileImageSignatureResponseSerializer,
        success_status_code=status.HTTP_200_OK,
    )


class ProfileView(APIView):
    @require_perm(AllPermissions.USERS.READ_OWN)
    def get(self, request: Request) -> Response:
        serializer = GetProfileResponseSerializer(request.user)

        return Response(data=serializer.data, status=status.HTTP_200_OK)

    @rate_limit(StandardRateLimit)
    @require_perm(AllPermissions.USERS.UPDATE_OWN)
    def patch(self, request: Request) -> Response:
        serializer = UpdateProfileRequestSerializer(data=request.data, partial=True, context={'request': request})
        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data
        result = UserService.update_profile(
            user=request.user,
            fields=validated_data
        )

        return DomainResultResponse(result).respond(
            success_status_code=status.HTTP_200_OK,
        )


@api_view(['POST'])
@rate_limit(StrictRateLimit)
@require_perm(AllPermissions.USERS.UPDATE_OWN)
def change_password(request: Request) -> Response:
    serializer = ChangePasswordRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    validated_data = serializer.validated_data
    result = UserService.authenticated_change_password(
        user=request.user,
        current_refresh_token=request.COOKIES.get('refresh'),
        current_password=validated_data['current_password'],
        new_password=validated_data['new_password'],
    )

    return DomainResultResponse(result).respond(
        success_status_code=status.HTTP_200_OK
    )

@api_view(['POST'])
@rate_limit(StandardRateLimit)
@require_perm(AllPermissions.USERS.DEACTIVATE_OWN)
def deactivate_account_view(request: Request) -> Response:
    result = UserService.deactivate_account(request.user)

    return DomainResultResponse(result).respond(
        success_status_code=status.HTTP_200_OK,
    )


@api_view(['PATCH'])
@rate_limit(StandardRateLimit)
@require_perm(AllPermissions.REPORTS.UPDATE_ASSIGNED)
def update_report_availability_view(request: Request) -> Response:
    # Self-service presence switch for report handlers. Offline handlers stop
    # receiving automatic assignments and transfers without losing their queue.
    serializer = UpdateReportAvailabilityRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    result = UserService.set_report_availability(
        user=request.user,
        is_available=serializer.validated_data['is_available'],
    )

    return DomainResultResponse(result).respond(
        serializer_class=UpdateReportAvailabilityResponseSerializer,
        success_status_code=status.HTTP_200_OK,
    )


@api_view(['POST'])
@rate_limit(StrictRateLimit)
@require_perm(AllPermissions.USERS.UPDATE_OWN)
def request_email_change_view(request: Request) -> Response:
    serializer = RequestEmailChangeRequestSerializer(data=request.data, context={'request': request})
    serializer.is_valid(raise_exception=True)

    result = EmailChangeService.request_email_change(
        user=request.user,
        new_email=serializer.validated_data['new_email'],
    )

    return DomainResultResponse(result).respond(
        serializer_class=VerificationSessionCreationResponseSerializer,
        success_status_code=status.HTTP_200_OK,
    )


@api_view(['POST'])
@rate_limit(StrictRateLimit)
@require_perm(AllPermissions.USERS.UPDATE_OWN)
def verify_email_change_view(request: Request) -> Response:
    serializer = VerifyEmailChangeRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    result = EmailChangeService.verify_email_change(
        user=request.user,
        email=request.data.get('email', ''),
        otp=serializer.validated_data['otp'],
    )

    return DomainResultResponse(result).respond(
        serializer_class=VerifyEmailChangeResponseSerializer,
        success_status_code=status.HTTP_200_OK,
    )


@api_view(['POST'])
@rate_limit(StrictRateLimit)
@require_perm(AllPermissions.USERS.UPDATE_OWN)
def resend_email_change_view(request: Request) -> Response:
    serializer = ResendEmailChangeRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    result = EmailChangeService.resend_email_change(
        user=request.user,
        email=serializer.validated_data['email'],
    )

    return DomainResultResponse(result).respond(
        serializer_class=VerificationSessionCreationResponseSerializer,
        success_status_code=status.HTTP_200_OK,
    )