from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.decorators import api_view

from shared import results
from shared.results import DomainResultResponse
from apps.accounts.services import RoleService
from shared.authorization import AllPermissions
from shared.authorization.decorators import require_any_perms
from shared.authorization.service import AuthorizationService
from apps.accounts.serializers.response.lookup_serializer import LookupRolesResponseSerializer


@api_view(["GET"])
# The AUDITS.READ_* grants are intentional: the Audit Trail's role filter
# consumes this lookup, and the payload is names-only (role_id/role_name)
# — no permissions or configuration beyond active role labels.
@require_any_perms(
    AllPermissions.EMPLOYEES.CREATE,
    AllPermissions.EMPLOYEES.READ_ALL,
    AllPermissions.EMPLOYEES.READ_HANDLERS,
    AllPermissions.EMPLOYEES.ASSIGN_ROLE,
    AllPermissions.AUDITS.READ_SYSTEM_LOGS,
    AllPermissions.AUDITS.READ_REPORT_LOGS,
)
def lookup_roles_view(request: Request) -> Response:
    exclude_citizen = request.query_params.get(
        "exclude_citizen", ""
    ).lower() in {"true", "1"}

    unscoped_reader = any(
        AuthorizationService.has_perm(request.user, permission)
        for permission in (
            AllPermissions.EMPLOYEES.CREATE,
            AllPermissions.EMPLOYEES.READ_ALL,
            AllPermissions.EMPLOYEES.ASSIGN_ROLE,
            AllPermissions.AUDITS.READ_SYSTEM_LOGS,
            AllPermissions.AUDITS.READ_REPORT_LOGS,
        )
    )
    handler_only = (
        not unscoped_reader
        and AuthorizationService.has_perm(
            request.user, AllPermissions.EMPLOYEES.READ_HANDLERS
        )
    )

    result = RoleService.list_roles_for_lookup(
        exclude_citizen=exclude_citizen,
        handler_only=handler_only,
    )

    return DomainResultResponse(result).respond(
        serializer_class=LookupRolesResponseSerializer,
        success_status_code=status.HTTP_200_OK,
        serializer_is_many=True,
    )

@api_view(["GET"])
@require_any_perms(
    AllPermissions.ROLES.CREATE,
    AllPermissions.ROLES.UPDATE_ANY
)
def lookup_permissions_view(request: Request) -> Response:
    result = RoleService.list_permissions_grouped_by_module()

    return DomainResultResponse(result).respond(
        success_status_code=status.HTTP_200_OK,
    )
