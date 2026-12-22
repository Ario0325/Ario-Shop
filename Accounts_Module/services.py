"""سرویس‌های ماژول کاربران: ارسال ایمیل OTP از طریق n8n و تأیید امن کدها."""
import hmac
import logging

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from Core_Module.webhooks import post_webhook

logger = logging.getLogger(__name__)

# کدهای خطای برگشتی سرویس‌های OTP (پیام فارسی در لایه نمایش ساخته می‌شود)
ERR_NOT_FOUND = 'not_found'
ERR_ALREADY_VERIFIED = 'already_verified'
ERR_EXPIRED = 'expired'
ERR_INVALID = 'invalid'
ERR_TOO_MANY = 'too_many_attempts'


def _max_otp_attempts():
    return max(1, int(getattr(settings, 'OTP_MAX_ATTEMPTS', 5)))


class N8nAuthService:
    """سرویس ارسال رویدادهای احراز هویت به n8n"""

    @classmethod
    def _config(cls):
        """پیکربندی در زمان فراخوانی خوانده می‌شود تا تغییر تنظیمات/تست اثر کند."""
        return {
            'url': getattr(settings, 'N8N_WEBHOOK_URL', ''),
            'secret': getattr(settings, 'N8N_WEBHOOK_SECRET', ''),
            'sender': getattr(settings, 'N8N_SENDER_EMAIL', ''),
        }

    @classmethod
    def _build_headers(cls):
        headers = {'Content-Type': 'application/json'}
        secret = cls._config()['secret']
        if secret:
            headers['X-Webhook-Secret'] = secret
        return headers

    @classmethod
    def _send_to_n8n(cls, payload):
        config = cls._config()
        sent = post_webhook(
            config['url'],
            payload,
            secret=config['secret'],
            label='n8n-auth',
        )
        if sent:
            logger.info(
                'n8n webhook موفق: event=%s, email=%s',
                payload.get('event'), payload.get('email'),
            )
        return sent

    @classmethod
    def send_verification_email(cls, email, username, code):
        config = cls._config()
        payload = {
            "event": "register",
            "email": email,
            "username": username or "کاربر",
            "code": code,
            "reset_link": "",
            "sender_email": config['sender'],
            "secret_token": config['secret'],
        }
        return cls._send_to_n8n(payload)

    @classmethod
    def send_password_reset_email(cls, email, username, code):
        config = cls._config()
        payload = {
            "event": "password_reset",
            "email": email,
            "username": username or "کاربر",
            "code": code,
            "reset_link": "",
            "sender_email": config['sender'],
            "secret_token": config['secret'],
        }
        return cls._send_to_n8n(payload)


# ─────────────────────────────────────────────────────────────────────────────
# تأیید امن کدهای یک‌بارمصرف (محدودیت تلاش + مصرف اتمیک)
# ─────────────────────────────────────────────────────────────────────────────

def verify_email_code(email, code):
    """کد تأیید ثبت‌نام را بررسی و در صورت درستی حساب را فعال می‌کند.

    خروجی: (user_or_None, error_code_or_None)
    """
    from .models import UserVerification

    max_attempts = _max_otp_attempts()
    with transaction.atomic():
        verification = (
            UserVerification.objects.select_for_update()
            .select_related('user')
            .filter(user__email__iexact=email)
            .first()
        )
        if verification is None:
            return None, ERR_NOT_FOUND

        if verification.is_verified:
            return verification.user, ERR_ALREADY_VERIFIED

        if verification.attempts >= max_attempts:
            return None, ERR_TOO_MANY

        if verification.is_expired():
            return None, ERR_EXPIRED

        if not hmac.compare_digest(verification.code, code):
            verification.attempts += 1
            update_fields = ['attempts']
            if verification.attempts >= max_attempts:
                # کد را باطل کن؛ کاربر باید کد جدید درخواست کند.
                verification.expires_at = timezone.now()
                update_fields.append('expires_at')
            verification.save(update_fields=update_fields)
            if verification.attempts >= max_attempts:
                return None, ERR_TOO_MANY
            return None, ERR_INVALID

        verification.is_verified = True
        verification.attempts = 0
        verification.save(update_fields=['is_verified', 'attempts'])

        user = verification.user
        if not user.is_active:
            user.is_active = True
            user.save(update_fields=['is_active'])
        return user, None


def reset_password_with_code(email, code, new_password):
    """کد بازیابی را بررسی و در صورت درستی رمز عبور را تغییر می‌دهد.

    خروجی: (user_or_None, error_code_or_None)
    """
    from .models import PasswordResetToken

    max_attempts = _max_otp_attempts()
    with transaction.atomic():
        reset_token = (
            PasswordResetToken.objects.select_for_update()
            .select_related('user')
            .filter(user__email__iexact=email, user__is_active=True, is_used=False)
            .order_by('-created_at')
            .first()
        )
        if reset_token is None:
            return None, ERR_NOT_FOUND

        if reset_token.attempts >= max_attempts:
            return None, ERR_TOO_MANY

        if reset_token.is_expired():
            return None, ERR_EXPIRED

        if not hmac.compare_digest(reset_token.code, code):
            reset_token.attempts += 1
            update_fields = ['attempts']
            if reset_token.attempts >= max_attempts:
                # توکن را باطل کن تا کد لو رفته/حدس‌زده‌شده دیگر قابل استفاده نباشد.
                reset_token.is_used = True
                update_fields.append('is_used')
            reset_token.save(update_fields=update_fields)
            if reset_token.attempts >= max_attempts:
                return None, ERR_TOO_MANY
            return None, ERR_INVALID

        user = reset_token.user
        user.set_password(new_password)
        user.save(update_fields=['password'])

        reset_token.is_used = True
        reset_token.attempts = 0
        reset_token.save(update_fields=['is_used', 'attempts'])
        return user, None
