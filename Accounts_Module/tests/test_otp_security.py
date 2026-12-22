from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from Accounts_Module.backends import EmailOrUsernameBackend
from Accounts_Module.models import PasswordResetToken, UserVerification

User = get_user_model()


class OTPTestBase(TestCase):
    def setUp(self):
        cache.clear()

    def _make_inactive_user(self, email='new@example.com', password='StrongPass123!'):
        user = User.objects.create_user(username=email, email=email, password=password)
        user.is_active = False
        user.save(update_fields=['is_active'])
        verification = UserVerification.objects.create(user=user)
        return user, verification

    def _make_reset_token(self, email='reset@example.com', password='OldStrongPass1!'):
        user = User.objects.create_user(username=email, email=email, password=password)
        token = PasswordResetToken.objects.create(user=user)
        return user, token


class EmailVerificationOTPTests(OTPTestBase):
    def test_correct_code_activates_user_and_logs_in(self):
        user, verification = self._make_inactive_user()
        session = self.client.session
        session['verify_email'] = user.email
        session.save()

        response = self.client.post(reverse('accounts:verify_email'), {'code': verification.code})

        self.assertRedirects(response, reverse('index'))
        user.refresh_from_db()
        verification.refresh_from_db()
        self.assertTrue(user.is_active)
        self.assertTrue(verification.is_verified)
        self.assertEqual(int(self.client.session['_auth_user_id']), user.id)

    @override_settings(OTP_MAX_ATTEMPTS=3)
    def test_repeated_wrong_codes_invalidate_the_code(self):
        user, verification = self._make_inactive_user()
        session = self.client.session
        session['verify_email'] = user.email
        session.save()
        url = reverse('accounts:verify_email')

        for _ in range(3):
            response = self.client.post(url, {'code': '000000'})
            self.assertEqual(response.status_code, 200)

        verification.refresh_from_db()
        self.assertEqual(verification.attempts, 3)
        self.assertFalse(verification.is_verified)

        # حتی کد صحیح هم بعد از باطل‌شدن نباید پذیرفته شود
        response = self.client.post(url, {'code': verification.code})
        self.assertEqual(response.status_code, 200)
        user.refresh_from_db()
        verification.refresh_from_db()
        self.assertFalse(user.is_active)
        self.assertFalse(verification.is_verified)
        self.assertContains(response, 'کد جدید دریافت کنید')

    @override_settings(OTP_MAX_ATTEMPTS=3)
    def test_correct_code_still_works_before_limit(self):
        user, verification = self._make_inactive_user()
        session = self.client.session
        session['verify_email'] = user.email
        session.save()
        url = reverse('accounts:verify_email')

        self.client.post(url, {'code': '000000'})
        self.client.post(url, {'code': '000000'})
        response = self.client.post(url, {'code': verification.code})

        self.assertRedirects(response, reverse('index'))
        user.refresh_from_db()
        self.assertTrue(user.is_active)


class PasswordResetOTPTests(OTPTestBase):
    def _post(self, code, password='NewStrongPass!987'):
        session = self.client.session
        session['reset_email'] = 'reset@example.com'
        session.save()
        return self.client.post(reverse('accounts:forget_password_verify'), {
            'code': code,
            'new_password1': password,
            'new_password2': password,
        })

    def test_weak_password_is_rejected(self):
        user, token = self._make_reset_token()

        response = self._post(token.code, password='12345678')

        self.assertEqual(response.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.check_password('OldStrongPass1!'))
        token.refresh_from_db()
        self.assertFalse(token.is_used)

    def test_correct_code_changes_password_once(self):
        user, token = self._make_reset_token()

        response = self._post(token.code)

        self.assertRedirects(response, reverse('accounts:password_reset_complete'))
        user.refresh_from_db()
        token.refresh_from_db()
        self.assertTrue(user.check_password('NewStrongPass!987'))
        self.assertTrue(token.is_used)

        # استفاده دوباره از همان کد باید رد شود
        response = self._post(token.code, password='AnotherStrongPass!987')
        self.assertRedirects(response, reverse('accounts:forget_password'))
        user.refresh_from_db()
        self.assertTrue(user.check_password('NewStrongPass!987'))

    @override_settings(OTP_MAX_ATTEMPTS=3)
    def test_wrong_codes_invalidate_reset_token(self):
        user, token = self._make_reset_token()

        for _ in range(3):
            self._post('000000')

        token.refresh_from_db()
        self.assertTrue(token.is_used)
        self.assertEqual(token.attempts, 3)

        response = self._post(token.code)
        self.assertRedirects(response, reverse('accounts:forget_password'))
        user.refresh_from_db()
        self.assertTrue(user.check_password('OldStrongPass1!'))


class RegistrationFlowTests(OTPTestBase):
    def _register(self, email, password='StrongPass123!'):
        return self.client.post(reverse('accounts:login_register'), {
            'register': '1',
            'email': email,
            'password1': password,
            'password2': password,
            'accept_terms': 'on',
        })

    @patch('Accounts_Module.views.N8nAuthService.send_verification_email', return_value=True)
    def test_abandoned_registration_can_be_retried_with_same_email(self, _send):
        old_user, _ = self._make_inactive_user(email='retry@example.com')

        response = self._register('Retry@Example.com')

        self.assertRedirects(response, reverse('accounts:verify_email'))
        self.assertFalse(User.objects.filter(pk=old_user.pk).exists())
        fresh = User.objects.get(email='retry@example.com')
        self.assertFalse(fresh.is_active)
        self.assertEqual(User.objects.filter(email__iexact='retry@example.com').count(), 1)
        self.assertTrue(UserVerification.objects.filter(user=fresh).exists())
        self.assertEqual(self.client.session.get('verify_email'), 'retry@example.com')

    @patch('Accounts_Module.views.N8nAuthService.send_verification_email', return_value=True)
    def test_active_email_cannot_register_again(self, _send):
        User.objects.create_user(
            username='taken@example.com', email='taken@example.com', password='StrongPass123!',
        )

        response = self._register('TAKEN@example.com')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.filter(email__iexact='taken@example.com').count(), 1)
        _send.assert_not_called()


class LoginBackendTests(TestCase):
    def test_email_login_is_case_insensitive(self):
        user = User.objects.create_user(
            username='login@example.com', email='login@example.com', password='StrongPass123!',
        )

        authenticated = EmailOrUsernameBackend().authenticate(
            request=None, username='LOGIN@Example.COM', password='StrongPass123!',
        )

        self.assertEqual(authenticated, user)
