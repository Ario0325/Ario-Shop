"""Full-page HTML cache for anonymous visitors with an empty cart.

Why: every storefront page renders ~120 KB of HTML with 600-1500 DOM nodes in
pure-Python templates (~40-60 ms of CPU per request). Under concurrency the
GIL serialises that work, capping a single worker at ~20 rps. Serving the
already-rendered HTML from cache turns a hit into a few milliseconds.

Safety rules (why a page is NOT cached):
  * non-GET/HEAD, authenticated users, Django admin, accounts and cart pages;
  * any session cart with items or an applied discount code;
  * pending Django messages (toasts are rendered server-side per user);
  * non-200 / non-HTML / streaming responses, responses setting cookies other
    than the CSRF cookie, or responses that opted out of caching.

CSRF: cached HTML embeds a CSRF token tied to the first visitor's cookie.
On every hit the stored token is swapped for a fresh token for the current
request (the CSRF middleware then sets the matching cookie), so forms on the
cached page keep working.

Invalidation: a global version counter in the cache is bumped by model
signals (see Core_Module/signals.py) whenever catalog/content changes, and
every entry also expires after PAGE_CACHE_TTL seconds.
"""
import hashlib
import re
import secrets

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse
from django.middleware.csrf import get_token
from django.utils.cache import patch_vary_headers

PAGE_CACHE_VERSION_KEY = 'pagecache:version'

EXCLUDED_PREFIXES = (
    '/admin',
    '/accounts',
    '/cart',
    '/static',
    '/media',
    '/shop/suggest',
    '/api',
)

# Query-string keys allowed on cached catalog URLs. Filtered/faceted URLs
# (brand, color, price, ...) are noindex thin variants and would only pollute
# the cache with unbounded keys; they bypass the cache.
ALLOWED_QUERY_KEYS = {'page', 'sort', 'category'}
SEARCH_QUERY_KEYS = {'q', 'page', 'sort'}

EXCLUDED_EXACT = (
    '/sw.js',
    '/manifest.json',
    '/robots.txt',
    '/sitemap.xml',
)

CACHEABLE_CONTENT_TYPES = ('text/html',)

# The masked token that {% csrf_token %} actually wrote into the HTML. Django
# re-masks the secret with a fresh random mask on every get_token() call, so
# the post-render get_token() value is NOT what is in the document.
_CSRF_IN_HTML_RE = re.compile(r'name="csrfmiddlewaretoken"\s+value="([^"]+)"')


def _version():
    v = cache.get(PAGE_CACHE_VERSION_KEY)
    if v is None:
        cache.set(PAGE_CACHE_VERSION_KEY, 1, None)
        v = 1
    return v


def bump_page_cache_version():
    """Invalidate every cached page (called from model signals)."""
    try:
        cache.incr(PAGE_CACHE_VERSION_KEY)
    except ValueError:
        cache.set(PAGE_CACHE_VERSION_KEY, 1, None)


def _has_messages(request):
    msgs = getattr(request, '_messages', None)
    if not msgs:
        return False
    try:
        return len(msgs) > 0
    except Exception:
        return True


def _cart_is_empty(request):
    try:
        session = request.session
    except Exception:
        return False
    if session.get('discount_code'):
        return False
    cart = session.get('cart')
    if not cart:
        return True
    for qty in cart.values():
        try:
            if int(qty) > 0:
                return False
        except (TypeError, ValueError):
            return False
    return True


class PageCacheMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def _eligible(self, request):
        if request.method != 'GET':
            return False
        path = request.path or ''
        if path in EXCLUDED_EXACT or path.startswith(EXCLUDED_PREFIXES):
            return False
        if request.GET:
            if path.startswith('/shop/search'):
                if not set(request.GET.keys()) <= SEARCH_QUERY_KEYS or len(request.GET.get('q', '')) > 60:
                    return False
            elif not set(request.GET.keys()) <= ALLOWED_QUERY_KEYS:
                return False
        user = getattr(request, 'user', None)
        if user is not None and user.is_authenticated:
            return False
        if _has_messages(request):
            return False
        if not _cart_is_empty(request):
            return False
        return True

    @staticmethod
    def _key(request):
        full = request.get_full_path()
        digest = hashlib.md5(full.encode('utf-8')).hexdigest()
        return f'pagecache:v{_version()}:{digest}'

    def __call__(self, request):
        if not self._eligible(request):
            return self.get_response(request)

        key = self._key(request)
        cached = cache.get(key)
        if cached is not None:
            nonce = secrets.token_urlsafe(16)
            request.csp_nonce = nonce
            html = cached['html']
            if cached['csrf']:
                token = get_token(request)
                html = html.replace(cached['csrf'].encode('utf-8'), token.encode('utf-8'))
            if cached['nonce'] != nonce:
                html = html.replace(cached['nonce'].encode('utf-8'), nonce.encode('utf-8'))
            response = HttpResponse(html, content_type=cached['content_type'])
            response['X-Page-Cache'] = 'HIT'
            patch_vary_headers(response, ('Cookie',))
            return response

        response = self.get_response(request)
        # Vary must be identical on MISS and HIT so shared caches never hand a
        # cached anonymous page to a request carrying a session cookie.
        patch_vary_headers(response, ('Cookie',))

        try:
            content_type = response.get('Content-Type', '')
            base_type = content_type.split(';')[0].strip().lower()
            cache_control = response.get('Cache-Control', '') or ''
            cookies = list(response.cookies.keys())
            can_store = (
                response.status_code == 200
                and base_type in CACHEABLE_CONTENT_TYPES
                and not getattr(response, 'streaming', False)
                and 'no-store' not in cache_control
                and 'private' not in cache_control
                and all(name == settings.CSRF_COOKIE_NAME for name in cookies)
                and not response.has_header('Content-Disposition')
            )
            if can_store:
                m = _CSRF_IN_HTML_RE.search(response.content.decode('utf-8', 'ignore'))
                payload = {
                    'html': response.content,
                    'csrf': m.group(1) if m else '',
                    'nonce': getattr(request, 'csp_nonce', ''),
                    'content_type': content_type,
                }
                cache.set(key, payload, getattr(settings, 'PAGE_CACHE_TTL', 120))
                response['X-Page-Cache'] = 'MISS'
            else:
                response['X-Page-Cache'] = 'BYPASS'
        except Exception:
            # Caching must never break a response.
            pass
        return response
