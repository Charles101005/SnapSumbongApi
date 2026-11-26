from rest_framework import status

from shared.results import DomainError


DuplicateStatusTransitionError = DomainError(
    detail="The report is already in the specified status. No update was performed.",
    status_code=status.HTTP_409_CONFLICT,
    error_code="DUPLICATE_STATUS_TRANSITION",
)

InvalidReportUpdateError = DomainError(
    detail="Remarks or resolution images can only come with a status change.",
    status_code=status.HTTP_400_BAD_REQUEST,
    error_code="INVALID_REPORT_UPDATE",
)

StatusResolutionImageConflictError = DomainError(
    detail="Resolution images can only be uploaded when transitioning to resolved status.",
    status_code=status.HTTP_400_BAD_REQUEST,
    error_code="STATUS_RESOLUTION_IMAGE_CONFLICT",
)

ResolutionImageRequiredError = DomainError(
    detail="Resolution images are required when transitioning to resolved status.",
    status_code=status.HTTP_400_BAD_REQUEST,
    error_code="RESOLUTION_IMAGE_REQUIRED",
)

MissingDuringPhotoError = DomainError(
    detail="The photolog requires at least one 'During' photo of the rectification works.",
    status_code=status.HTTP_400_BAD_REQUEST,
    error_code="MISSING_DURING_PHOTO",
)

MissingAfterPhotoError = DomainError(
    detail="The photolog requires at least one 'After' photo of the completed rectification.",
    status_code=status.HTTP_400_BAD_REQUEST,
    error_code="MISSING_AFTER_PHOTO",
)

MandatoryRemarksStatusError = DomainError(
    detail="A detailed remark is required when moving a report to this status.",
    status_code=status.HTTP_400_BAD_REQUEST,
    error_code="MANDATORY_REMARKS_STATUS",
)

AssignedStatusTransitionError = DomainError(
    detail="An Assigned report can only move to In Progress, or to Invalid when a pending AI screening flag is confirmed.",
    status_code=status.HTTP_400_BAD_REQUEST,
    error_code="ASSIGNED_STATUS_TRANSITION",
)

StatusTransitionNotAllowedError = DomainError(
    detail="The report cannot move directly to this status from its current stage.",
    status_code=status.HTTP_409_CONFLICT,
    error_code="STATUS_TRANSITION_NOT_ALLOWED",
)

ActivityRemarksRequiredError = DomainError(
    detail="A remark is required when logging a report activity.",
    status_code=status.HTTP_400_BAD_REQUEST,
    error_code="ACTIVITY_REMARKS_REQUIRED",
)

ActivityRemarksWithoutActivityError = DomainError(
    detail="An activity note must include an activity type.",
    status_code=status.HTTP_400_BAD_REQUEST,
    error_code="ACTIVITY_REMARKS_WITHOUT_ACTIVITY",
)

ReferralRequiresOnHoldError = DomainError(
    detail="A referral activity must be recorded while the report is On-Hold.",
    status_code=status.HTTP_409_CONFLICT,
    error_code="REFERRAL_REQUIRES_ON_HOLD",
)

ReportActivityNotPermittedError = DomainError(
    detail="Activities can only be recorded while a report is In Progress or On-Hold.",
    status_code=status.HTTP_409_CONFLICT,
    error_code="REPORT_ACTIVITY_NOT_PERMITTED",
)

MandatorySeverityStatusError = DomainError(
    detail="A severity (P1-P5) is required when a report starts In Progress or moves to On-Hold/Resolved.",
    status_code=status.HTTP_400_BAD_REQUEST,
    error_code="MANDATORY_SEVERITY_STATUS",
)

CategoryChangeNotPermittedError = DomainError(
    detail="The hazard category can only be changed while the report is In Progress.",
    status_code=status.HTTP_409_CONFLICT,
    error_code="CATEGORY_CHANGE_NOT_PERMITTED",
)

MandatoryCategoryRemarksError = DomainError(
    detail="A detailed remark is required when changing the hazard category.",
    status_code=status.HTTP_400_BAD_REQUEST,
    error_code="MANDATORY_CATEGORY_REMARKS",
)

ReportNotResolvedError = DomainError(
    detail="Only reports with resolved status can be confirmed by the reporter.",
    status_code=status.HTTP_409_CONFLICT,
    error_code="CONFIRMATION_NOT_RESOLVED",
)

ReportNotReopenableError = DomainError(
    detail="Only resolved reports can be reopened. Closed reports are final.",
    status_code=status.HTTP_409_CONFLICT,
    error_code="REPORT_NOT_REOPENABLE",
)

ReopenRemarksRequiredError = DomainError(
    detail="A reason of at least 10 characters is required when reopening a report.",
    status_code=status.HTTP_400_BAD_REQUEST,
    error_code="REOPEN_REMARKS_REQUIRED",
)

ValidatorNameRequiredError = DomainError(
    detail="The name of the validator is required when transitioning to resolved status.",
    status_code=status.HTTP_400_BAD_REQUEST,
    error_code="VALIDATOR_NAME_REQUIRED",
)

ReportNotTransferableError = DomainError(
    detail="Only open reports can be transferred. This report has already been resolved or closed.",
    status_code=status.HTTP_409_CONFLICT,
    error_code="REPORT_NOT_TRANSFERABLE",
)

InvalidTransferTargetError = DomainError(
    detail="The selected account is not an active officer eligible to handle reports.",
    status_code=status.HTTP_400_BAD_REQUEST,
    error_code="INVALID_TRANSFER_TARGET",
)

AlreadyAssignedToTargetError = DomainError(
    detail="The report is already assigned to the selected officer.",
    status_code=status.HTTP_409_CONFLICT,
    error_code="ALREADY_ASSIGNED_TO_TARGET",
)

ReportBlockedByWarningsError = DomainError(
    detail="Your account has reached the maximum allowed warnings and can no longer submit hazard reports.",
    status_code=status.HTTP_403_FORBIDDEN,
    error_code="REPORT_BLOCKED_BY_WARNINGS",
)

AiFlagReviewRequiredError = DomainError(
    detail="This report has an AI screening flag. Answer whether the report is valid before changing its status.",
    status_code=status.HTTP_400_BAD_REQUEST,
    error_code="AI_FLAG_REVIEW_REQUIRED",
)

AiFlagReviewUnavailableError = DomainError(
    detail="This report has no pending AI screening flag to review.",
    status_code=status.HTTP_409_CONFLICT,
    error_code="AI_FLAG_REVIEW_UNAVAILABLE",
)

AiFlagDecisionStatusMismatchError = DomainError(
    detail="Confirming the AI flag requires moving the report to Invalid, and clearing it cannot be combined with an Invalid status.",
    status_code=status.HTTP_400_BAD_REQUEST,
    error_code="AI_FLAG_DECISION_STATUS_MISMATCH",
)

InvalidClaimantError = DomainError(
    detail="Only active, online report handlers can claim reports.",
    status_code=status.HTTP_403_FORBIDDEN,
    error_code="INVALID_CLAIMANT",
)

AlreadyAssignedError = DomainError(
    detail="This report is already assigned to an officer.",
    status_code=status.HTTP_409_CONFLICT,
    error_code="ALREADY_ASSIGNED",
)

AlreadyAssignedToSelfError = DomainError(
    detail="This report is already assigned to you.",
    status_code=status.HTTP_409_CONFLICT,
    error_code="ALREADY_ASSIGNED_TO_SELF",
)

TargetOfficerOnlineError = DomainError(
    detail="This report belongs to an online officer. Ask a supervisor to transfer it instead.",
    status_code=status.HTTP_409_CONFLICT,
    error_code="TARGET_OFFICER_ONLINE",
)

ReportNotClaimableError = DomainError(
    detail="Only New or Assigned reports can be claimed.",
    status_code=status.HTTP_409_CONFLICT,
    error_code="REPORT_NOT_CLAIMABLE",
)
