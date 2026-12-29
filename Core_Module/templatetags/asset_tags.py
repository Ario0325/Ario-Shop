"""Template tags for the derived storefront assets."""
import re
from functools import lru_cache
from pathlib import Path

from django import template
from django.conf import settings
from django.contrib.staticfiles.storage import staticfiles_storage
from django.utils.safestring import mark_safe

register = template.Library()

CRITICAL_FILE = Path(settings.BASE_DIR) / 'templates' / 'shared' / 'ar-critical.css'
_HEADER_RE = re.compile(r'sha256:([0-9a-f]+)\s+assets:([0-9a-f]+)')
_STATIC_RE = re.compile(r'__AR_STATIC__([A-Za-z0-9_./-]+)')


@lru_cache(maxsize=4)
def _render_critical(mtime_ns: int) -> str:
    """Inline the critical CSS with asset URLs resolved through the
    staticfiles storage (hashed in production, plain in development)."""
    raw = CRITICAL_FILE.read_text(encoding='utf-8')
    header, _, css = raw.partition('\n')
    match = _HEADER_RE.search(header)
    if not match:
        raise template.TemplateSyntaxError('ar-critical.css header is malformed')
    digest, assets = match.group(1), match.group(2)

    def _resolve(m):
        path = m.group(1)
        url = staticfiles_storage.url(path)
        # Hashed (production) URLs are already immutable and match the
        # rewritten url() references inside the bundle, so no cache-busting
        # query may be appended or the font/image would be fetched twice.
        if url == settings.STATIC_URL + path:
            return f'{url}?v={assets}'
        return url

    css = _STATIC_RE.sub(_resolve, css)
    return f'<style data-ar-critical="{digest}">{css}</style>'


@register.simple_tag
def critical_css():
    return mark_safe(_render_critical(CRITICAL_FILE.stat().st_mtime_ns))
