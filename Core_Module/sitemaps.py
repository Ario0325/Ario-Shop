from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class _PinnedSite:
    """Minimal stand-in for ``django.contrib.sites`` Site with a pinned domain."""

    def __init__(self, domain):
        self.domain = domain


class PinnedOriginSitemap(Sitemap):
    """Sitemap whose URLs always use ``SITE_BASE_URL`` (scheme + host).

    Django's default builds URLs from ``request.get_host()`` and
    ``request.scheme``. The storefront answers on several PythonAnywhere
    hostnames and sits behind a TLS-terminating proxy, so the sitemap must
    advertise the same canonical origin as ``<link rel="canonical">`` —
    otherwise every hostname produces its own copy of the URL set.
    """

    def get_urls(self, page=1, site=None, protocol=None):
        base = (getattr(settings, 'SITE_BASE_URL', '') or '').rstrip('/')
        parts = urlsplit(base) if base else None
        if parts and parts.scheme and parts.netloc:
            return super().get_urls(
                page=page,
                site=_PinnedSite(parts.netloc),
                protocol=parts.scheme,
            )
        return super().get_urls(page=page, site=site, protocol=protocol)


class StaticSitemap(PinnedOriginSitemap):
    """Static pages that should stay discoverable regardless of catalog size."""

    def items(self):
        return [
            ('index', 1.0, 'daily'),
            ('products:list', 0.9, 'daily'),
            ('AboutUs_Module:about', 0.5, 'monthly'),
            ('contact', 0.5, 'monthly'),
        ]

    def location(self, item):
        return reverse(item[0])

    def priority(self, item):
        return item[1]

    def changefreq(self, item):
        return item[2]
