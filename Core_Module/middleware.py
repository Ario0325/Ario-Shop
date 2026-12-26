"""Security response headers + CSP nonce plumbing.

Adds a strict Content-Security-Policy (nonce-based for scripts) for the
storefront and a relaxed policy for Django admin (which relies on inline
scripts), plus Permissions-Policy and Cross-Origin-Resource-Policy.
Also rejects TRACE/TRACK requests (cross-site tracing).
"""
import secrets
from urllib.parse import urlsplit

from django.conf import settings
from django.http import HttpResponseNotAllowed, HttpResponsePermanentRedirect

# Inline <script> blocks in the storefront templates carry nonce="{{ request.csp_nonce }}".
STOREFRONT_CSP = (
    "default-src 'self'; "
    "base-uri 'self'; "
    "object-src 'none'; "
    "frame-ancestors 'none'; "
    "form-action 'self'; "
    "script-src 'self' 'nonce-{nonce}'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; "
    "font-src 'self' data:; "
    "connect-src 'self'; "
    "media-src 'self'; "
    "worker-src 'self'; "
    "manifest-src 'self'; "
    "frame-src https://www.google.com https://maps.google.com"
)

ADMIN_CSP = (
    "default-src 'self'; "
    "base-uri 'self'; "
    "object-src 'none'; "
    "frame-ancestors 'none'; "
    "form-action 'self'; "
    "script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; "
    "font-src 'self' data:; "
    "connect-src 'self'; "
    "frame-src 'self'"
)

PERMISSIONS_POLICY = (
    "accelerometer=(), autoplay=(), camera=(), display-capture=(), "
    "encrypted-media=(), fullscreen=(self), geolocation=(), gyroscope=(), "
    "magnetometer=(), microphone=(), midi=(), payment=(), picture-in-picture=(), "
    "publickey-credentials-get=(), screen-wake-lock=(), sync-xhr=(), usb=(), "
    "xr-spatial-tracking=()"
)


class SecurityHeadersMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Generated per request; PageCacheMiddleware rotates it on a cache hit.
        request.csp_nonce = secrets.token_urlsafe(16)

        if request.method in ('TRACE', 'TRACK'):
            response = HttpResponseNotAllowed(['GET', 'HEAD', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS'])
            return self._apply_headers(request, response)

        response = self.get_response(request)
        return self._apply_headers(request, response)

    def _apply_headers(self, request, response):
        nonce = getattr(request, 'csp_nonce', '')
        path = request.path or ''
        is_static_asset = path.startswith(('/static/', '/media/'))
        # Subresource files (CSS, JS, images, fonts) do not execute as documents;
        # skipping CSP/Permissions-Policy on them saves ~800 bytes per response.
        if not is_static_asset:
            if path.startswith('/admin'):
                csp = ADMIN_CSP
            else:
                csp = STOREFRONT_CSP.format(nonce=nonce)
                if request.is_secure():
                    csp += "; upgrade-insecure-requests"
            response.headers.setdefault('Content-Security-Policy', csp)
            response.headers.setdefault('Permissions-Policy', PERMISSIONS_POLICY)

        response.headers.setdefault('Cross-Origin-Resource-Policy', 'same-origin')
        response.headers.setdefault('X-XSS-Protection', '0')
        return response


class CanonicalHostMiddleware:
    """Redirect non-canonical hostnames to the pinned public origin (301).

    The storefront is reachable through several PythonAnywhere hostnames and
    each one served a 200 copy of the site, leaving duplicate-host
    consolidation entirely to <link rel="canonical">. When
    ``CANONICAL_HOST_REDIRECT`` is enabled (default in production), GET/HEAD
    requests on any other host are permanently redirected to
    ``SITE_BASE_URL`` (scheme + host, path + query preserved). Other methods
    are passed through untouched so form posts never lose data.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if getattr(settings, 'CANONICAL_HOST_REDIRECT', False) and request.method in ('GET', 'HEAD'):
            base = (getattr(settings, 'SITE_BASE_URL', '') or '').rstrip('/')
            parts = urlsplit(base) if base else None
            if parts and parts.scheme and parts.netloc:
                host = request.get_host().lower()
                # Django's test client sends Host: testserver (never valid in production).
                if host != 'testserver' and host != parts.netloc.lower():
                    target = f'{parts.scheme}://{parts.netloc}{request.get_full_path()}'
                    return HttpResponsePermanentRedirect(target)
        return self.get_response(request)
