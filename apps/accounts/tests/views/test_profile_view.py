import pytest
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.tests.factories import RoleFactory, UserFactory, TEST_PASSWORD
from external.storage import StorageService, UploadIntent


PROFILE_URL = '/accounts/profile/'
CHANGE_PASSWORD_URL = '/accounts/profile/change-password/'
DEACTIVATE_URL = '/accounts/profile/deactivate/'
AVAILABILITY_URL = '/accounts/profile/availability/'
IMAGE_SIGNATURE_URL = '/accounts/profile/image-signature/'


def _valid_profile_payload(user, **overrides):
    base_url = StorageService.get_expected_response_base_url()
    payload = {
        'last_name': 'Dela Cruz',
        'first_name': 'Juan',
        'middle_name': 'Santos',
        'contact_number': '09171234567',
        'is_notified': False,
        'profile_picture': f'{base_url}{UploadIntent.USER_PROFILES.value}/abc123_pfp.jpg',
        'gender': 'M',
        'birth_date': '1995-01-01',
        'street_address': '123 Rizal St',
        'region_code': '1300000000',
        'province_code': '1339000000',
        'city_code': '1339000000',
        'barangay_code': '1339010000',
    }
    payload.update(overrides)
    return payload


@pytest.mark.django_db
class TestProfileView:
    def test_get_profile_returns_own_data(self, api_client, citizen_role):
        user = UserFactory(role=citizen_role)
        api_client.force_authenticate(user=user)

        response = api_client.get(PROFILE_URL)

        assert response.status_code == 200
        data = response.json()
        assert data['email'] == user.email
        assert data['first_name'] == user.first_name
        assert data['is_notified'] is True

    def test_unauthenticated_get_returns_401(self, api_client):
        response = api_client.get(PROFILE_URL)

        assert response.status_code == 401

    def test_patch_updates_profile(self, api_client, citizen_role):
        user = UserFactory(role=citizen_role)
        original_email = user.email
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            PROFILE_URL,
            _valid_profile_payload(user, first_name='Updated'),
            format='json',
        )

        assert response.status_code == 200
        user.refresh_from_db()
        assert user.first_name == 'Updated'
        assert user.email == original_email  # email unchanged
        assert user.contact_number == '09171234567'
        assert user.is_notified is False

    def test_patch_with_email_returns_400(self, api_client, citizen_role):
        user = UserFactory(role=citizen_role)
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            PROFILE_URL,
            _valid_profile_payload(user, email='changed@email.com'),
            format='json',
        )

        assert response.status_code == 400
        assert 'email' in response.json()

    def test_patch_with_own_email_returns_400(self, api_client, citizen_role):
        user = UserFactory(role=citizen_role)
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            PROFILE_URL,
            _valid_profile_payload(user, email=user.email),
            format='json',
        )

        assert response.status_code == 400
        assert 'email' in response.json()

    def test_patch_invalid_profile_picture_url_returns_400(self, api_client, citizen_role):
        user = UserFactory(role=citizen_role)
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            PROFILE_URL,
            _valid_profile_payload(user, profile_picture='https://example.com/evil.jpg'),
            format='json',
        )

        assert response.status_code == 400
        assert 'profile_picture' in response.json()

    def test_patch_invalid_psgc_code_returns_400(self, api_client, citizen_role):
        user = UserFactory(role=citizen_role)
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            PROFILE_URL,
            _valid_profile_payload(user, city_code='123'),
            format='json',
        )

        assert response.status_code == 400
        assert 'city_code' in response.json()

    def test_patch_invalid_gender_returns_400(self, api_client, citizen_role):
        user = UserFactory(role=citizen_role)
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            PROFILE_URL,
            _valid_profile_payload(user, gender='X'),
            format='json',
        )

        assert response.status_code == 400
        assert 'gender' in response.json()

    def test_get_profile_includes_created_at(self, api_client, citizen_role):
        user = UserFactory(role=citizen_role)
        api_client.force_authenticate(user=user)

        response = api_client.get(PROFILE_URL)

        assert response.status_code == 200
        data = response.json()
        assert data['created_at'][:10] == timezone.localtime(user.created_at).date().isoformat()

    def test_patch_address_fields_are_optional(self, api_client, citizen_role):
        user = UserFactory(
            role=citizen_role,
            street_address='123 Rizal St',
            region_code='1300000000',
            province_code='1339000000',
            city_code='1339000000',
            barangay_code='1339010000',
        )
        api_client.force_authenticate(user=user)

        response = api_client.patch(PROFILE_URL, {'first_name': 'Updated'}, format='json')

        assert response.status_code == 200
        user.refresh_from_db()
        assert user.first_name == 'Updated'
        assert user.street_address == '123 Rizal St'
        assert user.region_code == '1300000000'

    def test_patch_blank_address_values_clear_fields(self, api_client, citizen_role):
        user = UserFactory(
            role=citizen_role,
            street_address='123 Rizal St',
            region_code='1300000000',
            province_code='1339000000',
            city_code='1339000000',
            barangay_code='1339010000',
        )
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            PROFILE_URL,
            {
                'street_address': '',
                'region_code': '',
                'province_code': '',
                'city_code': '',
                'barangay_code': '',
            },
            format='json',
        )

        assert response.status_code == 200
        user.refresh_from_db()
        assert user.street_address is None
        assert user.region_code is None
        assert user.province_code is None
        assert user.city_code is None
        assert user.barangay_code is None

    def test_patch_null_address_values_clear_fields(self, api_client, citizen_role):
        user = UserFactory(
            role=citizen_role,
            street_address='123 Rizal St',
            region_code='1300000000',
        )
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            PROFILE_URL,
            {'street_address': None, 'region_code': None},
            format='json',
        )

        assert response.status_code == 200
        user.refresh_from_db()
        assert user.street_address is None
        assert user.region_code is None

    def test_patch_street_address_only_leaves_codes_untouched(self, api_client, citizen_role):
        user = UserFactory(
            role=citizen_role,
            street_address='123 Rizal St',
            region_code='1300000000',
            province_code='1339000000',
            city_code='1339000000',
            barangay_code='1339010000',
        )
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            PROFILE_URL,
            {'street_address': '456 Bonifacio Ave'},
            format='json',
        )

        assert response.status_code == 200
        user.refresh_from_db()
        assert user.street_address == '456 Bonifacio Ave'
        assert user.region_code == '1300000000'
        assert user.barangay_code == '1339010000'

    def test_patch_invalid_region_psgc_code_returns_400(self, api_client, citizen_role):
        user = UserFactory(role=citizen_role)
        api_client.force_authenticate(user=user)

        response = api_client.patch(PROFILE_URL, {'region_code': 'abc'}, format='json')

        assert response.status_code == 400
        assert 'region_code' in response.json()

    def test_staff_patch_blank_or_null_required_fields_returns_400(
        self, api_client, report_officer_role
    ):
        user = UserFactory(role=report_officer_role, is_staff=True)
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            PROFILE_URL,
            {
                'contact_number': '',
                'street_address': None,
                'region_code': '',
                'province_code': None,
                'city_code': '',
                'barangay_code': None,
            },
            format='json',
        )

        assert response.status_code == 400
        data = response.json()
        for field in (
            'contact_number',
            'street_address',
            'region_code',
            'province_code',
            'city_code',
            'barangay_code',
        ):
            assert field in data

    def test_staff_patch_without_optional_fields_succeeds(
        self, api_client, report_officer_role
    ):
        user = UserFactory(role=report_officer_role, is_staff=True)
        api_client.force_authenticate(user=user)

        response = api_client.patch(PROFILE_URL, {'first_name': 'Updated'}, format='json')

        assert response.status_code == 200
        user.refresh_from_db()
        assert user.first_name == 'Updated'

    def test_staff_middle_name_can_be_blank_or_null(
        self, api_client, report_officer_role
    ):
        user = UserFactory(
            role=report_officer_role, is_staff=True, middle_name='Santos'
        )
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            PROFILE_URL, {'middle_name': None}, format='json'
        )

        assert response.status_code == 200
        user.refresh_from_db()
        assert user.middle_name is None


@pytest.mark.django_db
class TestChangePasswordView:
    def test_correct_current_password_succeeds(self, api_client, citizen_role, mocker):
        revoke_mock = mocker.patch(
            'apps.accounts.services.user_service.AuthService.revoke_other_refresh_tokens',
        )
        user = UserFactory(role=citizen_role)
        refresh_token = RefreshToken.for_user(user)
        api_client.cookies['refresh'] = str(refresh_token)
        api_client.force_authenticate(user=user)

        response = api_client.post(
            CHANGE_PASSWORD_URL,
            {'current_password': TEST_PASSWORD, 'new_password': 'NewPassword123!'},
            format='json',
        )

        assert response.status_code == 200
        user.refresh_from_db()
        assert user.check_password('NewPassword123!')
        revoke_mock.assert_called_once()

    def test_wrong_current_password_returns_400(self, api_client, citizen_role):
        user = UserFactory(role=citizen_role)
        api_client.force_authenticate(user=user)

        response = api_client.post(
            CHANGE_PASSWORD_URL,
            {'current_password': 'WrongPassword1', 'new_password': 'NewPassword123!'},
            format='json',
        )

        assert response.status_code == 400
        assert response.json()['error_code'] == 'INCORRECT_ACCOUNT_CREDENTIALS'
        user.refresh_from_db()
        assert user.check_password(TEST_PASSWORD)

    def test_same_new_password_returns_400(self, api_client, citizen_role):
        user = UserFactory(role=citizen_role)
        user.set_password('Passw0rd!')
        user.save(update_fields=['password'])
        api_client.force_authenticate(user=user)

        response = api_client.post(
            CHANGE_PASSWORD_URL,
            {'current_password': 'Passw0rd!', 'new_password': 'Passw0rd!'},
            format='json',
        )

        assert response.status_code == 400
        assert 'new_password' in response.json()

    def test_weak_new_password_returns_400(self, api_client, citizen_role):
        user = UserFactory(role=citizen_role)
        api_client.force_authenticate(user=user)

        response = api_client.post(
            CHANGE_PASSWORD_URL,
            {'current_password': TEST_PASSWORD, 'new_password': 'password'},
            format='json',
        )

        assert response.status_code == 400
        assert 'new_password' in response.json()

    def test_permission_denied_without_update_own(self, api_client):
        no_perm_role = RoleFactory()
        user = UserFactory(role=no_perm_role)
        api_client.force_authenticate(user=user)

        response = api_client.post(
            CHANGE_PASSWORD_URL,
            {'current_password': TEST_PASSWORD, 'new_password': 'NewPassword123'},
            format='json',
        )

        assert response.status_code == 403


@pytest.mark.django_db
class TestDeactivateAccountView:
    def test_deactivates_own_account(self, api_client, citizen_role):
        user = UserFactory(role=citizen_role)
        api_client.force_authenticate(user=user)

        response = api_client.post(DEACTIVATE_URL)

        assert response.status_code == 200
        user.refresh_from_db()
        assert user.is_active is False

    def test_permission_denied_without_deactivate_own(self, api_client):
        no_perm_role = RoleFactory()
        user = UserFactory(role=no_perm_role)
        api_client.force_authenticate(user=user)

        response = api_client.post(DEACTIVATE_URL)

        assert response.status_code == 403


@pytest.mark.django_db
class TestReportAvailabilityView:
    def test_officer_can_go_offline(self, api_client, report_officer_role):
        officer = UserFactory(role=report_officer_role, is_staff=True)
        api_client.force_authenticate(user=officer)

        response = api_client.patch(
            AVAILABILITY_URL, {'is_available': False}, format='json'
        )

        assert response.status_code == 200
        assert response.json()['is_available'] is False
        officer.refresh_from_db()
        assert officer.is_available is False

    def test_officer_can_go_back_online(self, api_client, report_officer_role):
        officer = UserFactory(
            role=report_officer_role, is_staff=True, is_available=False
        )
        api_client.force_authenticate(user=officer)

        response = api_client.patch(
            AVAILABILITY_URL, {'is_available': True}, format='json'
        )

        assert response.status_code == 200
        assert response.json()['is_available'] is True
        officer.refresh_from_db()
        assert officer.is_available is True

    def test_citizen_cannot_toggle_availability(self, api_client, citizen_role):
        citizen = UserFactory(role=citizen_role)
        api_client.force_authenticate(user=citizen)

        response = api_client.patch(
            AVAILABILITY_URL, {'is_available': False}, format='json'
        )

        assert response.status_code == 403
        citizen.refresh_from_db()
        assert citizen.is_available is True

    def test_requires_the_flag_in_the_payload(self, api_client, report_officer_role):
        officer = UserFactory(role=report_officer_role, is_staff=True)
        api_client.force_authenticate(user=officer)

        response = api_client.patch(AVAILABILITY_URL, {}, format='json')

        assert response.status_code == 400


@pytest.mark.django_db
class TestProfileImageSignatureView:
    def test_returns_upload_signature(self, api_client, citizen_role, mocker):
        credentials = {
            'api_key': 'test-key',
            'upload_url': 'https://api.cloudinary.com/v1_1/demo/image/upload',
            'upload_preset': 'user_profile_picture',
            'asset_folder': UploadIntent.USER_PROFILES.value,
            'use_asset_folder_as_public_id_prefix': True,
            'timestamp': 1234567890,
            'image_signatures': [
                {'public_id': 'abc_pfp', 'signature': 'sig123'},
            ],
        }
        mocker.patch(
            'apps.accounts.services.user_service.StorageService.get_upload_credentials',
            return_value=credentials,
        )
        user = UserFactory(role=citizen_role)
        api_client.force_authenticate(user=user)

        response = api_client.get(IMAGE_SIGNATURE_URL)

        assert response.status_code == 200
        data = response.json()
        assert data['api_key'] == 'test-key'
        assert data['public_id'] == 'abc_pfp'
        assert data['signature'] == 'sig123'
        assert data['asset_folder'] == UploadIntent.USER_PROFILES.value

    def test_permission_denied_without_update_own(self, api_client):
        no_perm_role = RoleFactory()
        user = UserFactory(role=no_perm_role)
        api_client.force_authenticate(user=user)

        response = api_client.get(IMAGE_SIGNATURE_URL)

        assert response.status_code == 403
