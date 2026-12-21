"""Small HTML post-processing template filters."""
import re

from django import template
from django.utils.safestring import mark_safe

register = template.Library()

_IFRAME_RE = re.compile(r'<iframe\b[^>]*>', re.IGNORECASE)
_TITLE_RE = re.compile(r'\btitle\s*=', re.IGNORECASE)
_LOADING_RE = re.compile(r'\bloading\s*=', re.IGNORECASE)

DEFAULT_IFRAME_TITLE = 'موقعیت آریو شاپ روی نقشه'


@register.filter
def ensure_iframe_title(html, title=DEFAULT_IFRAME_TITLE):
    """Add a title (and lazy loading) to embedded iframes that lack one.

    Admin-edited map embeds are pasted as raw HTML and usually come without a
    title, which fails WCAG 4.1.2 / axe ``frame-title``.
    """
    if not html:
        return ''
    safe_title = str(title).replace('"', '&quot;')

    def fix(match):
        tag = match.group(0)
        if not _TITLE_RE.search(tag):
            tag = tag[:-1] + f' title="{safe_title}">'
        if not _LOADING_RE.search(tag):
            tag = tag[:-1] + ' loading="lazy">'
        return tag

    return mark_safe(_IFRAME_RE.sub(fix, str(html)))
