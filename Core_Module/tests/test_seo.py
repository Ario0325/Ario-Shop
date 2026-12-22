import json
import re
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from Core_Module.sitemaps import StaticSitemap
from Products_Module.models import Brand, Category, Product, ProductImage, ProductReview
from Products_Module.sitemaps import CategorySitemap, ProductSitemap

User = get_user_model()

SITE = 'https://shop.example.com'
PA_HOST = 'aryaabdishop.pythonanywhere.com'


def _json_ld_blocks(html):
    raw_blocks = re.findall(
        r'<script type="application/ld\+json">(.*?)</script>', html, re.S
    )
    return [json.loads(raw) for raw in raw_blocks]


def _by_type(html, type_name):
    for data in _json_ld_blocks(html):
        if isinstance(data, dict) and data.get('@type') == type_name:
            return data
    return None


class SeoTestBase(TestCase):
    def setUp(self):
        cache.clear()
        self.category = Category.objects.create(name='تیشرت', slug='tshirt')
        self.brand = Brand.objects.create(name='آریو', slug='ario')
        self.product = Product.objects.create(
            name='تیشرت نخی',
            slug='cotton-tee',
            category=self.category,
            brand=self.brand,
            description='تیشرت نخی خنک برای روزهای گرم.',
            price=Decimal('100000'),
            stock=5,
            is_available=True,
            is_active=True,
        )
        ProductImage.objects.create(product=self.product, image='products/tee.jpg', alt_text='تیشرت نخی')

    def tearDown(self):
        cache.clear()


class SitemapAndRobotsSeoTests(SeoTestBase):
    @override_settings(SITE_BASE_URL=SITE, CANONICAL_HOST_REDIRECT=False)
    def test_sitemap_urls_use_pinned_origin_even_on_other_hosts(self):
        response = self.client.get('/sitemap.xml', HTTP_HOST=PA_HOST)

        self.assertEqual(response.status_code, 200)
        body = response.content.decode('utf-8')
        locs = re.findall(r'<loc>(.*?)</loc>', body)
        self.assertTrue(locs)
        for loc in locs:
            self.assertTrue(loc.startswith(f'{SITE}/'), loc)
        self.assertNotIn(PA_HOST, body)
        self.assertNotIn('<loc>http://', body)
        self.assertIn(f'{SITE}{self.product.get_absolute_url()}', locs)
        self.assertIn(f'{SITE}{self.category.get_absolute_url()}', locs)

    @override_settings(SITE_BASE_URL=SITE)
    def test_each_sitemap_section_pins_origin(self):
        for sitemap_cls in (StaticSitemap, ProductSitemap, CategorySitemap):
            urls = sitemap_cls().get_urls(page=1, site=None, protocol='http')
            self.assertTrue(urls, sitemap_cls.__name__)
            for entry in urls:
                self.assertTrue(entry['location'].startswith(f'{SITE}/'), entry['location'])

    @override_settings(SITE_BASE_URL='')
    def test_sitemap_falls_back_to_request_origin_without_pinned_base(self):
        from types import SimpleNamespace

        request_site = SimpleNamespace(domain='fallback.example.com')
        urls = StaticSitemap().get_urls(page=1, site=request_site, protocol='https')
        self.assertTrue(urls)
        for entry in urls:
            self.assertTrue(
                entry['location'].startswith('https://fallback.example.com/'),
                entry['location'],
            )

    @override_settings(SITE_BASE_URL=SITE, CANONICAL_HOST_REDIRECT=False)
    def test_robots_txt_advertises_pinned_sitemap_and_blocks_private_areas(self):
        response = self.client.get('/robots.txt', HTTP_HOST=PA_HOST)

        self.assertEqual(response.status_code, 200)
        body = response.content.decode('utf-8')
        self.assertIn(f'Sitemap: {SITE}/sitemap.xml', body)
        for path in ('/admin/', '/accounts/', '/cart/', '/shop/suggest/'):
            self.assertIn(f'Disallow: {path}', body)


class CanonicalHostRedirectTests(SeoTestBase):
    HOSTS = ['shop.example.com', PA_HOST, 'testserver']
    COMMON = dict(
        ALLOWED_HOSTS=HOSTS,
        SITE_BASE_URL=SITE,
        CANONICAL_HOST_REDIRECT=True,
        SECURE_SSL_REDIRECT=False,
    )

    @override_settings(**COMMON)
    def test_other_host_gets_permanent_redirect_preserving_path_and_query(self):
        response = self.client.get('/shop/?page=2&sort=price_low', HTTP_HOST=PA_HOST)

        self.assertEqual(response.status_code, 301)
        self.assertEqual(response['Location'], f'{SITE}/shop/?page=2&sort=price_low')

    @override_settings(**COMMON)
    def test_canonical_host_is_served_normally(self):
        response = self.client.get('/robots.txt', HTTP_HOST='shop.example.com')

        self.assertEqual(response.status_code, 200)

    @override_settings(**COMMON)
    def test_post_on_other_host_is_not_redirected(self):
        response = self.client.post(
            reverse('accounts:login_register'),
            {'login': '1', 'username': 'nobody@example.com', 'password': 'wrong'},
            HTTP_HOST=PA_HOST,
        )

        self.assertEqual(response.status_code, 200)

    @override_settings(**dict(COMMON, CANONICAL_HOST_REDIRECT=False))
    def test_redirect_can_be_disabled(self):
        response = self.client.get('/robots.txt', HTTP_HOST=PA_HOST)

        self.assertEqual(response.status_code, 200)


class PageMetaSeoTests(SeoTestBase):
    @override_settings(SITE_BASE_URL=SITE)
    def test_home_page_meta_and_structured_data(self):
        response = self.client.get('/')
        html = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertIn('<html lang="fa-IR" dir="rtl">', html)
        self.assertRegex(html, r'<title>[^<]+</title>')
        self.assertRegex(html, r'<meta name="description" content="[^"]{50,}">')
        self.assertIn(f'<link rel="canonical" href="{SITE}/">', html)
        self.assertIn('<meta name="robots" content="index, follow">', html)
        self.assertEqual(len(re.findall(r'<h1[ >]', html)), 1)

        org = _by_type(html, 'Organization')
        website = _by_type(html, 'WebSite')
        self.assertIsNotNone(org)
        self.assertIsNotNone(website)
        self.assertEqual(org['url'], f'{SITE}/')
        self.assertTrue(org['logo'].startswith(SITE))
        self.assertEqual(website['inLanguage'], 'fa-IR')
        self.assertIn('potentialAction', website)
        self.assertIn(f'{SITE}/shop/search/?q=', website['potentialAction']['target']['urlTemplate'])

    @override_settings(SITE_BASE_URL=SITE)
    def test_product_page_meta_canonical_and_jsonld(self):
        reviewer = User.objects.create_user(
            username='r@example.com', email='r@example.com', password='StrongPass123!',
        )
        ProductReview.objects.create(
            product=self.product, user=reviewer, name='خریدار', email='r@example.com',
            rating=5, title='عالی', comment='خیلی خوب بود', is_approved=True,
        )

        response = self.client.get(
            self.product.get_absolute_url() + '?utm_source=newsletter&review_submitted=1'
        )
        html = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        canonical = f'{SITE}{self.product.get_absolute_url()}'
        self.assertIn(f'<link rel="canonical" href="{canonical}">', html)
        self.assertIn('<meta name="robots" content="index, follow">', html)
        self.assertIn('<meta property="og:type" content="product">', html)
        self.assertIn(f'<meta property="og:image" content="{SITE}/media/products/tee.jpg">', html)
        self.assertIn(f'<meta property="og:url" content="{canonical}">', html)
        self.assertEqual(len(re.findall(r'<h1[ >]', html)), 1)

        product_ld = _by_type(html, 'Product')
        self.assertIsNotNone(product_ld)
        self.assertEqual(product_ld['name'], self.product.name)
        self.assertEqual(product_ld['url'], canonical)
        self.assertEqual(product_ld['image'], [f'{SITE}/media/products/tee.jpg'])
        self.assertEqual(product_ld['brand'], {'@type': 'Brand', 'name': 'آریو'})
        # 100,000 Toman = 1,000,000 Rial
        self.assertEqual(product_ld['offers']['price'], '1000000')
        self.assertEqual(product_ld['offers']['priceCurrency'], 'IRR')
        self.assertEqual(product_ld['offers']['availability'], 'https://schema.org/InStock')
        self.assertEqual(product_ld['aggregateRating']['ratingValue'], 5.0)
        self.assertEqual(product_ld['aggregateRating']['reviewCount'], 1)

    @override_settings(SITE_BASE_URL=SITE)
    def test_out_of_stock_product_reports_out_of_stock(self):
        self.product.stock = 0
        self.product.is_available = False
        self.product.save(update_fields=['stock', 'is_available'])

        html = self.client.get(self.product.get_absolute_url()).content.decode('utf-8')

        product_ld = _by_type(html, 'Product')
        self.assertEqual(product_ld['offers']['availability'], 'https://schema.org/OutOfStock')

    @override_settings(SITE_BASE_URL=SITE)
    def test_jsonld_escapes_user_content(self):
        self.product.name = 'تیشرت </script><script>alert(1)</script>'
        self.product.save(update_fields=['name'])

        html = self.client.get(self.product.get_absolute_url()).content.decode('utf-8')

        self.assertNotIn('</script><script>alert(1)', html)
        self.assertEqual(_by_type(html, 'Product')['name'], self.product.name)

    @override_settings(SITE_BASE_URL=SITE)
    def test_search_results_are_noindex_with_clean_canonical(self):
        html = self.client.get('/shop/search/?q=تیشرت').content.decode('utf-8')

        self.assertIn('<meta name="robots" content="noindex, follow">', html)
        self.assertIn(f'<link rel="canonical" href="{SITE}/shop/search/">', html)

    @override_settings(SITE_BASE_URL=SITE)
    def test_filtered_listing_is_noindex_and_canonicalised(self):
        html = self.client.get('/shop/?brand=ario').content.decode('utf-8')

        self.assertIn('<meta name="robots" content="noindex, follow">', html)
        self.assertIn(f'<link rel="canonical" href="{SITE}/shop/">', html)

    @override_settings(SITE_BASE_URL=SITE)
    def test_category_page_uses_category_image_and_self_canonical(self):
        self.category.image = 'categories/tshirt.jpg'
        self.category.save(update_fields=['image'])

        html = self.client.get(self.category.get_absolute_url()).content.decode('utf-8')

        canonical = f'{SITE}{self.category.get_absolute_url()}'
        self.assertIn(f'<link rel="canonical" href="{canonical}">', html)
        self.assertIn('<meta name="robots" content="index, follow">', html)
        self.assertIn(f'<meta property="og:image" content="{SITE}/media/categories/tshirt.jpg">', html)
        self.assertIn('<meta property="og:image:alt" content="تیشرت">', html)
        self.assertIn('تیشرت | آریو شاپ', html)

    @override_settings(SITE_BASE_URL=SITE)
    def test_empty_category_is_noindex(self):
        empty = Category.objects.create(name='خالی', slug='empty-cat')

        html = self.client.get(empty.get_absolute_url()).content.decode('utf-8')

        self.assertIn('<meta name="robots" content="noindex, follow">', html)
        self.assertIn(
            f'<link rel="canonical" href="{SITE}{empty.get_absolute_url()}">', html
        )

    @override_settings(SITE_BASE_URL=SITE)
    def test_pagination_self_canonical_keeps_only_page_number(self):
        extra = [
            Product(
                name=f'محصول {i}', slug=f'extra-{i}', category=self.category,
                description='توضیح', price=Decimal('50000'), stock=3,
                is_available=True, is_active=True,
            )
            for i in range(14)
        ]
        Product.objects.bulk_create(extra)

        page2 = self.client.get('/shop/?page=2&sort=price_low').content.decode('utf-8')
        self.assertIn('<meta name="robots" content="index, follow">', page2)
        self.assertIn(f'<link rel="canonical" href="{SITE}/shop/?page=2">', page2)

        page1 = self.client.get('/shop/?page=1&sort=price_low').content.decode('utf-8')
        self.assertIn(f'<link rel="canonical" href="{SITE}/shop/">', page1)

    @override_settings(SITE_BASE_URL=SITE)
    def test_private_pages_are_noindex(self):
        login_html = self.client.get(reverse('accounts:login_register')).content.decode('utf-8')
        self.assertIn('<meta name="robots" content="noindex, follow">', login_html)

        cart_html = self.client.get(reverse('cart:empty')).content.decode('utf-8')
        self.assertIn('<meta name="robots" content="noindex, follow">', cart_html)

    @override_settings(SITE_BASE_URL=SITE, DEBUG=False)
    def test_custom_404_page_is_noindex(self):
        response = self.client.get('/this-page-does-not-exist/')

        self.assertEqual(response.status_code, 404)
        html = response.content.decode('utf-8')
        self.assertIn('<meta name="robots" content="noindex">', html)
