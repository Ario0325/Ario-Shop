"""Security response headers + CSP nonce plumbing.

Adds a strict Content-Security-Policy (nonce-based for scripts) for the
storefront and a relaxed policy for Django admin (which relies on inline
scripts), plus Permissions-Policy and Cross-Origin-Resource-Policy.
Also rejects TRACE/TRACK requests (cross-site tracing).
"""
import secrets

from django.http import HttpResponseNotAllowed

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
    "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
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
