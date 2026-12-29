"""Guard tests for the derived storefront assets.

``tools/build_assets.py`` builds the delivery artefacts from the hand-written
CSS/JS sources:

* ``static/assets/css/ario.bundle.min.css`` - minified cascade bundle;
* ``static/assets/js/ar.min.js`` / ``ar-motion.min.js`` - minified scripts;
* ``templates/shared/_critical_css.html`` - above-the-fold CSS inlined in the
  document head.

If a source changes without a rebuild these tests fail, so a stale bundle or
critical stylesheet cannot be deployed by accident.
"""
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from tools.build_assets import (
    BUNDLE_NAME,
    CRITICAL_MARKER,
    CRITICAL_FILE,
    CSS_DIR,
    JS_DIR,
    JS_SOURCES,
    css_bundle_hash,
    critical_hash,
    js_source_hash,
)

ROOT = Path(settings.BASE_DIR)
STYLE_TPL = ROOT / 'templates' / 'shared' / 'style.html'
SCRIPT_TPL = ROOT / 'templates' / 'shared' / 'script.html'
SW_JS = ROOT / 'static' / 'sw.js'


class CssBundleTests(SimpleTestCase):
    def test_bundle_is_fresh(self):
        bundle = (CSS_DIR / BUNDLE_NAME).read_text(encoding='utf-8')
        self.assertIn(f'src-sha256:{css_bundle_hash()}', bundle[:200])
        self.assertGreater(len(bundle), 100_000)

    def test_bundle_keeps_cascade_and_theme_maps(self):
        bundle = (CSS_DIR / BUNDLE_NAME).read_text(encoding='utf-8')
        # Theme token parity is what the design-system tests guard in sources;
        # the bundle must carry both maps as well.
        self.assertIn('@media (prefers-color-scheme:dark)', bundle)
        self.assertIn('[data-theme="dark"]', bundle)
        self.assertIn('@font-face', bundle)
        # No source comment may leak into the minified bundle (except banner).
        body = bundle.split('\n', 1)[1]
        self.assertNotIn('/*', body)


class CriticalCssTests(SimpleTestCase):
    def setUp(self):
        self.raw = CRITICAL_FILE.read_text(encoding='utf-8')
        self.css = self.raw.split('\n', 1)[1]

    def test_critical_is_fresh(self):
        self.assertIn(f'sha256:{critical_hash()}', self.raw[:200])

    def test_critical_uses_static_placeholders(self):
        # Relative url("../...") would resolve against the page URL once inlined;
        # placeholders are resolved by the {% critical_css %} tag instead.
        self.assertNotIn('url("../', self.css)
        self.assertIn('url("__AR_STATIC__assets/', self.css)
        self.assertNotIn('/static/assets/', self.css)
        self.assertIn('@font-face', self.css)
        self.assertIn('prefers-color-scheme', self.css)
        self.assertIn('prefers-reduced-motion', self.css)
        self.assertIn('@media', self.css)
        self.assertIn('@keyframes', self.css)

    def test_critical_tag_renders_inline_style_with_resolved_urls(self):
        from django.template import Context, Template
        out = Template('{% load asset_tags %}{% critical_css %}').render(Context())
        self.assertTrue(out.startswith('<style data-ar-critical="'))
        self.assertIn(f'data-ar-critical="{critical_hash()}"', out[:120])
        self.assertNotIn('__AR_STATIC__', out)
        self.assertIn('/static/assets/', out)
        self.assertIn('</style>', out)

    def test_critical_is_meaningfully_smaller_than_bundle(self):
        bundle = (CSS_DIR / BUNDLE_NAME).read_text(encoding='utf-8')
        self.assertLess(len(self.css), len(bundle) * 0.75)


class JsMinifyTests(SimpleTestCase):
    def test_minified_scripts_are_fresh(self):
        for name in JS_SOURCES:
            out = JS_DIR / name.replace('.js', '.min.js')
            text = out.read_text(encoding='utf-8')
            self.assertIn(f'src-sha256:{js_source_hash(name)}', text[:200])
            self.assertLess(len(text), len((JS_DIR / name).read_text(encoding='utf-8')))


class TemplateWiringTests(SimpleTestCase):
    def test_style_template_inlines_critical_and_loads_bundle_async(self):
        tpl = STYLE_TPL.read_text(encoding='utf-8')
        self.assertIn("{% load static asset_tags %}", tpl)
        self.assertIn('{% critical_css %}', tpl)
        self.assertIn('ario.bundle.min.css', tpl)
        # The full stylesheet is fetched as a preload and swapped in by the
        # nonce'd inline script, so it never blocks first paint.
        self.assertRegex(tpl, r'<link rel="preload" as="style" href="\{% static \'assets/css/ario\.bundle\.min\.css\' %\}[^"]*" data-ar-full-css>')
        self.assertIn('<noscript>', tpl)
        # Outside <noscript>, no blocking stylesheet link to the bundle may remain.
        without_noscript = re.sub(r'<noscript>.*?</noscript>', '', tpl, flags=re.S)
        self.assertNotIn('rel="stylesheet"', without_noscript)
        self.assertIn('nonce="{{ request.csp_nonce }}"', tpl)
        # The seven source files must no longer be linked directly.
        for legacy in ('ar-glass.css', 'ar-pages.css', 'ar-components.css', 'ar-tokens.css'):
            self.assertNotIn(legacy, tpl)

    def test_style_template_renders_critical_css_once(self):
        # HTML comments still evaluate Django tags, so a literal {% critical_css %}
        # inside <!-- ... --> would inline the whole critical sheet twice.
        from django.template import Context, Template
        out = Template("{% include 'shared/style.html' %}").render(Context())
        self.assertEqual(out.count('<style'), 1)
        self.assertEqual(out.count(f'{CRITICAL_MARKER}="'), 1)

    def test_script_template_uses_minified_scripts(self):
        tpl = SCRIPT_TPL.read_text(encoding='utf-8')
        self.assertIn("assets/js/ar.min.js", tpl)
        self.assertIn("assets/js/ar-motion.min.js", tpl)
        self.assertNotIn("assets/js/ar.js", tpl)

    def test_home_hero_offers_800w_variant(self):
        home = (ROOT / 'Home_Module' / 'templates' / 'Home_Module' / 'index.html').read_text(encoding='utf-8')
        self.assertGreaterEqual(home.count('hero-model-800.webp'), 2)  # preload + img
        self.assertTrue((ROOT / 'static' / 'assets' / 'images' / 'glass' / 'hero-model-800.webp').is_file())


class ServiceWorkerTests(SimpleTestCase):
    def test_precache_list_points_at_existing_files(self):
        sw = SW_JS.read_text(encoding='utf-8')
        block = sw[sw.index('const STATIC_ASSETS = ['):]
        block = block[:block.index('];')]
        urls = re.findall(r"'(/static/[^']+)'", block)
        self.assertGreater(len(urls), 8)
        missing = [u for u in urls if not (ROOT / u.lstrip('/')).is_file()]
        self.assertEqual(missing, [])
        # The new delivery artefacts must be part of the offline shell.
        self.assertIn('/static/assets/css/ario.bundle.min.css', urls)
        self.assertIn('/static/assets/js/ar.min.js', urls)
        self.assertNotIn('/static/assets/css/ar-glass.css', urls)
