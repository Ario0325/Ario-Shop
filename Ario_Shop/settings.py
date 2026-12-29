"""
Django settings for the Ario_Shop project (Django 5.2 LTS).

For more information on this file, see
https://docs.djangoproject.com/en/5.2/topics/settings/

For the full list of settings and their values, see
https://docs.djangoproject.com/en/5.2/ref/settings/
"""
import os
from decimal import Decimal
from pathlib import Path
from dotenv import load_dotenv

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env file
load_dotenv(BASE_DIR / '.env')


# =============================================================================
# ENVIRONMENT CONFIGURATION
# =============================================================================

# Read DEBUG from environment variable, default to False for safety
DEBUG = os.environ.get('DEBUG', 'False').lower() in ('true', '1', 'yes')

# SECRET_KEY: Read from environment. Fail loudly if missing in production.
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', '')
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = 'django-insecure-dev-key-for-local-development-only-change-in-prod'
    else:
        raise ValueError(
            'DJANGO_SECRET_KEY environment variable is required in production. '
            'Generate one with: python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"'
        )

# PythonAnywhere domains (kept in both ALLOWED_HOSTS and CSRF_TRUSTED_ORIGINS)
_PYTHONANYWHERE_HOSTS = [
    'n8ncloudflare0325.pythonanywhere.com',
    'ariaabdii.pythonanywhere.com',
    'aryaabdi.pythonanywhere.com',
    'arya0325.pythonanywhere.com',
    'aryaabdi1850325.pythonanywhere.com',
    'aryaabdi13850325.pythonanywhere.com',
    'aryaabdishop.pythonanywhere.com',
]

# Allowed hosts configuration
# Read from environment or use defaults for development
ALLOWED_HOSTS = [
    h.strip()
    for h in os.environ.get('ALLOWED_HOSTS', 'localhost,127.0.0.1,::1').split(',')
    if h.strip()
]
# Always ensure PythonAnywhere domains are included
for _pa_host in _PYTHONANYWHERE_HOSTS:
    if _pa_host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(_pa_host)

# Public origin used for canonical, Open Graph and JSON-LD URLs.
# Pinning it prevents the extra PythonAnywhere hostnames from being indexed
# as duplicate sites. Override with SITE_BASE_URL when a custom domain is added.
SITE_BASE_URL = os.environ.get(
    'SITE_BASE_URL', 'https://n8ncloudflare0325.pythonanywhere.com'
).rstrip('/')

# 301 any other hostname (e.g. the extra PythonAnywhere domains) to
# SITE_BASE_URL's origin. Enabled in production, off for local dev/tests.
CANONICAL_HOST_REDIRECT = os.environ.get(
    'CANONICAL_HOST_REDIRECT', 'False' if DEBUG else 'True'
).lower() in ('true', '1', 'yes')

# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sitemaps',
    # Local apps
    'Core_Module',
    'Home_Module',
    'Menu_Module',
    'Contact_Module',
    'AboutUs_Module',
    'Products_Module',
    'Accounts_Module',
    'Cart_Module',
]

MIDDLEWARE = [
    # Security middleware - order matters!
    'django.middleware.security.SecurityMiddleware',
    'django.middleware.gzip.GZipMiddleware',
    'Core_Module.middleware.SecurityHeadersMiddleware',
    'Core_Module.middleware.CanonicalHostMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    # Must stay last: caches anonymous HTML after every other middleware ran.
    'Core_Module.page_cache.PageCacheMiddleware',
]

ROOT_URLCONF = 'Ario_Shop.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [
            BASE_DIR / "templates",
        ],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'Menu_Module.context_processors.menu_items',
                'Cart_Module.context_processors.cart_context',
                'Products_Module.context_processors.navbar_categories',
                'Core_Module.context_processors.site_settings',
                'Contact_Module.context_processors.contact_info',
                'Core_Module.context_processors.seo',
            ],
        },
    },
]

WSGI_APPLICATION = 'Ario_Shop.wsgi.application'


# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases

# Engine is env-driven so the same codebase runs on SQLite (local quick dev /
# PythonAnywhere free tier) and PostgreSQL (benchmarking / production).
#   DB_ENGINE=sqlite3   (default) -> db.sqlite3 or DB_PATH
#   DB_ENGINE=postgresql          -> DB_NAME / DB_USER / DB_PASSWORD / DB_HOST / DB_PORT
DB_ENGINE = os.environ.get('DB_ENGINE', 'sqlite3').strip().lower()

if DB_ENGINE in ('postgres', 'postgresql', 'pg'):
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.environ.get('DB_NAME', 'ario_shop'),
            'USER': os.environ.get('DB_USER', 'ario'),
            'PASSWORD': os.environ.get('DB_PASSWORD', ''),
            'HOST': os.environ.get('DB_HOST', '127.0.0.1'),
            'PORT': os.environ.get('DB_PORT', '5432'),
            # Reuse connections for a while (threaded server benefits a lot).
            'CONN_MAX_AGE': int(os.environ.get('DB_CONN_MAX_AGE', '60')),
            'CONN_HEALTH_CHECKS': True,
            'OPTIONS': {
                'connect_timeout': int(os.environ.get('DB_CONNECT_TIMEOUT', '5')),
            },
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            # Optional external database path; keeps the live DB outside the repo.
            'NAME': Path(os.environ['DB_PATH']) if os.environ.get('DB_PATH') else BASE_DIR / 'db.sqlite3',
            'OPTIONS': {'timeout': 20},
        }
    }

# Cache configuration - use Redis in production, LocMem for development.
# LocMem is per-process: when several workers/instances serve the site, set
# REDIS_URL (requires the `redis` package) so page-cache invalidation and
# rate-limit counters are shared instead of drifting per process.
REDIS_URL = os.environ.get('REDIS_URL', '').strip()
if REDIS_URL:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.redis.RedisCache',
            'LOCATION': REDIS_URL,
            'KEY_PREFIX': 'ario',
            'TIMEOUT': 300,
        }
    }
else:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
            'LOCATION': 'unique-snowflake',
            'KEY_PREFIX': 'ario',
            'OPTIONS': {
                # Each cached page embeds the inlined critical CSS (~250 KB);
                # cap the entries so worst-case memory stays bounded.
                'MAX_ENTRIES': 150,
            }
        }
    }


# Password validation
# https://docs.djangoproject.com/en/5.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
        'OPTIONS': {
            'max_similarity': 0.9,
            'user_attributes': ('email',),
        },
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.2/topics/i18n/

LANGUAGE_CODE = 'fa-ir'
TIME_ZONE = 'Asia/Tehran'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.2/howto/static-files/

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [
    BASE_DIR / "static",
    BASE_DIR / "Core_Module/admin",
]

if DEBUG:
    STORAGES = {
        'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
        'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
    }
else:
    STORAGES = {
        'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
        'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
    }

WHITENOISE_USE_FINDERS = DEBUG
WHITENOISE_AUTOREFRESH = DEBUG
WHITENOISE_MAX_AGE = 0 if DEBUG else 31536000

MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

# احراز هویت و ماژول کاربران
AUTHENTICATION_BACKENDS = [
    'Accounts_Module.backends.EmailOrUsernameBackend',
    'django.contrib.auth.backends.ModelBackend',
]
LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/'

# برای بازیابی رمز عبور (در حالت توسعه ایمیل در کنسول چاپ می‌شود)
if DEBUG:
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
else:
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    EMAIL_HOST = os.environ.get('EMAIL_HOST', 'smtp.gmail.com')
    EMAIL_PORT = int(os.environ.get('EMAIL_PORT', '465'))
    EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
    EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
    EMAIL_USE_SSL = os.environ.get('EMAIL_USE_SSL', 'True').lower() in ('true', '1', 'yes')
    EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', 'False').lower() in ('true', '1', 'yes')
    EMAIL_TIMEOUT = int(os.environ.get('EMAIL_TIMEOUT', '5'))
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', 'آریو شاپ <noreply@localhost>')

# =============================================================================
# N8N WEBHOOKS
# =============================================================================

N8N_WEBHOOK_URL = os.environ.get('N8N_WEBHOOK_URL', '')
N8N_WEBHOOK_SECRET = os.environ.get('N8N_WEBHOOK_SECRET', '')
OTP_EXPIRY_MINUTES = int(os.environ.get('OTP_EXPIRY_MINUTES', '15'))
# حداکثر تلاش ناموفق برای هر کد یک‌بارمصرف؛ پس از آن کد باطل می‌شود.
OTP_MAX_ATTEMPTS = int(os.environ.get('OTP_MAX_ATTEMPTS', '5'))

N8N_ORDER_WEBHOOK_URL = os.environ.get('N8N_ORDER_WEBHOOK_URL', '')
N8N_ORDER_WEBHOOK_SECRET = os.environ.get('N8N_ORDER_WEBHOOK_SECRET', N8N_WEBHOOK_SECRET)
N8N_SENDER_EMAIL = os.environ.get('N8N_SENDER_EMAIL', '')
N8N_TELEGRAM_WEBHOOK_URL = os.environ.get('N8N_TELEGRAM_WEBHOOK_URL', '')
N8N_TIMEOUT_SECONDS = int(os.environ.get('N8N_TIMEOUT_SECONDS', '20'))

# =============================================================================
# SECURITY SETTINGS - PRODUCTION READY
# =============================================================================

# HTTPS/SSL Settings - Only enable in production!
# Redirect HTTP to HTTPS only in production; can be disabled via env if the
# host terminates TLS without forwarding X-Forwarded-Proto (avoids redirect loops)
SECURE_SSL_REDIRECT = os.environ.get('SECURE_SSL_REDIRECT', 'True' if not DEBUG else 'False').lower() in ('true', '1', 'yes')
SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0  # HSTS only in production (1 year)
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
SECURE_HSTS_PRELOAD = not DEBUG
SECURE_REDIRECT_EXEMPT = []

# Cookie Security - Always secure, regardless of DEBUG
SESSION_COOKIE_SECURE = not DEBUG  # Secure cookies only in production (HTTPS)
SESSION_COOKIE_HTTPONLY = True  # Always safe - prevents XSS from reading cookies
SESSION_COOKIE_SAMESITE = 'Lax'  # Balance between security and usability
CSRF_COOKIE_SECURE = not DEBUG  # Secure CSRF cookies only in production (HTTPS)
CSRF_COOKIE_HTTPONLY = True  # Prevents CSRF token theft via JavaScript
CSRF_COOKIE_SAMESITE = 'Lax'

# CSRF Settings - Allow localhost for development and production domains
CSRF_TRUSTED_ORIGINS = [
    'http://localhost',
    'http://localhost:8000',
    'http://127.0.0.1',
    'http://127.0.0.1:8000',
    'http://[::1]',
    'http://[::1]:8000',
] + [f'https://{_pa_host}' for _pa_host in _PYTHONANYWHERE_HOSTS]

# Optional extra origins from environment (comma-separated, scheme required),
# e.g. when a custom domain is pointed at the storefront.
CSRF_TRUSTED_ORIGINS += [
    origin.strip()
    for origin in os.environ.get('CSRF_TRUSTED_ORIGINS', '').split(',')
    if origin.strip()
]

# X-Frame-Options - Clickjacking protection
X_FRAME_OPTIONS = 'DENY'

# X-Content-Type-Options - MIME sniffing protection
SECURE_CONTENT_TYPE_NOSNIFF = True  # Always enabled

# SSL/TLS Settings - Only in production
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https') if not DEBUG else None

# Referrer Policy - Control referrer information sent with requests
SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'

# Cross-Origin-Opener-Policy
SECURE_CROSS_ORIGIN_OPENER_POLICY = 'same-origin'

# =============================================================================
# PASSWORD HASHING - PRODUCTION SECURITY
# =============================================================================

# Use Argon2 in production (more secure than PBKDF2)
# PBKDF2 is used as fallback for compatibility
if not DEBUG:
    PASSWORD_HASHERS = [
        'django.contrib.auth.hashers.Argon2PasswordHasher',
        'django.contrib.auth.hashers.PBKDF2PasswordHasher',
        'django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher',
    ]
else:
    # Use PBKDF2 for development (faster)
    PASSWORD_HASHERS = [
        'django.contrib.auth.hashers.PBKDF2PasswordHasher',
        'django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher',
    ]

# =============================================================================
# RATE LIMITING SETTINGS
# =============================================================================

# Rate limiting configuration using django-ratelimit
RATELIMIT_USE_CACHE = 'default'
RATELIMIT_CACHE_PREFIX = 'rl'
# Behind a reverse proxy / Cloudflare every request arrives from the proxy IP,
# which would put all visitors in one bucket. Set RATELIMIT_IP_META_KEY to the
# header your proxy sets (e.g. HTTP_CF_CONNECTING_IP) to key on the real client.
RATELIMIT_IP_META_KEY = os.environ.get('RATELIMIT_IP_META_KEY') or None

# Full-page cache for anonymous visitors (Core_Module.page_cache)
PAGE_CACHE_TTL = int(os.environ.get('PAGE_CACHE_TTL', '120'))

# =============================================================================
# SESSION SETTINGS
# =============================================================================

# Session configuration
SESSION_COOKIE_AGE = 60 * 60 * 24 * 2  # 2 days in seconds
SESSION_SAVE_EVERY_REQUEST = False
SESSION_EXPIRE_AT_BROWSER_CLOSE = True

# =============================================================================
# FILE UPLOAD SECURITY
# =============================================================================

# Maximum upload size (10MB)
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024

# File upload permissions
FILE_UPLOAD_PERMISSIONS = 0o644

# =============================================================================
# SHIPPING
# =============================================================================

FREE_SHIPPING_THRESHOLD = Decimal(os.environ.get('FREE_SHIPPING_THRESHOLD', '500000'))
FLAT_SHIPPING_FEE = Decimal(os.environ.get('FLAT_SHIPPING_FEE', '49000'))

# =============================================================================
# LOGGING
# =============================================================================

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'simple': {
            'format': '{levelname} {asctime} {name} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'simple',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': os.environ.get('LOG_LEVEL', 'INFO'),
    },
}

# =============================================================================
# DEFAULT AUTO FIELD
# =============================================================================

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'