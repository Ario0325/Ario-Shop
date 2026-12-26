"""Guard tests for the design-system source files (static/assets).

The CSS is hand-written (no build step), so these tests keep the token maps
and the accessibility/performance invariants honest:

* the system-dark map must define exactly the same tokens as [data-theme="dark"];
* no visible text may be smaller than the --fs-2xs token (icons excepted);
* the preloader must never hide the page content (LCP);
* product-card reveal must not start at opacity 0 (LCP + no-JS resilience).
"""
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

CSS_DIR = Path(settings.BASE_DIR) / 'static' / 'assets' / 'css'
TOKENS = (CSS_DIR / 'ar-tokens.css').read_text(encoding='utf-8')
COMPONENTS = (CSS_DIR / 'ar-components.css').read_text(encoding='utf-8')
MOTION = (CSS_DIR / 'ar-motion.css').read_text(encoding='utf-8')

_RULE_RE = re.compile(r'([^{}]+)\{([^{}]*)\}')
_FONT_RE = re.compile(r'font-size\s*:\s*([0-9]*\.?[0-9]+)(rem|px|em)')
# Selectors that size a glyph/icon rather than readable text.
_ICON_SELECTOR_RE = re.compile(r'::before|::after|(^|[\s>+~])i($|[\s:.>])|icon|caret|dot|chip__x', re.I)


def _custom_props(body):
    return {k: ' '.join(v.split()) for k, v in re.findall(r'(--[\w-]+)\s*:\s*([^;]+);', body)}


def _block_after(source, marker):
    """Return the body of the first `{...}` block following ``marker``."""
    start = source.index(marker)
    open_at = source.index('{', start)
    depth = 0
    for pos in range(open_at, len(source)):
        char = source[pos]
        if char == '{':
            depth += 1
        elif char == '}':
            depth -= 1
            if depth == 0:
                return source[open_at + 1:pos]
    raise AssertionError(f'unbalanced block after {marker!r}')


def _iter_rules(source):
    for selector, body in _RULE_RE.findall(source):
        yield ' '.join(selector.split()), body


class ThemeTokenParityTests(SimpleTestCase):
    def test_system_dark_map_matches_explicit_dark_theme(self):
        explicit = _custom_props(_block_after(TOKENS, '[data-theme="dark"]'))
        system = _custom_props(_block_after(TOKENS, '@media (prefers-color-scheme: dark)'))
        self.assertGreater(len(explicit), 30)
        self.assertEqual(
            sorted(set(explicit) - set(system)), [],
            'tokens missing from the prefers-color-scheme dark map',
        )
        self.assertEqual(
            sorted(set(system) - set(explicit)), [],
            'tokens present only in the prefers-color-scheme dark map',
        )
        mismatched = {k: (explicit[k], system[k]) for k in explicit if explicit[k] != system[k]}
        self.assertEqual(mismatched, {})

    def test_minimum_type_token_is_defined(self):
        match = re.search(r'--fs-2xs\s*:\s*([^;]+);', TOKENS)
        self.assertIsNotNone(match)
        self.assertEqual(match.group(1).strip(), '0.6875rem')

    def test_compact_header_offset_is_scoped_to_consumers(self):
        # Changing an inherited custom property on <html> invalidates style for
        # the whole tree on every scroll toggle; it must stay scoped.
        self.assertNotIn('html.is-hdr-compact { --hdr-offset', TOKENS)
        self.assertIn('html.is-hdr-compact .ar-filters', TOKENS)


class TypographyFloorTests(SimpleTestCase):
    def test_no_visible_text_below_fs_2xs(self):
        offenders = []
        for path in sorted(CSS_DIR.glob('*.css')):
            for selector, body in _iter_rules(path.read_text(encoding='utf-8')):
                if _ICON_SELECTOR_RE.search(selector):
                    continue
                for value, unit in _FONT_RE.findall(body):
                    size = float(value) * {'rem': 16, 'em': 15, 'px': 1}[unit]
                    if size < 11:
                        offenders.append((path.name, selector[:70], f'{value}{unit}'))
        self.assertEqual(offenders, [])


class PerfInvariantTests(SimpleTestCase):
    def test_preloader_does_not_hide_page_content(self):
        self.assertNotIn('html.is-preloading .ar-page-content', COMPONENTS)
        self.assertNotIn('html.is-preloading .ar-header', COMPONENTS)
        self.assertNotIn('html.is-preloading body { overflow: hidden', COMPONENTS)

    def test_page_content_is_not_faded_in(self):
        core = (CSS_DIR / 'ar-core.css').read_text(encoding='utf-8')
        for selector, body in _iter_rules(core):
            if selector == '.ar-page-content':
                self.assertNotIn('animation: arFadeUp', body)

    def test_reveal_rules_never_start_at_opacity_zero(self):
        core = (CSS_DIR / 'ar-core.css').read_text(encoding='utf-8')
        for source in (core, MOTION):
            for selector, body in _iter_rules(source):
                if '[data-ar-reveal]' in selector or '[data-ar-reveal="product"]' in selector:
                    self.assertNotIn('opacity: 0', body, selector)
        keyframes = _block_after(MOTION, '@keyframes arCardIn')
        self.assertNotIn('opacity', keyframes)

    def test_reduced_motion_is_honoured(self):
        core = (CSS_DIR / 'ar-core.css').read_text(encoding='utf-8')
        for source in (core, COMPONENTS, MOTION):
            self.assertIn('prefers-reduced-motion', source)


class DarkContrastAndRtlHotfixTests(SimpleTestCase):
    """Guard the L21 dark-card ink and RTL mobile heading alignment fixes."""

    def setUp(self):
        self.glass = (CSS_DIR / 'ar-glass.css').read_text(encoding='utf-8')
        self.assertIn('L21. Dark-theme card ink contrast', self.glass)
        self.hotfix = self.glass[self.glass.index('L21. Dark-theme card ink contrast'):]

    def test_dark_product_text_uses_light_tokens_not_paper_ink(self):
        for selector in ('.product-title a', '.new-price'):
            body = _block_after(self.hotfix, f'[data-theme="dark"] .ar-product {selector}')
            self.assertNotIn('var(--ink)', body)
            self.assertIn('#f', body.lower())
        old_body = _block_after(self.hotfix, '[data-theme="dark"] .ar-product .old-price')
        self.assertIn('#bcada4', old_body)

    def test_l21_overrides_mobile_flex_end_on_section_head(self):
        last_flex_end = self.glass.rindex('.ar-section-head { margin-bottom: 16px; align-items: flex-end;')
        self.assertGreater(self.glass.index('L21. Dark-theme card ink contrast'), last_flex_end)
        mobile_pos = self.hotfix.rindex('@media (max-width: 768px)')
        body = _block_after(self.hotfix[mobile_pos:], '.ar-section-head')
        self.assertIn('align-items: flex-start', body)
        self.assertIn('flex-direction: column', body)

    def test_dark_mobile_toolbar_filter_button_has_light_text(self):
        body = _block_after(self.hotfix, '[data-theme="dark"] .ar-toolbar .ar-btn--outline')
        self.assertIn('color: #fbf5ee !important', body)
        tb_body = _block_after(self.hotfix, '[data-theme="dark"] .ar-toolbar {')
        self.assertIn('!important', tb_body)
