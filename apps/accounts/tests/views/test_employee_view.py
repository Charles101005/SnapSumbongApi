import pytest

from apps.accounts.models import Permissions, Users
from apps.accounts.tests.factories import RoleFactory, UserFactory
from shared.authorization import AllPermissions
from external.storage import StorageService, UploadIntent


def _role_with_permissions(*permission_names):
    permissions = Permissions.objects.filter(permission_name__in=permission_names)
    return RoleFactory(permissions=list(permissions))


EMPLOYEES_URL = '/accounts/employees/'


def _valid_employee_payload(role_id, **overrides):
    payload = {
        'email': 'newstaff@email.com',
        'role_id': role_id,
        'last_name': 'Santos',
        'first_name': 'Maria',
        'middle_name': 'Cruz',
        'contact_number': '09171234567',
        'birth_date': '1990-01-01',
        'gender': 'F',
        'street_address': '123 Rizal St',
        'region_code': '1300000000',
        'province_code': '1339000000',
        'city_code': '1339000000',
        'barangay_code': '1339010000',
    }
    payload.update(overrides)
    return payload


@pytest.mark.django_db
class TestEmployeeListView:
    def test_admin_can_list_employees(self, api_client, system_admin_role, report_officer_role):
        admin = UserFactory(role=system_admin_role, is_staff=True)
        staff = UserFactory(role=report_officer_role, is_staff=True)
        api_client.force_authenticate(user=admin)

        response = api_client.get(EMPLOYEES_URL)

        assert response.status_code == 200
        data = response.json()
        # the requesting admin is itself staff, so both appear in the list
        assert data['count'] == 2
        rows = {row['user_number']: row for row in data['results']}
        assert rows[staff.user_number]['role'] == report_officer_role.role_name
        assert rows[admin.user_number]['role'] == system_admin_role.role_name

    def test_list_excludes_citizens(self, api_client, system_admin_role, citizen_role):
        admin = UserFactory(role=system_admin_role, is_staff=True)
        citizen = UserFactory(role=citizen_role, is_staff=False)
        api_client.force_authenticate(user=admin)

        response = api_client.get(EMPLOYEES_URL)

        data = response.json()
        assert data['count'] == 1
        assert data['results'][0]['user_number'] == admin.user_number
        assert citizen.user_number not in [row['user_number'] for row in data['results']]

    def test_role_id_filter_applies_for_employees(
            self,
            api_client,
            system_admin_role,
            report_officer_role,
            supervisor_role,
    ):
        admin = UserFactory(role=system_admin_role, is_staff=True)
        UserFactory(role=report_officer_role, is_staff=True)
        supervisor = UserFactory(role=supervisor_role, is_staff=True)
        api_client.force_authenticate(user=admin)

        response = api_client.get(EMPLOYEES_URL, {'role_id': supervisor_role.role_id})

        data = response.json()
        assert data['count'] == 1
        assert data['results'][0]['user_number'] == supervisor.user_number

    def test_permission_denied_without_read_all(self, api_client, report_officer_role):
        user = UserFactory(role=report_officer_role)
        api_client.force_authenticate(user=user)

        response = api_client.get(EMPLOYEES_URL)

        assert response.status_code == 403

    def test_unauthenticated_returns_401(self, api_client):
        response = api_client.get(EMPLOYEES_URL)

        assert response.status_code == 401


@pytest.mark.django_db
class TestEmployeeListPost:
    def test_admin_can_create_employee(self, api_client, system_admin_role, report_officer_role):
        admin = UserFactory(role=system_admin_role, is_staff=True)
        api_client.force_authenticate(user=admin)

        response = api_client.post(
            EMPLOYEES_URL,
            _valid_employee_payload(report_officer_role.role_id),
            format='json',
        )

        assert response.status_code == 201
        data = response.json()
        assert data['email'] == 'newstaff@email.com'
        assert data['role'] == report_officer_role.role_name
        assert data['full_name'] == 'Santos, Maria C.'

    def test_created_employee_is_staff_and_must_change_password(
            self,
            api_client,
            system_admin_role,
            report_officer_role,
    ):
        admin = UserFactory(role=system_admin_role, is_staff=True)
        api_client.force_authenticate(user=admin)

        api_client.post(
            EMPLOYEES_URL,
            _valid_employee_payload(report_officer_role.role_id),
            format='json',
        )

        created = Users.objects.get(email='newstaff@email.com')
        assert created.is_staff is True
        assert created.must_change_password is True
        assert created.has_usable_password()

    def test_duplicate_email_returns_400(self, api_client, system_admin_role, report_officer_role):
        admin = UserFactory(role=system_admin_role, is_staff=True)
        UserFactory(email='newstaff@email.com')
        api_client.force_authenticate(user=admin)

        response = api_client.post(
            EMPLOYEES_URL,
            _valid_employee_payload(report_officer_role.role_id),
            format='json',
        )

        assert response.status_code == 400
        assert 'email' in response.json()

    def test_invalid_psgc_code_returns_400(self, api_client, system_admin_role, report_officer_role):
        admin = UserFactory(role=system_admin_role, is_staff=True)
        api_client.force_authenticate(user=admin)

        response = api_client.post(
            EMPLOYEES_URL,
            _valid_employee_payload(report_officer_role.role_id, city_code='123'),
            format='json',
        )

        assert response.status_code == 400
        assert 'city_code' in response.json()

    def test_invalid_gender_returns_400(self, api_client, system_admin_role, report_officer_role):
        admin = UserFactory(role=system_admin_role, is_staff=True)
        api_client.force_authenticate(user=admin)

        response = api_client.post(
            EMPLOYEES_URL,
            _valid_employee_payload(report_officer_role.role_id, gender='X'),
            format='json',
        )

        assert response.status_code == 400
        assert 'gender' in response.json()

    def test_permission_denied_without_create(self, api_client, report_officer_role):
        user = UserFactory(role=report_officer_role)
        api_client.force_authenticate(user=user)

        response = api_client.post(
            EMPLOYEES_URL,
            _valid_employee_payload(report_officer_role.role_id),
            format='json',
        )

        assert response.status_code == 403


@pytest.mark.django_db
class TestEmployeeDetailView:
    def test_admin_can_read_employee_detail(
            self,
            api_client,
            system_admin_role,
            report_officer_role,
    ):
        admin = UserFactory(role=system_admin_role, is_staff=True)
        staff = UserFactory(role=report_officer_role, is_staff=True)
        api_client.force_authenticate(user=admin)

        response = api_client.get(f'{EMPLOYEES_URL}{staff.user_number}/')

        assert response.status_code == 200
        data = response.json()
        assert data['user_number'] == staff.user_number
        assert data['role'] == report_officer_role.role_name

    def test_citizen_user_number_returns_404(self, api_client, system_admin_role, citizen_role):
        admin = UserFactory(role=system_admin_role, is_staff=True)
        citizen = UserFactory(role=citizen_role, is_staff=False)
        api_client.force_authenticate(user=admin)

        response = api_client.get(f'{EMPLOYEES_URL}{citizen.user_number}/')

        assert response.status_code == 404

    def test_unknown_user_number_returns_404(self, api_client, system_admin_role):
        admin = UserFactory(role=system_admin_role, is_staff=True)
        api_client.force_authenticate(user=admin)

        response = api_client.get(f'{EMPLOYEES_URL}USER-00000000-AAAAAA/')

        assert response.status_code == 404

    def test_permission_denied_without_read_all(self, api_client, report_officer_role):
        user = UserFactory(role=report_officer_role)
        api_client.force_authenticate(user=user)

        response = api_client.get(f'{EMPLOYEES_URL}USER-00000000-AAAAAA/')

        assert response.status_code == 403


@pytest.mark.django_db
class TestEmployeeDetailPatch:
    def test_admin_can_update_employee_fields(
            self,
            api_client,
            system_admin_role,
            report_officer_role,
            mocker,
    ):
        mocker.patch('shared.authorization.service.AuthorizationService.require_perm')
        admin = UserFactory(role=system_admin_role, is_staff=True)
        staff = UserFactory(role=report_officer_role, is_staff=True)
        api_client.force_authenticate(user=admin)

        response = api_client.patch(
            f'{EMPLOYEES_URL}{staff.user_number}/',
            {'first_name': 'Updated', 'contact_number': '09999999999'},
            format='json',
        )

        assert response.status_code == 200
        staff.refresh_from_db()
        assert staff.first_name == 'Updated'
        assert staff.contact_number == '09999999999'

    def test_admin_can_update_profile_picture_and_street_address(
            self,
            api_client,
            system_admin_role,
            report_officer_role,
            mocker,
    ):
        mocker.patch('shared.authorization.service.AuthorizationService.require_perm')
        admin = UserFactory(role=system_admin_role, is_staff=True)
        staff = UserFactory(role=report_officer_role, is_staff=True)
        api_client.force_authenticate(user=admin)
        base_url = StorageService.get_expected_response_base_url()

        response = api_client.patch(
            f'{EMPLOYEES_URL}{staff.user_number}/',
            {
                'profile_picture': (
                    f'{base_url}{UploadIntent.USER_PROFILES.value}/new_pfp.jpg'
                ),
                'street_address': '456 Bonifacio Ave',
            },
            format='json',
        )

        assert response.status_code == 200
        staff.refresh_from_db()
        assert staff.profile_picture == (
            f'{base_url}{UploadIntent.USER_PROFILES.value}/new_pfp.jpg'
        )
        assert staff.street_address == '456 Bonifacio Ave'

    def test_admin_can_change_role(
            self,
            api_client,
            system_admin_role,
            report_officer_role,
            supervisor_role,
            mocker,
    ):
        mocker.patch('shared.authorization.service.AuthorizationService.require_perm')
        admin = UserFactory(role=system_admin_role, is_staff=True)
        staff = UserFactory(role=report_officer_role, is_staff=True)
        api_client.force_authenticate(user=admin)

        response = api_client.patch(
            f'{EMPLOYEES_URL}{staff.user_number}/',
            {'role_id': supervisor_role.role_id},
            format='json',
        )

        assert response.status_code == 200
        staff.refresh_from_db()
        assert staff.role_id == supervisor_role.role_id

    def test_change_to_unknown_role_returns_400(
            self,
            api_client,
            system_admin_role,
            report_officer_role,
            mocker,
    ):
        mocker.patch('shared.authorization.service.AuthorizationService.require_perm')
        admin = UserFactory(role=system_admin_role, is_staff=True)
        staff = UserFactory(role=report_officer_role, is_staff=True)
        api_client.force_authenticate(user=admin)

        response = api_client.patch(
            f'{EMPLOYEES_URL}{staff.user_number}/',
            {'role_id': 999999},
            format='json',
        )

        assert response.status_code == 400
        assert response.json()['error_code'] == 'ROLE_NOT_FOUND'

    def test_admin_can_deactivate_employee(
            self,
            api_client,
            system_admin_role,
            report_officer_role,
            mocker,
    ):
        mocker.patch('shared.authorization.service.AuthorizationService.require_perm')
        admin = UserFactory(role=system_admin_role, is_staff=True)
        staff = UserFactory(role=report_officer_role, is_staff=True)
        api_client.force_authenticate(user=admin)

        response = api_client.patch(
            f'{EMPLOYEES_URL}{staff.user_number}/',
            {'is_active': False},
            format='json',
        )

        assert response.status_code == 200
        staff.refresh_from_db()
        assert staff.is_active is False

    def test_self_update_returns_409(self, api_client, system_admin_role, mocker):
        mocker.patch('shared.authorization.service.AuthorizationService.require_perm')
        admin = UserFactory(role=system_admin_role, is_staff=True)
        api_client.force_authenticate(user=admin)

        response = api_client.patch(
            f'{EMPLOYEES_URL}{admin.user_number}/',
            {'is_active': False},
            format='json',
        )

        assert response.status_code == 409
        assert response.json()['error_code'] == 'SELF_UPDATE_DENIED'

    def test_permission_denied_without_any_employee_patch_perm(
            self,
            api_client,
            report_officer_role,
    ):
        user = UserFactory(role=report_officer_role)
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            f'{EMPLOYEES_URL}USER-00000000-AAAAAA/',
            {'first_name': 'Updated'},
            format='json',
        )

        assert response.status_code == 403


@pytest.mark.django_db
class TestEmployeeHandlerScopedRead:
    def test_handler_only_reader_sees_only_active_handlers(
            self,
            api_client,
            seeded_rbac,
            report_officer_role,
            supervisor_role,
            system_admin_role,
    ):
        viewer_role = _role_with_permissions(
            AllPermissions.EMPLOYEES.READ_HANDLERS.name
        )
        viewer = UserFactory(role=viewer_role, is_staff=True)
        online_officer = UserFactory(role=report_officer_role, is_staff=True)
        offline_officer = UserFactory(
            role=report_officer_role, is_staff=True, is_available=False
        )
        inactive_officer = UserFactory(
            role=report_officer_role, is_staff=True, is_active=False
        )
        supervisor = UserFactory(role=supervisor_role, is_staff=True)
        admin = UserFactory(role=system_admin_role, is_staff=True)
        api_client.force_authenticate(user=viewer)

        response = api_client.get(EMPLOYEES_URL)

        assert response.status_code == 200
        user_numbers = [row['user_number'] for row in response.json()['results']]
        assert online_officer.user_number in user_numbers
        assert offline_officer.user_number in user_numbers
        assert inactive_officer.user_number not in user_numbers
        assert supervisor.user_number not in user_numbers
        assert admin.user_number not in user_numbers
        assert viewer.user_number not in user_numbers

    def test_handler_only_reader_can_read_handler_detail(
            self, api_client, seeded_rbac, report_officer_role
    ):
        viewer_role = _role_with_permissions(
            AllPermissions.EMPLOYEES.READ_HANDLERS.name
        )
        viewer = UserFactory(role=viewer_role, is_staff=True)
        officer = UserFactory(role=report_officer_role, is_staff=True)
        api_client.force_authenticate(user=viewer)

        response = api_client.get(f'{EMPLOYEES_URL}{officer.user_number}/')

        assert response.status_code == 200
        data = response.json()
        assert data['user_number'] == officer.user_number
        assert data['is_report_handler'] is True

    def test_handler_only_reader_cannot_read_non_handler_detail(
            self, api_client, seeded_rbac, supervisor_role
    ):
        viewer_role = _role_with_permissions(
            AllPermissions.EMPLOYEES.READ_HANDLERS.name
        )
        viewer = UserFactory(role=viewer_role, is_staff=True)
        supervisor = UserFactory(role=supervisor_role, is_staff=True)
        api_client.force_authenticate(user=viewer)

        response = api_client.get(f'{EMPLOYEES_URL}{supervisor.user_number}/')

        assert response.status_code == 404

    def test_is_available_filter_returns_offline_handlers(
            self,
            api_client,
            system_admin_role,
            report_officer_role,
    ):
        admin = UserFactory(role=system_admin_role, is_staff=True)
        online = UserFactory(role=report_officer_role, is_staff=True)
        offline = UserFactory(
            role=report_officer_role, is_staff=True, is_available=False
        )
        api_client.force_authenticate(user=admin)

        response = api_client.get(EMPLOYEES_URL, {'is_available': 'false'})

        assert response.status_code == 200
        user_numbers = [row['user_number'] for row in response.json()['results']]
        assert offline.user_number in user_numbers
        assert online.user_number not in user_numbers


@pytest.mark.django_db
class TestEmployeeAvailabilityPatch:
    def test_update_availability_permission_can_toggle_presence(
            self,
            api_client,
            seeded_rbac,
            report_officer_role,
            system_admin_role,
    ):
        actor_role = _role_with_permissions(
            AllPermissions.EMPLOYEES.UPDATE_AVAILABILITY.name
        )
        actor = UserFactory(role=actor_role, is_staff=True)
        officer = UserFactory(role=report_officer_role, is_staff=True)
        api_client.force_authenticate(user=actor)

        response = api_client.patch(
            f'{EMPLOYEES_URL}{officer.user_number}/',
            {'is_available': False},
            format='json',
        )

        assert response.status_code == 200
        officer.refresh_from_db()
        assert officer.is_available is False

    def test_update_availability_permission_cannot_edit_profile(
            self,
            api_client,
            seeded_rbac,
            report_officer_role,
    ):
        actor_role = _role_with_permissions(
            AllPermissions.EMPLOYEES.UPDATE_AVAILABILITY.name
        )
        actor = UserFactory(role=actor_role, is_staff=True)
        officer = UserFactory(role=report_officer_role, is_staff=True)
        api_client.force_authenticate(user=actor)

        response = api_client.patch(
            f'{EMPLOYEES_URL}{officer.user_number}/',
            {'first_name': 'Updated'},
            format='json',
        )

        assert response.status_code == 403
        officer.refresh_from_db()
        assert officer.first_name != 'Updated'

    def test_cannot_toggle_availability_for_non_handler(
            self,
            api_client,
            system_admin_role,
            supervisor_role,
    ):
        admin = UserFactory(role=system_admin_role, is_staff=True)
        supervisor = UserFactory(role=supervisor_role, is_staff=True)
        api_client.force_authenticate(user=admin)

        response = api_client.patch(
            f'{EMPLOYEES_URL}{supervisor.user_number}/',
            {'is_available': False},
            format='json',
        )

        assert response.status_code == 409
        assert response.json()['error_code'] == 'EMPLOYEE_NOT_REPORT_HANDLER'

    def test_inactive_handler_cannot_be_marked_online(
            self,
            api_client,
            seeded_rbac,
            report_officer_role,
    ):
        actor_role = _role_with_permissions(
            AllPermissions.EMPLOYEES.UPDATE_AVAILABILITY.name
        )
        actor = UserFactory(role=actor_role, is_staff=True)
        officer = UserFactory(
            role=report_officer_role,
            is_staff=True,
            is_active=False,
            is_available=False,
        )
        api_client.force_authenticate(user=actor)

        response = api_client.patch(
            f'{EMPLOYEES_URL}{officer.user_number}/',
            {'is_available': True},
            format='json',
        )

        assert response.status_code == 409
        assert response.json()['error_code'] == 'EMPLOYEE_INACTIVE'
        officer.refresh_from_db()
        assert officer.is_available is False
