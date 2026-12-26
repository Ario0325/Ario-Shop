"""Small HTML post-processing template filters (allowlist-sanitized)."""
import re
from html.parser import HTMLParser
from urllib.parse import urlsplit

from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()

DEFAULT_IFRAME_TITLE = 'موقعیت آریو شاپ روی نقشه'

# Keep in sync with ``frame-src`` in Core_Module.middleware.STOREFRONT_CSP.
ALLOWED_MAP_HOSTS = {'www.google.com', 'maps.google.com'}
_DIMENSION_RE = re.compile(r'^\d{1,4}%?$')
_BORDER_ZERO_RE = re.compile(r'^border\s*:\s*0(?:px)?\s*;?$', re.IGNORECASE)


class _MapIframeSanitizer(HTMLParser):
    """Rebuilds only a single Google Maps <iframe> with safe attributes.

    Strips scripts, event handlers, srcdoc, forms, stylesheets and every non-iframe
    tag instead of trusting admin-pasted HTML verbatim.
    """

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.iframe = None

    def handle_starttag(self, tag, attrs):
        self._consider(tag, attrs)

    def handle_startendtag(self, tag, attrs):
        self._consider(tag, attrs)

    def _consider(self, tag, attrs):
        if self.iframe is not None or tag.lower() != 'iframe':
            return
        attr_map = {}
        for key, value in attrs:
            if key and value is not None and key.lower() not in attr_map:
                attr_map[key.lower()] = value

        src = (attr_map.get('src') or '').strip()
        try:
            parts = urlsplit(src)
        except ValueError:
            return
        if parts.scheme != 'https' or (parts.hostname or '').lower() not in ALLOWED_MAP_HOSTS:
            return

        title = (attr_map.get('title') or '').strip() or DEFAULT_IFRAME_TITLE
        width = attr_map.get('width', '').strip()
        height = attr_map.get('height', '').strip()
        style = attr_map.get('style', '').strip()

        out = ['<iframe']
        out.append(f' title="{escape(title)}"')
        out.append(' loading="lazy"')
        out.append(f' src="{escape(src)}"')
        out.append(f' width="{escape(width if _DIMENSION_RE.match(width) else "100%")}"')
        out.append(f' height="{escape(height if _DIMENSION_RE.match(height) else "450")}"')
        if _BORDER_ZERO_RE.match(style):
            out.append(' style="border:0;"')
        out.append(' allowfullscreen=""')
        out.append(' referrerpolicy="no-referrer-when-downgrade"></iframe>')
        self.iframe = ''.join(out)


@register.filter
def ensure_iframe_title(html, title=DEFAULT_IFRAME_TITLE):
    """Sanitize an admin-pasted map embed down to a safe Google Maps iframe.

    Returns a trusted SafeString built exclusively from validated attributes
    (all values HTML-escaped) or ``''`` when no permitted map iframe is present.
    ``title`` parameter is kept for backwards-compatible filter signature.
    """
    if not html:
        return ''
    parser = _MapIframeSanitizer()
    try:
        parser.feed(str(html))
        parser.close()
    except Exception:  # noqa: BLE001 - malformed HTML must fail closed
        return ''
    return mark_safe(parser.iframe or '')
