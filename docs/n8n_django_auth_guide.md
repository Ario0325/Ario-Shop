# راهنمای جامع پیاده‌سازی سیستم احراز هویت ایمیلی با n8n و Django

> این مستند توضیح می‌دهد که چگونه ورک‌فلوی `آریو شاپ - ایمیل احراز هویت` را در پروژه Django خود پیاده‌سازی کنید و از طریق n8n ایمیل‌های تأیید ثبت‌نام و بازیابی رمز عبور ارسال کنید.

> **یادداشت (سند تاریخی):** این راهنما در خرداد ۱۴۰۵ و برای معماری اولیه (ویوهای API زیر `/api/auth/` با Django REST Framework و n8n محلی) نوشته شده است. پیاده‌سازی فعلی در `Accounts_Module` (مسیرهای `/accounts/...`، ویوهای Django و سرویس `N8nAuthService`) قرار دارد و آدرس وبهوک‌ها از متغیرهای محیطی `N8N_*` خوانده می‌شود. برای استقرار فعلی `n8n/proxy-setup/GO-LIVE.md` را ببینید.

---

## فهرست مطالب

1. [معماری کلی سیستم](#۱-معماری-کلی-سیستم)
2. [پیش‌نیازها](#۲-پیش-نیازها)
3. [راه‌اندازی n8n و ایمپورت ورک‌فلو](#۳-راه‌اندازی-n8n-و-ایمپورت-ورک‌فلو)
4. [تنظیمات Django](#۴-تنظیمات-django)
5. [مدل‌ها و دیتابیس](#۵-مدل‌ها-و-دیتابیس)
6. [سرویس ارسال وب‌هوک به n8n](#۶-سرویس-ارسال-وب‌هوک-به-n8n)
7. [ویوها و API Endpoints](#۷-ویوها-و-api-endpoints)
8. [URLهای Django](#۸-urlهای-django)
9. [پیکربندی ایمیل در n8n](#۹-پیکربندی-ایمیل-در-n8n)
10. [تست کامل سیستم](#۱۰-تست-کامل-سیستم)
11. [نکات امنیتی](#۱۱-نکات-امنیتی)
12. [عیب‌یابی مشکلات رایج](#۱۲-عیب‌یابی-مشکلات-رایج)

---

## ۱. معماری کلی سیستم

جریان کار به این شکل است:

```
کاربر → Django API → n8n Webhook → Route Auth Event
                                          │
                              ┌───────────┴───────────┐
                              ▼                       ▼
                     Send Verification Email   Send Password Reset Email
                              │                       │
                              ▼                       ▼
                       Respond Success        Respond Reset Success
```

**خلاصه عملکرد هر مرحله:**

| مرحله | توضیح |
|-------|-------|
| Django API | دریافت درخواست کاربر، تولید کد یا لینک، ارسال به n8n |
| Auth Webhook | دریافت payload از Django از طریق POST |
| Normalize Auth Payload | استانداردسازی فیلدهای ورودی |
| Route Auth Event | مسیریابی بر اساس نوع رویداد (`register` یا `password_reset`) |
| Send Verification Email | ارسال ایمیل کد ۶ رقمی برای تأیید ثبت‌نام |
| Send Password Reset Email | ارسال ایمیل با لینک بازیابی رمز |

---

## ۲. پیش‌نیازها

### نرم‌افزارهای لازم

- Python 3.10+
- Django 4.2+
- Django REST Framework (اختیاری اما توصیه می‌شود)
- n8n (نسخه self-hosted یا cloud)
- یک سرویس ایمیل (Gmail، SMTP، SendGrid و غیره)

### نصب پکیج‌های Python

```bash
pip install django djangorestframework requests python-decouple
```

---

## ۳. راه‌اندازی n8n و ایمپورت ورک‌فلو

### نصب n8n (Self-hosted با Docker)

```bash
docker run -it --rm \
  --name n8n \
  -p 5678:5678 \
  -v ~/.n8n:/home/node/.n8n \
  n8nio/n8n
```

یا با `docker-compose`:

```yaml
# docker-compose.yml
version: "3"
services:
  n8n:
    image: n8nio/n8n
    restart: always
    ports:
      - "5678:5678"
    volumes:
      - ~/.n8n:/home/node/.n8n
    environment:
      - N8N_BASIC_AUTH_ACTIVE=true
      - N8N_BASIC_AUTH_USER=admin
      - N8N_BASIC_AUTH_PASSWORD=yourpassword
      - WEBHOOK_URL=https://your-n8n-domain.com
```

```bash
docker-compose up -d
```

### ایمپورت ورک‌فلو در n8n

1. وارد پنل n8n شوید (پیش‌فرض: `http://localhost:5678`)
2. از منوی بالا روی `+` کلیک کنید → **Import from file**
3. فایل JSON ورک‌فلو (`آریو شاپ - ایمیل احراز هویت.json`) را انتخاب کنید
4. ورک‌فلو با تمام نودها لود می‌شود

### فعال‌سازی ورک‌فلو

پس از تنظیم اعتبارنامه ایمیل (بخش ۹)، کلید **Active** را در بالای صفحه روشن کنید.

---

## ۴. تنظیمات Django

### فایل `.env`

```env
# .env
SECRET_KEY=your-django-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# آدرس n8n Webhook
N8N_WEBHOOK_URL=http://localhost:5678/webhook/django-auth-event

# توکن امنیتی برای احراز هویت درخواست‌ها به n8n
N8N_WEBHOOK_SECRET=your-secret-token-here

# تنظیمات ایمیل (فقط در صورتی که بخواهید مستقیم هم ایمیل بزنید)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
```

### فایل `settings.py`

```python
# settings.py
import os
from decouple import config

SECRET_KEY = config('SECRET_KEY')
DEBUG = config('DEBUG', default=False, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='').split(',')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'accounts',  # اپ احراز هویت ما
]

# تنظیمات n8n
N8N_WEBHOOK_URL = config('N8N_WEBHOOK_URL', default='http://localhost:5678/webhook/django-auth-event')
N8N_WEBHOOK_SECRET = config('N8N_WEBHOOK_SECRET', default='')

# تنظیمات احراز هویت
OTP_EXPIRY_MINUTES = 15        # مدت اعتبار کد OTP
RESET_LINK_EXPIRY_MINUTES = 30 # مدت اعتبار لینک بازیابی
```

---

## ۵. مدل‌ها و دیتابیس

### فایل `accounts/models.py`

```python
# accounts/models.py
import random
import string
from datetime import timedelta
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


def generate_otp():
    """تولید کد ۶ رقمی تصادفی"""
    return ''.join(random.choices(string.digits, k=6))


class UserVerification(models.Model):
    """مدل نگهداری کدهای تأیید ثبت‌نام"""
    
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='verification'
    )
    code = models.CharField(max_length=6, default=generate_otp)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    def save(self, *args, **kwargs):
        if not self.expires_at:
            from django.conf import settings
            expiry = getattr(settings, 'OTP_EXPIRY_MINUTES', 15)
            self.expires_at = timezone.now() + timedelta(minutes=expiry)
        super().save(*args, **kwargs)

    def is_expired(self):
        return timezone.now() > self.expires_at

    def refresh_code(self):
        """تولید کد جدید و تمدید زمان انقضا"""
        from django.conf import settings
        expiry = getattr(settings, 'OTP_EXPIRY_MINUTES', 15)
        self.code = generate_otp()
        self.expires_at = timezone.now() + timedelta(minutes=expiry)
        self.save()

    def __str__(self):
        return f"{self.user.email} - {'تأیید شده' if self.is_verified else 'تأیید نشده'}"

    class Meta:
        verbose_name = 'تأیید کاربر'
        verbose_name_plural = 'تأیید کاربران'


class PasswordResetToken(models.Model):
    """مدل نگهداری توکن‌های بازیابی رمز عبور"""
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='reset_tokens'
    )
    token = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if not self.token:
            import secrets
            self.token = secrets.token_urlsafe(48)
        if not self.expires_at:
            from django.conf import settings
            expiry = getattr(settings, 'RESET_LINK_EXPIRY_MINUTES', 30)
            self.expires_at = timezone.now() + timedelta(minutes=expiry)
        super().save(*args, **kwargs)

    def is_expired(self):
        return timezone.now() > self.expires_at

    def __str__(self):
        return f"{self.user.email} - {'استفاده شده' if self.is_used else 'معتبر'}"

    class Meta:
        verbose_name = 'توکن بازیابی رمز'
        verbose_name_plural = 'توکن‌های بازیابی رمز'
```

### اجرای Migration

```bash
python manage.py makemigrations accounts
python manage.py migrate
```

---

## ۶. سرویس ارسال وب‌هوک به n8n

### فایل `accounts/services.py`

این فایل مسئول ارتباط با n8n است:

```python
# accounts/services.py
import logging
import requests
from django.conf import settings

logger = logging.getLogger(__name__)


class N8nAuthService:
    """
    سرویس ارسال رویدادهای احراز هویت به n8n
    
    این کلاس payload مناسب را می‌سازد و به Webhook در n8n ارسال می‌کند.
    n8n سپس ایمیل مناسب را بر اساس نوع event ارسال می‌کند.
    """

    WEBHOOK_URL = settings.N8N_WEBHOOK_URL
    WEBHOOK_SECRET = settings.N8N_WEBHOOK_SECRET
    TIMEOUT_SECONDS = 10

    @classmethod
    def _build_headers(cls):
        """ساخت هدرهای HTTP برای درخواست"""
        headers = {
            'Content-Type': 'application/json',
        }
        if cls.WEBHOOK_SECRET:
            headers['X-Webhook-Secret'] = cls.WEBHOOK_SECRET
        return headers

    @classmethod
    def _send_to_n8n(cls, payload: dict) -> bool:
        """
        ارسال payload به n8n و برگرداندن True در صورت موفقیت
        """
        try:
            response = requests.post(
                cls.WEBHOOK_URL,
                json=payload,
                headers=cls._build_headers(),
                timeout=cls.TIMEOUT_SECONDS
            )
            response.raise_for_status()
            
            data = response.json()
            logger.info(
                f"n8n webhook موفق بود: event={payload.get('event')}, "
                f"email={payload.get('email')}, response={data}"
            )
            return True
            
        except requests.exceptions.ConnectionError:
            logger.error(
                f"اتصال به n8n برقرار نشد. آدرس: {cls.WEBHOOK_URL}"
            )
            return False
        except requests.exceptions.Timeout:
            logger.error(
                f"درخواست به n8n timeout شد (>{cls.TIMEOUT_SECONDS}s)"
            )
            return False
        except requests.exceptions.HTTPError as e:
            logger.error(f"خطای HTTP از n8n: {e.response.status_code} - {e.response.text}")
            return False
        except Exception as e:
            logger.error(f"خطای ناشناخته در ارسال به n8n: {str(e)}")
            return False

    @classmethod
    def send_verification_email(cls, email: str, username: str, code: str) -> bool:
        """
        ارسال ایمیل تأیید ثبت‌نام
        
        Args:
            email: آدرس ایمیل کاربر
            username: نام کاربری
            code: کد ۶ رقمی OTP
        
        Returns:
            True اگر n8n با موفقیت ایمیل را ارسال کرد
        """
        payload = {
            "event": "register",
            "email": email,
            "username": username,
            "code": code,
            "reset_link": ""
        }
        return cls._send_to_n8n(payload)

    @classmethod
    def send_password_reset_email(cls, email: str, username: str, reset_link: str) -> bool:
        """
        ارسال ایمیل بازیابی رمز عبور
        
        Args:
            email: آدرس ایمیل کاربر
            username: نام کاربری
            reset_link: لینک کامل بازیابی رمز
        
        Returns:
            True اگر n8n با موفقیت ایمیل را ارسال کرد
        """
        payload = {
            "event": "password_reset",
            "email": email,
            "username": username,
            "code": "",
            "reset_link": reset_link
        }
        return cls._send_to_n8n(payload)
```

---

## ۷. ویوها و API Endpoints

### فایل `accounts/views.py`

```python
# accounts/views.py
import secrets
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from django.conf import settings
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import UserVerification, PasswordResetToken
from .services import N8nAuthService


# ─────────────────────────────────────────────
# ثبت‌نام کاربر جدید
# ─────────────────────────────────────────────

@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    """
    ثبت‌نام کاربر جدید و ارسال کد OTP از طریق n8n
    
    Body:
        {
            "email": "user@example.com",
            "username": "arya",
            "password": "securePassword123"
        }
    """
    email = request.data.get('email', '').strip().lower()
    username = request.data.get('username', '').strip()
    password = request.data.get('password', '')

    # اعتبارسنجی ورودی‌ها
    if not email or not username or not password:
        return Response(
            {'error': 'ایمیل، نام کاربری و رمز عبور الزامی هستند.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if User.objects.filter(email=email).exists():
        return Response(
            {'error': 'این ایمیل قبلاً ثبت شده است.'},
            status=status.HTTP_409_CONFLICT
        )

    if User.objects.filter(username=username).exists():
        return Response(
            {'error': 'این نام کاربری قبلاً استفاده شده است.'},
            status=status.HTTP_409_CONFLICT
        )

    # ساخت کاربر (غیر فعال تا تأیید ایمیل)
    user = User.objects.create_user(
        username=username,
        email=email,
        password=password,
        is_active=False  # تا تأیید ایمیل غیرفعال می‌ماند
    )

    # ساخت رکورد تأیید
    verification = UserVerification.objects.create(user=user)

    # ارسال ایمیل از طریق n8n
    email_sent = N8nAuthService.send_verification_email(
        email=email,
        username=username,
        code=verification.code
    )

    if not email_sent:
        # اگر n8n در دسترس نبود، کاربر را حذف می‌کنیم
        user.delete()
        return Response(
            {'error': 'خطا در ارسال ایمیل تأیید. لطفاً دوباره تلاش کنید.'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )

    return Response(
        {
            'message': f'کد تأیید به {email} ارسال شد.',
            'next_step': 'POST /api/auth/verify-email/'
        },
        status=status.HTTP_201_CREATED
    )


# ─────────────────────────────────────────────
# تأیید ایمیل با کد OTP
# ─────────────────────────────────────────────

@api_view(['POST'])
@permission_classes([AllowAny])
def verify_email(request):
    """
    تأیید ایمیل کاربر با کد OTP دریافت‌شده
    
    Body:
        {
            "email": "user@example.com",
            "code": "123456"
        }
    """
    email = request.data.get('email', '').strip().lower()
    code = request.data.get('code', '').strip()

    if not email or not code:
        return Response(
            {'error': 'ایمیل و کد تأیید الزامی هستند.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        user = User.objects.get(email=email)
        verification = user.verification
    except (User.DoesNotExist, UserVerification.DoesNotExist):
        return Response(
            {'error': 'کاربری با این ایمیل یافت نشد.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if verification.is_verified:
        return Response(
            {'message': 'ایمیل شما قبلاً تأیید شده است.'},
            status=status.HTTP_200_OK
        )

    if verification.is_expired():
        return Response(
            {'error': 'کد تأیید منقضی شده است. لطفاً مجدداً درخواست کنید.'},
            status=status.HTTP_410_GONE
        )

    if verification.code != code:
        return Response(
            {'error': 'کد تأیید اشتباه است.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # فعال‌سازی حساب کاربری
    verification.is_verified = True
    verification.save()
    user.is_active = True
    user.save()

    return Response(
        {'message': 'ایمیل با موفقیت تأیید شد. می‌توانید وارد شوید.'},
        status=status.HTTP_200_OK
    )


# ─────────────────────────────────────────────
# ارسال مجدد کد تأیید
# ─────────────────────────────────────────────

@api_view(['POST'])
@permission_classes([AllowAny])
def resend_verification(request):
    """
    ارسال مجدد کد تأیید در صورت انقضا
    
    Body:
        {"email": "user@example.com"}
    """
    email = request.data.get('email', '').strip().lower()

    if not email:
        return Response(
            {'error': 'ایمیل الزامی است.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        user = User.objects.get(email=email)
        verification = user.verification
    except (User.DoesNotExist, UserVerification.DoesNotExist):
        return Response(
            {'error': 'کاربری با این ایمیل یافت نشد.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if verification.is_verified:
        return Response(
            {'error': 'این حساب قبلاً تأیید شده است.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # تولید کد جدید
    verification.refresh_code()

    # ارسال از طریق n8n
    email_sent = N8nAuthService.send_verification_email(
        email=email,
        username=user.username,
        code=verification.code
    )

    if not email_sent:
        return Response(
            {'error': 'خطا در ارسال ایمیل. لطفاً دوباره تلاش کنید.'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )

    return Response(
        {'message': f'کد جدید به {email} ارسال شد.'},
        status=status.HTTP_200_OK
    )


# ─────────────────────────────────────────────
# درخواست بازیابی رمز عبور
# ─────────────────────────────────────────────

@api_view(['POST'])
@permission_classes([AllowAny])
def forgot_password(request):
    """
    ارسال لینک بازیابی رمز عبور از طریق n8n
    
    Body:
        {"email": "user@example.com"}
    """
    email = request.data.get('email', '').strip().lower()

    if not email:
        return Response(
            {'error': 'ایمیل الزامی است.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        user = User.objects.get(email=email, is_active=True)
    except User.DoesNotExist:
        # پیام یکسان برای جلوگیری از user enumeration
        return Response(
            {'message': 'اگر این ایمیل در سیستم ثبت باشد، لینک بازیابی ارسال می‌شود.'},
            status=status.HTTP_200_OK
        )

    # توکن منحصربه‌فرد بسازیم
    token_obj = PasswordResetToken(user=user)
    token_obj.token = secrets.token_urlsafe(48)
    token_obj.save()

    # لینک بازیابی
    frontend_base = getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')
    reset_link = f"{frontend_base}/reset-password?token={token_obj.token}"

    # ارسال از طریق n8n
    email_sent = N8nAuthService.send_password_reset_email(
        email=email,
        username=user.username,
        reset_link=reset_link
    )

    if not email_sent:
        token_obj.delete()
        return Response(
            {'error': 'خطا در ارسال ایمیل. لطفاً دوباره تلاش کنید.'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )

    return Response(
        {'message': 'اگر این ایمیل در سیستم ثبت باشد، لینک بازیابی ارسال می‌شود.'},
        status=status.HTTP_200_OK
    )


# ─────────────────────────────────────────────
# تنظیم رمز عبور جدید
# ─────────────────────────────────────────────

@api_view(['POST'])
@permission_classes([AllowAny])
def reset_password(request):
    """
    تنظیم رمز عبور جدید با استفاده از توکن بازیابی
    
    Body:
        {
            "token": "abc123...",
            "new_password": "newSecurePass456"
        }
    """
    token_value = request.data.get('token', '').strip()
    new_password = request.data.get('new_password', '')

    if not token_value or not new_password:
        return Response(
            {'error': 'توکن و رمز عبور جدید الزامی هستند.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if len(new_password) < 8:
        return Response(
            {'error': 'رمز عبور باید حداقل ۸ کاراکتر باشد.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        token_obj = PasswordResetToken.objects.get(token=token_value, is_used=False)
    except PasswordResetToken.DoesNotExist:
        return Response(
            {'error': 'لینک بازیابی نامعتبر یا قبلاً استفاده شده است.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if token_obj.is_expired():
        return Response(
            {'error': 'لینک بازیابی منقضی شده است. مجدداً درخواست کنید.'},
            status=status.HTTP_410_GONE
        )

    # تغییر رمز و غیرفعال کردن توکن
    user = token_obj.user
    user.set_password(new_password)
    user.save()

    token_obj.is_used = True
    token_obj.save()

    return Response(
        {'message': 'رمز عبور با موفقیت تغییر کرد.'},
        status=status.HTTP_200_OK
    )
```

---

## ۸. URLهای Django

### فایل `accounts/urls.py`

```python
# accounts/urls.py
from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('register/',           views.register,           name='register'),
    path('verify-email/',       views.verify_email,       name='verify_email'),
    path('resend-verification/',views.resend_verification, name='resend_verification'),
    path('forgot-password/',    views.forgot_password,    name='forgot_password'),
    path('reset-password/',     views.reset_password,     name='reset_password'),
]
```

### فایل اصلی `urls.py` پروژه

```python
# project/urls.py
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('accounts.urls', namespace='accounts')),
]
```

**جدول نهایی API Endpoints:**

| Method | URL | عملکرد |
|--------|-----|---------|
| `POST` | `/api/auth/register/` | ثبت‌نام و ارسال کد OTP |
| `POST` | `/api/auth/verify-email/` | تأیید ایمیل با کد |
| `POST` | `/api/auth/resend-verification/` | ارسال مجدد کد |
| `POST` | `/api/auth/forgot-password/` | درخواست بازیابی رمز |
| `POST` | `/api/auth/reset-password/` | تنظیم رمز جدید |

---

## ۹. پیکربندی ایمیل در n8n

### اضافه کردن Credential ایمیل

در n8n پس از ایمپورت ورک‌فلو:

1. روی نود **Send Verification Email** کلیک کنید
2. در بخش **Credentials** → **Create New**
3. نوع را **SMTP** انتخاب کنید
4. اطلاعات زیر را وارد کنید:

```
Host:       smtp.gmail.com
Port:       587
Security:   STARTTLS
User:       your@gmail.com
Password:   [App Password گوگل، نه رمز عادی]
```

> **نکته:** برای Gmail باید ابتدا از [این آدرس](https://myaccount.google.com/apppasswords) یک App Password بسازید.

5. همین Credential را برای نود **Send Password Reset Email** نیز انتخاب کنید.
6. هر دو نود را ذخیره و ورک‌فلو را **Active** کنید.

### بررسی آدرس Webhook

آدرس نهایی webhook در n8n به این شکل خواهد بود:

```
http://your-n8n-host:5678/webhook/django-auth-event
```

این آدرس را در فایل `.env` پروژه Django در متغیر `N8N_WEBHOOK_URL` قرار دهید.

---

## ۱۰. تست کامل سیستم

### تست با `curl`

**ثبت‌نام:**
```bash
curl -X POST http://localhost:8000/api/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "username": "testuser", "password": "Test1234!"}'
```

پاسخ مورد انتظار:
```json
{
  "message": "کد تأیید به test@example.com ارسال شد.",
  "next_step": "POST /api/auth/verify-email/"
}
```

**تأیید ایمیل:**
```bash
curl -X POST http://localhost:8000/api/auth/verify-email/ \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "code": "123456"}'
```

**بازیابی رمز:**
```bash
curl -X POST http://localhost:8000/api/auth/forgot-password/ \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com"}'
```

### تست مستقیم Webhook n8n

می‌توانید بدون Django مستقیم به n8n POST بزنید تا ورک‌فلو را تست کنید:

```bash
curl -X POST http://localhost:5678/webhook/django-auth-event \
  -H "Content-Type: application/json" \
  -d '{
    "event": "register",
    "email": "test@example.com",
    "username": "testuser",
    "code": "987654",
    "reset_link": ""
  }'
```

پاسخ موفق:
```json
{"status": "ok", "message": "email sent"}
```

---

## ۱۱. نکات امنیتی

### امنیت Webhook

برای جلوگیری از دسترسی مستقیم غیرمجاز به Webhook، یک `X-Webhook-Secret` header اضافه کنید.

**در Django** (`accounts/services.py`):
این کار قبلاً در `_build_headers` انجام شده، فقط `N8N_WEBHOOK_SECRET` را در `.env` تنظیم کنید.

**در n8n** - پس از `Auth Webhook` یک نود `Code` اضافه کنید:

```javascript
// نود Code قبل از Normalize - بررسی Secret
const secret = $input.first().json.headers['x-webhook-secret'];
const expectedSecret = 'your-secret-token-here'; // باید با .env یکی باشد

if (secret !== expectedSecret) {
  throw new Error('Unauthorized: invalid webhook secret');
}

return $input.all();
```

### محدودیت نرخ درخواست (Rate Limiting)

```python
# با استفاده از django-ratelimit
from ratelimit.decorators import ratelimit

@api_view(['POST'])
@ratelimit(key='ip', rate='5/h', block=True)
def register(request):
    ...

@api_view(['POST'])
@ratelimit(key='post:email', rate='3/h', block=True)
def forgot_password(request):
    ...
```

```bash
pip install django-ratelimit
```

### پاک‌سازی توکن‌های منقضی

یک management command برای پاکسازی دوره‌ای:

```python
# accounts/management/commands/cleanup_expired_tokens.py
from django.core.management.base import BaseCommand
from django.utils import timezone
from accounts.models import PasswordResetToken, UserVerification

class Command(BaseCommand):
    help = 'پاک‌سازی توکن‌ها و کدهای OTP منقضی'

    def handle(self, *args, **kwargs):
        now = timezone.now()
        deleted_tokens, _ = PasswordResetToken.objects.filter(expires_at__lt=now).delete()
        deleted_otps, _ = UserVerification.objects.filter(
            expires_at__lt=now, is_verified=False
        ).delete()
        self.stdout.write(
            f'{deleted_tokens} توکن و {deleted_otps} کد OTP منقضی پاک شد.'
        )
```

اجرای دوره‌ای با cron:
```bash
# هر شب ساعت ۳ اجرا می‌شود
0 3 * * * cd /path/to/project && python manage.py cleanup_expired_tokens
```

---

## ۱۲. عیب‌یابی مشکلات رایج

### مشکل: ایمیل دریافت نمی‌شود

1. لاگ n8n را بررسی کنید → **Executions** در پنل n8n
2. مطمئن شوید ورک‌فلو **Active** است
3. Credential ایمیل را دوباره تست کنید (دکمه Test Connection در SMTP credential)
4. اگر از Gmail استفاده می‌کنید، App Password را بررسی کنید

### مشکل: `Connection refused` به n8n

```python
# در services.py بررسی کنید:
print(settings.N8N_WEBHOOK_URL)  # آیا آدرس درست است؟
```

اگر Django و n8n روی Docker هستند، از IP شبکه Docker استفاده کنید:
```env
# به‌جای localhost
N8N_WEBHOOK_URL=http://host.docker.internal:5678/webhook/django-auth-event
```

### مشکل: کد OTP اشتباه است

در لاگ Django بررسی کنید:
```python
# در views.py موقتاً اضافه کنید
import logging
logger = logging.getLogger(__name__)
logger.debug(f"کد ذخیره شده: {verification.code}, کد وارد شده: {code}")
```

### مشکل: `Webhook not found` در n8n

مطمئن شوید:
- ورک‌فلو **Active** است (نه فقط ذخیره شده)
- مسیر webhook در نود `Auth Webhook` دقیقاً `django-auth-event` است
- از آدرس `/webhook/` استفاده می‌کنید نه `/webhook-test/`

---

## جمع‌بندی

با پیاده‌سازی مراحل بالا، یک سیستم احراز هویت ایمیلی کامل خواهید داشت که:

- **ثبت‌نام** → کد OTP ۶ رقمی از طریق ایمیل ارسال می‌شود (معتبر ۱۵ دقیقه)
- **تأیید ایمیل** → حساب فعال می‌شود
- **فراموشی رمز** → لینک امن بازیابی از طریق ایمیل ارسال می‌شود (معتبر ۳۰ دقیقه)
- **تنظیم رمز جدید** → رمز تغییر می‌کند و توکن غیرفعال می‌شود

n8n به‌عنوان لایه ارسال ایمیل عمل می‌کند و Django فقط یک POST ساده به Webhook می‌زند.
