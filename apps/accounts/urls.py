from django.urls import path

from .views.auth_view import LoginView, RefreshView, LogoutView, CurrentUserView
from .views.register_view import RegistrationView, VerifyRegistrationView, ResendRegisterVerificationCodeView
from .views.forgot_password_view import (
ForgotPasswordView,
VerifyForgotPasswordView,
ResendForgotPasswordVerificationCodeView,
ResetPasswordView
)
from .views.profile_view import (
    ProfileView,
    change_password,
    deactivate_account_view,
    profile_image_signature_view,
    request_email_change_view,
    verify_email_change_view,
    resend_email_change_view,
    update_report_availability_view,
)
from .views.citizen_view import CitizenListView, CitizenDetailView
from .views.employee_view import EmployeeListView, EmployeeDetailView, EmployeeHandlersListView
from .views.lookup_view import lookup_roles_view, lookup_permissions_view
from .views.role_view import RoleListView, RoleDetailView, duplicate_role_view, deactivate_role_view
from .views.moderation_view import (
    WarnCitizenView,
    BanCitizenView,
    UnbanCitizenView,
    MyWarningsView,
    MyModerationSummaryView,
    CitizenWarningsView,
)

urlpatterns = [
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/refresh/", RefreshView.as_view(), name="refresh"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/user/", CurrentUserView.as_view(), name="current_user"),

    path("register/", RegistrationView.as_view(), name="register"),
    path("register/verify/", VerifyRegistrationView.as_view(), name="register_verify" ),
    path("register/resend/", ResendRegisterVerificationCodeView.as_view(), name="resend_register_code" ),

    path("forgot-password/", ForgotPasswordView.as_view(), name="forgot_password"),
    path("forgot-password/verify/", VerifyForgotPasswordView.as_view(), name="forgot_password_verify"),
    path("forgot-password/resend/", ResendForgotPasswordVerificationCodeView.as_view(), name="resend_forgot_password_code"),
    path("forgot-password/reset/", ResetPasswordView.as_view(), name="reset_password"),

    path("profile/", ProfileView.as_view(), name="profile"),
    path("profile/change-password/", change_password, name="change_password"),
    path("profile/deactivate/", deactivate_account_view, name="deactivate_account"),
    path("profile/availability/", update_report_availability_view, name="report_availability"),
    path("profile/image-signature/", profile_image_signature_view, name="profile_image_signature"),
    path("profile/email-change/request/", request_email_change_view, name="email_change_request"),
    path("profile/email-change/verify/", verify_email_change_view, name="email_change_verify"),
    path("profile/email-change/resend/", resend_email_change_view, name="email_change_resend"),
    path("profile/warnings/", MyWarningsView.as_view(), name="my_warnings"),
    path("profile/moderation/", MyModerationSummaryView.as_view(), name="my_moderation_summary"),

    path("citizens/", CitizenListView.as_view(), name="citizen_list"),
    path("citizens/<str:user_number>/warnings/", CitizenWarningsView.as_view(), name="citizen_warnings"),
    path("citizens/<str:user_number>/warn/", WarnCitizenView.as_view(), name="warn_citizen"),
    path("citizens/<str:user_number>/ban/", BanCitizenView.as_view(), name="ban_citizen"),
    path("citizens/<str:user_number>/unban/", UnbanCitizenView.as_view(), name="unban_citizen"),
    path("citizens/<str:user_number>/", CitizenDetailView.as_view(), name="citizen_detail"),

    path("employees/", EmployeeListView.as_view(), name="employee_list"),
    path("employees/handlers/", EmployeeHandlersListView.as_view(), name="employee_handlers"),
    path("employees/<str:user_number>/", EmployeeDetailView.as_view(), name="employee_detail"),

    path("lookup/roles/", lookup_roles_view, name="lookup_roles"),
    path("lookup/permissions/", lookup_permissions_view, name="lookup_permissions"),

    path("roles/", RoleListView.as_view(), name="role_list"),
    path("roles/duplicate/<int:role_id>/", duplicate_role_view, name="duplicate_role"),
    path("roles/deactivate/<int:role_id>/", deactivate_role_view, name='deactivate_role'),
    path("roles/<int:role_id>/", RoleDetailView.as_view(), name="role_detail"),
]