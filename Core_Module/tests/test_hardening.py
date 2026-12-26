"""Regression tests for architecture, security, SEO and speed hardening (2026-12-26)."""
import json
import re
import warnings
from io import BytesIO
from urllib.parse import parse_qs, urlparse
from unittest import mock

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.http import HttpResponse
from django.test import RequestFactory, TestCase
from PIL import Image

from Cart_Module.views import cart_context
from Contact_Module.models import ContactInfo
from Core_Module.context_processors import site_settings
from Core_Module.images import validate_image_file
from Core_Module.middleware import SecurityHeadersMiddleware
from Core_Module.templatetags.html_tags import ensure_iframe_title
from Menu_Module.context_processors import menu_items
from Menu_Module.models import MenuItem, is_safe_menu_url
from Products_Module.context_processors import navbar_categories
from Products_Module.models import Category, Product, ProductColor


class HardeningBase(TestCase):
    def setUp(self):
        cache.clear()


class MenuUrlSecurityTests(HardeningBase):
    def test_javascript_and_data_and_protocol_relative_urls_rejected(self):
        for bad in (
            'javascript:alert(1)',
            '  JaVaScRiPt:alert(1)',
            'data:text/html;base64,PHNjcmlwdD4=',
            'vbscript:msgbox(1)',
            '//evil.example.com/phish',
            '/\\evil.example.com',
            'java\tscript:alert(1)',
            'ftp://example.com/file',
        ):
            self.assertFalse(is_safe_menu_url(bad), bad)
            item = MenuItem(title='تست', url=bad)
            self.assertEqual(item.resolved_url, '#', bad)
            with self.assertRaises(ValidationError):
                item.full_clean()

    def test_safe_urls_and_legacy_mapping_kept(self):
        self.assertEqual(MenuItem(url='/products/').resolved_url, '/shop/')
        self.assertEqual(MenuItem(url='/shop/?sort=date').resolved_url, '/shop/?sort=date')
        self.assertEqual(MenuItem(url='https://example.com/x').resolved_url, 'https://example.com/x')
        self.assertEqual(MenuItem(url='#').resolved_url, '#')

    def test_menu_item_cannot_be_its_own_parent(self):
        item = MenuItem.objects.create(title='منو', url='/shop/')
        item.parent = item
        with self.assertRaises(ValidationError):
            item.clean()

    def test_drawer_does_not_render_inactive_child_categories(self):
        parent = Category.objects.create(name='دسته والد', slug='parent-cat', is_active=True)
        active_child = Category.objects.create(name='فعال', slug='active-child', parent=parent, is_active=True)
        Category.objects.create(name='مخفی', slug='hidden-child', parent=parent, is_active=False)

        request = RequestFactory().get('/')
        cats = navbar_categories(request)['navbar_categories']
        target = next(c for c in cats if c.pk == parent.pk)
        self.assertEqual([c.slug for c in target.children.all()], ['active-child'])

        html = self.client.get('/').content.decode('utf-8')
        self.assertIn(active_child.get_absolute_url(), html)
        self.assertNotIn('/shop/category/hidden-child/', html)


class MapEmbedSanitizerTests(HardeningBase):
    def test_strips_scripts_events_srcdoc_and_disallowed_tags(self):
        raw = (
            '<script>alert(1)</script>'
            '<iframe src="https://www.google.com/maps/embed?pb=abc" title="نقشه آریو" '
            'onload="evil()" srcdoc="<script>alert(2)</script>" style="color:red;background:url(javascript:1)"></iframe>'
            '<div onclick="evil()">overlay</div>'
        )
        out = str(ensure_iframe_title(raw))
        self.assertIn('<iframe', out)
        self.assertIn('src="https://www.google.com/maps/embed?pb=abc"', out)
        self.assertIn('title="نقشه آریو"', out)
        self.assertIn('loading="lazy"', out)
        self.assertIn('allowfullscreen', out)
        for forbidden in ('<script', 'onload=', 'srcdoc=', '<div', 'color:red', 'javascript:'):
            self.assertNotIn(forbidden, out)

    def test_rejects_non_google_map_hosts_and_non_https(self):
        for bad_src in ('https://evil.example.com/map', 'http://www.google.com/maps/embed'):
            self.assertEqual(str(ensure_iframe_title(f'<iframe src="{bad_src}"></iframe>')), '')

    def test_real_google_maps_embed_keeps_size_and_border_zero(self):
        raw = '<iframe src="https://www.google.com/maps/embed?pb=xyz" width="100%" height="450" style="border:0;" allowfullscreen=""></iframe>'
        out = str(ensure_iframe_title(raw))
        self.assertIn('width="100%"', out)
        self.assertIn('height="450"', out)
        self.assertIn('style="border:0;"', out)
        self.assertIn('title="موقعیت آریو شاپ روی نقشه"', out)

    def test_contact_page_renders_sanitized_iframe(self):
        ContactInfo.objects.all().delete()
        ContactInfo.objects.create(
            office_address='تهران، خیابان ولیعصر',
            email='info@example.com',
            phone1='02188990011',
            map_embed='<iframe src="https://www.google.com/maps/embed?pb=1" onerror="alert(1)"></iframe><script>x</script>',
            is_active=True,
        )
        html = self.client.get('/Contact_us/').content.decode('utf-8')
        self.assertIn('https://www.google.com/maps/embed?pb=1', html)
        self.assertNotIn('onerror=', html)


class RateLimitAndMethodTests(HardeningBase):
    def test_discount_apply_requires_post(self):
        resp = self.client.get('/cart/discount/apply/')
        self.assertEqual(resp.status_code, 405)

    def test_guest_ratelimit_buckets_are_per_ip_not_shared(self):
        # Anonymous hits previously all shared key "None" when key='user' was used.
        for _ in range(12):
            self.client.post('/cart/discount/apply/', {'code': 'X'}, REMOTE_ADDR='203.0.113.10', raise_request_exception=False)
        blocked = self.client.post('/cart/discount/apply/', {'code': 'X'}, REMOTE_ADDR='203.0.113.10', raise_request_exception=False)
        self.assertIn(blocked.status_code, (403, 429))

        other_ip = self.client.post('/cart/discount/apply/', {'code': 'X'}, REMOTE_ADDR='198.51.100.20', raise_request_exception=False)
        self.assertEqual(other_ip.status_code, 302)  # redirected to login, not rate-limited

    def test_search_query_length_bounded_and_noindex(self):
        resp = self.client.get('/shop/search/', {'q': 'ک' * 500})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.context['query']), 80)
        self.assertIn('noindex', resp.context['seo_robots'])

    def test_suggest_search_url_encodes_special_chars(self):
        q = 'کفش & چرم "جدید"'
        data = self.client.get('/shop/suggest/', {'q': q}).json()
        parsed = urlparse(data['search_url'])
        self.assertEqual(parse_qs(parsed.query)['q'], [q])


class DataIntegrityAndImageTests(HardeningBase):
    def test_category_delete_protected_when_products_or_children_exist(self):
        parent = Category.objects.create(name='والد', slug='parent-prot')
        child = Category.objects.create(name='فرزند', slug='child-prot', parent=parent)
        Product.objects.create(
            name='کالا', slug='protected-prod', category=child,
            description='توضیح', price=100000, stock=5,
        )
        with self.assertRaises(ProtectedError):
            child.delete()
        with self.assertRaises(ProtectedError):
            parent.delete()

    def test_negative_stock_rejected_by_validator_and_db_constraint(self):
        cat = Category.objects.create(name='دسته انبار', slug='stock-cat')
        p = Product(name='انبار', slug='stock-p', category=cat, description='x', price=1000, stock=-1)
        with self.assertRaises(ValidationError):
            p.full_clean(exclude=['slug'])
        with self.assertRaises(IntegrityError), transaction.atomic():
            Product.objects.create(
                name='منفی', slug='stock-neg', category=cat,
                description='x', price=1000, stock=-1,
            )

    def test_image_upload_validator_checks_size_pixels_and_rewinds(self):
        buf = BytesIO()
        Image.new('RGB', (20, 10), color=(120, 30, 60)).save(buf, format='PNG')
        data = buf.getvalue()

        def make_upload():
            bio = BytesIO(data)
            bio.size = len(data)
            return bio

        # Valid file passes and stream is rewound for Django storage
        upload = make_upload()
        upload.seek(5)
        validate_image_file(upload)
        self.assertEqual(upload.tell(), 0)

        # Oversize bytes rejected before decoding
        with mock.patch('Core_Module.images.MAX_UPLOAD_IMAGE_BYTES', 10):
            with self.assertRaises(ValidationError):
                validate_image_file(make_upload())

        # Too many pixels rejected via header dimensions
        with mock.patch('Core_Module.images.MAX_INPUT_PIXELS', 100):
            with self.assertRaises(ValidationError):
                validate_image_file(make_upload())

        # Non-image bytes rejected cleanly
        bad = BytesIO(b'not-an-image')
        bad.size = 12
        with self.assertRaises(ValidationError):
            validate_image_file(bad)

    def test_cache_invalidation_clears_colors_facets_and_contact(self):
        cat = Category.objects.create(name='دسته کش', slug='cache-cat')
        p = Product.objects.create(name='کالای کش', slug='cache-p', category=cat, description='x', price=1000, stock=2)
        ProductColor.objects.create(product=p, name='زرشکی', code='#7b1e3a')

        self.client.get('/shop/')
        self.assertIsNotNone(cache.get('active_colors_facet_v2'))
        p.save()
        self.assertIsNone(cache.get('active_colors_facet_v2'))

        ContactInfo.objects.all().delete()
        info = ContactInfo.objects.create(
            office_address='آدرس', email='a@b.com', phone1='02111111111', map_embed='', is_active=True
        )
        self.client.get('/Contact_us/')
        self.assertIsNotNone(cache.get('contact_info_active'))
        info.phone1 = '02199999999'
        info.save()
        self.assertIsNone(cache.get('contact_info_active'))


class ReviewAndSeoTests(HardeningBase):
    def setUp(self):
        super().setUp()
        self.cat = Category.objects.create(name='دسته نظر', slug='review-cat')
        self.product = Product.objects.create(
            name='محصول نظر', slug='review-prod', category=self.cat,
            description='توضیح محصول برای نظرات', price=150000, stock=5, is_available=True, is_active=True,
        )

    def _payload(self):
        return {
            'submit_review': '1',
            'name': 'مهمان خریدار',
            'email': 'guest.review@example.com',
            'rating': '4',
            'title': 'کیفیت خوب',
            'comment': 'متن نظر مهمان',
        }

    def test_guest_review_is_saved_as_unapproved(self):
        resp = self.client.post(self.product.get_absolute_url(), self._payload())
        self.assertEqual(resp.status_code, 302)
        self.assertIn('review_submitted=1', resp.url)
        review = self.product.reviews.get(email='guest.review@example.com')
        self.assertIsNone(review.user)
        self.assertFalse(review.is_approved)

    def test_review_cooldown_re_renders_without_fake_success_param(self):
        self.client.post(self.product.get_absolute_url(), self._payload())
        before = self.product.reviews.count()
        resp = self.client.post(self.product.get_absolute_url(), self._payload())
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(self.product.reviews.count(), before)
        self.assertEqual(resp.context['review_form']['name'].value(), 'مهمان خریدار')

    def test_itemlist_jsonld_only_on_indexable_catalog_pages(self):
        shop_html = self.client.get('/shop/').content.decode('utf-8')
        blocks = [
            json.loads(b)
            for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', shop_html, re.S)
        ]
        types = [b.get('@type') for b in blocks]
        self.assertIn('ItemList', types)
        item_list = next(b for b in blocks if b.get('@type') == 'ItemList')
        self.assertTrue(item_list['itemListElement'])
        self.assertEqual(item_list['itemListElement'][0]['item']['offers']['priceCurrency'], 'IRR')

        pdp_html = self.client.get(self.product.get_absolute_url()).content.decode('utf-8')
        self.assertIn('"@type":"Product"', pdp_html)
        self.assertNotIn('"@type":"ItemList"', pdp_html)

        search_html = self.client.get('/shop/search/', {'q': 'محصول'}).content.decode('utf-8')
        self.assertNotIn('"@type":"ItemList"', search_html)

    def test_home_og_image_is_landscape_banner(self):
        html = self.client.get('/').content.decode('utf-8')
        self.assertIn('promo-editorial.webp', html.split('</head>')[0])


class AdminSpeedAndHeaderTests(HardeningBase):
    def test_storefront_context_processors_noop_on_admin_paths(self):
        request = RequestFactory().get('/admin/')
        request.user = mock.MagicMock(is_authenticated=False)
        self.assertEqual(site_settings(request), {})
        self.assertEqual(menu_items(request), {'main_menu_items': []})
        self.assertEqual(navbar_categories(request), {'navbar_categories': []})
        self.assertEqual(cart_context(request), {})

    def test_security_headers_on_html_admin_and_static(self):
        mw = SecurityHeadersMiddleware(lambda req: HttpResponse('ok'))

        html_resp = mw(RequestFactory().get('/shop/'))
        self.assertIn('Content-Security-Policy', html_resp.headers)
        self.assertIn('nonce-', html_resp.headers['Content-Security-Policy'])

        admin_resp = mw(RequestFactory().get('/admin/'))
        self.assertIn('Content-Security-Policy', admin_resp.headers)
        self.assertNotIn('unsafe-eval', admin_resp.headers['Content-Security-Policy'])

        static_resp = mw(RequestFactory().get('/static/assets/css/ar-tokens.css'))
        self.assertNotIn('Content-Security-Policy', static_resp.headers)
        self.assertEqual(static_resp.headers.get('Cross-Origin-Resource-Policy'), 'same-origin')

    def test_favicon_and_robots_txt_allow_canonical_crawling(self):
        fav = self.client.get('/favicon.ico')
        self.assertEqual(fav.status_code, 200)
        self.assertEqual(fav['Content-Type'], 'image/x-icon')

        robots = self.client.get('/robots.txt')
        self.assertEqual(robots.status_code, 200)
        self.assertNotIn('Disallow: /*?*sort=', robots.content.decode('utf-8'))
        self.assertIn('Sitemap: ', robots.content.decode('utf-8'))

    def test_suggest_cache_key_is_ascii_safe_for_memcached(self):
        from django.core.cache.backends.base import CacheKeyWarning
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            resp = self.client.get('/shop/suggest/', {'q': 'کفش & چرم "جدید"'})
        self.assertEqual(resp.status_code, 200)
        cache_warnings = [w for w in caught if issubclass(w.category, CacheKeyWarning)]
        self.assertEqual(cache_warnings, [])
