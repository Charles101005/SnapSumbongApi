from decimal import Decimal

from rest_framework import serializers
from django.conf import settings

from apps.reports.constants import (
    AI_FLAG_DECISIONS,
    REPORT_ACTIVITY_SELECTABLE_VALUES,
)
from external.storage import StorageService, UploadIntent


PH_MIN_LATITUDE = Decimal("4.0")
PH_MAX_LATITUDE = Decimal("22.0")
PH_MIN_LONGITUDE = Decimal("114.0")
PH_MAX_LONGITUDE = Decimal("129.0")


class ReportImageSignatureRequestSerializer(serializers.Serializer):
    image_count = serializers.IntegerField(
        min_value=1,
        max_value=settings.STORAGE_CONFIG['MAX_SIGNATURE_COUNT']
    )


class CreateReportRequestSerializer(serializers.Serializer):
    category_id = serializers.IntegerField()
    latitude = serializers.DecimalField(
        max_digits=8,
        decimal_places=6,
        min_value=Decimal('-90.0'),
        max_value=Decimal('90.0')
    )
    longitude = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        min_value=Decimal('-180.0'),
        max_value=Decimal('180.0')
    )
    address = serializers.CharField(min_length=10, max_length=255)
    description = serializers.CharField(min_length=5, max_length=255)
    is_anonymous = serializers.BooleanField(default=False)

    image_urls = serializers.ListField(
        child=serializers.URLField(max_length=500),
        min_length=1,
        max_length=settings.STORAGE_CONFIG['MAX_SIGNATURE_COUNT']
    )

    def validate(self, attrs):
        lat = attrs.get("latitude")
        lng = attrs.get("longitude")

        if lat is not None and not (PH_MIN_LATITUDE <= lat <= PH_MAX_LATITUDE):
            raise serializers.ValidationError(
                {"latitude": "Reported location outside the Philippines."}
            )
        if lng is not None and not (PH_MIN_LONGITUDE <= lng <= PH_MAX_LONGITUDE):
            raise serializers.ValidationError(
                {"longitude": "Reported location outside the Philippines."}
            )

        return attrs

    def validate_image_urls(self, value):
        expected_base_url = StorageService.get_expected_response_base_url()
        expected_folder = f"/{UploadIntent.HAZARD_REPORTS.value}/"

        for url in value:
            if not url.startswith(expected_base_url) or expected_folder not in url:
                raise serializers.ValidationError("Invalid URL")

        return value


REPORT_LIST_ORDERING_CHOICES = [
    "report_number",
    "-report_number",
    "category__hazard_name",
    "-category__hazard_name",
    "address",
    "-address",
    "created_at",
    "-created_at",
    "due_at",
    "-due_at",
    "status",
    "-status",
    "severity",
    "-severity",
    "is_ai_flagged",
    "-is_ai_flagged",
    "assigned_to__last_name",
    "-assigned_to__last_name",
]


class GetReportListRequestSerializer(serializers.Serializer):
    #base
    q = serializers.CharField(required=False)
    category_id = serializers.IntegerField(required=False)
    status = serializers.CharField(required=False)

    #non-staff only
    created_at = serializers.DateField(required=False)

    #staff only
    exclude_closed = serializers.BooleanField(required=False, default=False)
    overdue = serializers.BooleanField(required=False, default=False)
    # Only reports the requesting handler could self-claim: unassigned New
    # reports, or Assigned reports whose assignee is offline. Resolved
    # server-side so the page count matches the filtered rows.
    claimable = serializers.BooleanField(required=False, default=False)
    # The "Assigned to you" queue tab: only reports whose current assignee is
    # the requesting user. Kept server-side for the same pagination reason.
    assigned_to_me = serializers.BooleanField(required=False, default=False)
    severity = serializers.CharField(required=False, min_length=2, max_length=2)
    from_date = serializers.DateField(required=False)
    to_date = serializers.DateField(required=False)
    ordering = serializers.ChoiceField(
        choices=REPORT_LIST_ORDERING_CHOICES,
        required=False,
        default="-created_at",
    )

    def validate(self, attrs):
        user = self.context.get("user")

        if user and user.is_staff:
            attrs.pop("created_at", None)
        else:
            attrs.pop("exclude_closed", None)
            attrs.pop("overdue", None)
            attrs.pop("claimable", None)
            attrs.pop("assigned_to_me", None)
            attrs.pop("severity", None)
            attrs.pop("from_date", None)
            attrs.pop("to_date", None)
            attrs.pop("ordering", None)

        return attrs


class GetReportHistoryRequestSerializer(serializers.Serializer):
    # Activity history defaults to newest-first; the client can flip the
    # ordering without changing any other query parameter.
    ordering = serializers.ChoiceField(
        choices=["asc", "desc"],
        required=False,
        default="desc",
    )


class ResolutionImageItemSerializer(serializers.Serializer):
    image_url = serializers.URLField(max_length=500)
    photo_type = serializers.ChoiceField(choices=["DURING", "AFTER"])

    def validate_image_url(self, value):
        expected_base_url = StorageService.get_expected_response_base_url()
        expected_folder = f"/{UploadIntent.REPORT_RESOLUTION.value}/"

        if not value.startswith(expected_base_url) or expected_folder not in value:
            raise serializers.ValidationError("Invalid URL")

        return value


class UpdateReportRequestSerializer(serializers.Serializer):
    severity = serializers.CharField()
    status = serializers.CharField()
    remarks = serializers.CharField()
    # Corrects the citizen's hazard category — only accepted while the
    # report sits in In Progress and always paired with a remark.
    category_id = serializers.IntegerField(required=False)
    # Optional activity note logged inside the In Progress/On-Hold handling
    # phase. It never changes the ticket status; it records dispatch, field
    # work, referrals, or coordination in the report's activity history.
    activity = serializers.ChoiceField(
        choices=list(REPORT_ACTIVITY_SELECTABLE_VALUES),
        required=False,
    )
    # Its own remark, separate from the status-change `remarks` field above.
    activity_remarks = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
    )

    # DO 47 §2: name of the technical personnel who validated the works —
    # required when transitioning to Resolved.
    validated_by_name = serializers.CharField(required=False, allow_blank=True)
    resolution_images = ResolutionImageItemSerializer(
        many=True,
        min_length=1,
        max_length=settings.STORAGE_CONFIG['MAX_SIGNATURE_COUNT'],
    )
    # Officer's answer to a pending AI screening flag: CLEARED (report is
    # valid) or CONFIRMED (report is invalid). Required when a flagged report
    # moves to On-Hold/Resolved/Closed/Invalid.
    ai_flag_decision = serializers.ChoiceField(
        choices=list(AI_FLAG_DECISIONS),
        required=False,
    )


class ReopenReportRequestSerializer(serializers.Serializer):
    # Reporter's reason for reopening a resolved report. The same 10-character
    # minimum as the citizen description and handling notes.
    remarks = serializers.CharField(min_length=10, max_length=500)


class TransferReportRequestSerializer(serializers.Serializer):
    # Target officer, identified the same way staff APIs identify users.
    assigned_to = serializers.CharField(max_length=20)
    # Optional audit note; does not overwrite the report's own remarks.
    remarks = serializers.CharField(required=False, allow_blank=True, default="")