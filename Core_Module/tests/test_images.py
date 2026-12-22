import io
import random
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from Core_Module.images import (
    MAX_BYTES,
    MAX_DIMENSION,
    format_size,
    name_for_format,
    optimize_image,
    optimize_image_bytes,
    optimize_uploaded_fields,
)
from Products_Module.models import Category, Product, ProductImage


def noisy_image(width, height, mode='RGB', fmt='JPEG', **save_kwargs):
    channels = {'RGB': 3, 'RGBA': 4, 'L': 1, 'CMYK': 4}[mode]
    data = random.Random(7).randbytes(width * height * channels)
    image = Image.frombytes(mode, (width, height), data)
    buffer = io.BytesIO()
    image.save(buffer, fmt, **save_kwargs)
    return buffer.getvalue()


def transparent_png(width=900, height=700):
    image = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    noise = Image.frombytes('RGBA', (width, height), random.Random(3).randbytes(width * height * 4))
    image.paste(noise, mask=Image.new('L', (width, height), 140))
    buffer = io.BytesIO()
    image.save(buffer, 'PNG')
    return buffer.getvalue()


def animated_gif(width=120, height=90, frames=3):
    images = [
        Image.frombytes('RGB', (width, height), random.Random(i).randbytes(width * height * 3))
        for i in range(frames)
    ]
    buffer = io.BytesIO()
    images[0].save(buffer, 'GIF', save_all=True, append_images=images[1:], duration=120, loop=0)
    return buffer.getvalue()


class OptimizeImageTests(SimpleTestCase):
    def test_large_jpeg_is_resized_and_brought_under_budget(self):
        original = noisy_image(2600, 1800, fmt='JPEG', quality=95)
        result = optimize_image(original)

        self.assertIsNotNone(result)
        optimized, image_format = result
        self.assertEqual(image_format, 'JPEG')
        self.assertLess(len(optimized), len(original))
        self.assertLessEqual(len(optimized), MAX_BYTES)
        with Image.open(io.BytesIO(optimized)) as out:
            self.assertEqual(out.format, 'JPEG')
            self.assertLessEqual(max(out.size), MAX_DIMENSION)
            self.assertAlmostEqual(out.width / out.height, 2600 / 1800, places=2)

    def test_opaque_png_is_converted_to_jpeg(self):
        original = noisy_image(1400, 1000, 'RGB', 'PNG')
        result = optimize_image(original)

        self.assertIsNotNone(result)
        optimized, image_format = result
        self.assertEqual(image_format, 'JPEG')
        self.assertLess(len(optimized), len(original))
        self.assertLessEqual(len(optimized), MAX_BYTES)

    def test_transparent_png_becomes_webp_with_alpha(self):
        original = transparent_png()
        result = optimize_image(original)

        self.assertIsNotNone(result)
        optimized, image_format = result
        self.assertEqual(image_format, 'WEBP')
        self.assertLess(len(optimized), len(original))
        with Image.open(io.BytesIO(optimized)) as out:
            self.assertEqual(out.format, 'WEBP')
            self.assertEqual(out.mode, 'RGBA')

    def test_palette_png_with_transparency_is_compressed(self):
        image = Image.frombytes('RGB', (1200, 900), random.Random(11).randbytes(1200 * 900 * 3))
        image = image.convert('P', palette=Image.Palette.ADAPTIVE, colors=64)
        image.info['transparency'] = 0
        buffer = io.BytesIO()
        image.save(buffer, 'PNG', transparency=0)
        original = buffer.getvalue()

        result = optimize_image(original)
        self.assertIsNotNone(result)
        optimized, image_format = result
        self.assertIn(image_format, ('WEBP', 'PNG'))
        self.assertLess(len(optimized), len(original))

    def test_other_formats_are_compressed(self):
        cases = [
            ('BMP', noisy_image(1000, 800, 'RGB', 'BMP')),
            ('TIFF', noisy_image(1000, 800, 'RGB', 'TIFF')),
            ('GIF', noisy_image(900, 700, 'RGB', 'GIF')),
            ('WEBP', noisy_image(1500, 1100, 'RGB', 'WEBP', quality=95)),
        ]
        for label, original in cases:
            with self.subTest(format=label):
                result = optimize_image(original)
                self.assertIsNotNone(result, f'{label} should be compressed')
                optimized, image_format = result
                self.assertLess(len(optimized), len(original))
                self.assertLessEqual(len(optimized), MAX_BYTES)
                self.assertIn(image_format, ('JPEG', 'WEBP'))

    def test_animated_gif_is_left_untouched(self):
        self.assertIsNone(optimize_image(animated_gif()))

    def test_already_small_image_is_not_inflated(self):
        tiny = noisy_image(64, 64, fmt='JPEG', quality=40)
        result = optimize_image(tiny)
        if result is not None:
            self.assertLess(len(result[0]), len(tiny))

    def test_keep_format_preserves_png_for_in_place_optimisation(self):
        original = noisy_image(1400, 1000, 'RGB', 'PNG')
        result = optimize_image(original, keep_format=True)
        self.assertIsNotNone(result)
        self.assertEqual(result[1], 'PNG')

    def test_invalid_bytes_return_none(self):
        self.assertIsNone(optimize_image(b'not an image'))
        self.assertIsNone(optimize_image_bytes(b'still not an image'))

    def test_name_for_format_swaps_extension(self):
        self.assertEqual(name_for_format('Banner.PNG', 'JPEG'), 'Banner.jpg')
        self.assertEqual(name_for_format('photo.jpeg', 'WEBP'), 'photo.webp')
        self.assertEqual(name_for_format('logo.png', 'PNG'), 'logo.png')
        self.assertEqual(name_for_format('', 'JPEG'), 'image.jpg')

    def test_format_size(self):
        self.assertEqual(format_size(184 * 1024), '184 KB')
        self.assertEqual(format_size(int(2.4 * 1024 * 1024)), '2.4 MB')
        self.assertEqual(format_size(120), '1 KB')
        self.assertEqual(format_size(None), '—')


class OptimizeFieldTests(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.override = override_settings(MEDIA_ROOT=self.tmp.name)
        self.override.enable()
        self.addCleanup(self.override.disable)
        self.category = Category.objects.create(name='کتگوری تست', slug='test-cat')
        self.product = Product.objects.create(
            name='محصول تست', slug='test-product', category=self.category,
            description='توضیح', price=1000, stock=3,
        )

    def test_uploaded_field_is_compressed_and_renamed(self):
        original = noisy_image(1600, 1100, 'RGB', 'PNG')
        instance = ProductImage(product=self.product, alt_text='x')
        instance.image = SimpleUploadedFile('Banner.PNG', original, content_type='image/png')

        savings = optimize_uploaded_fields(instance, 'image')

        self.assertEqual(len(savings), 1)
        self.assertEqual(instance.image.name, 'Banner.jpg')
        self.assertFalse(instance.image._committed)
        self.assertEqual(instance._ario_image_savings[0][1], len(original))
        self.assertLess(instance._ario_image_savings[0][2], len(original))

        instance.save()
        saved = instance.image.path
        self.assertTrue(saved.endswith('Banner.jpg'))
        with open(saved, 'rb') as handle:
            self.assertEqual(Image.open(handle).format, 'JPEG')
        self.assertLess(instance.image.size, len(original))


class AdminUploadCompressionTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.media_override = override_settings(MEDIA_ROOT=cls.tmp.name)
        cls.media_override.enable()

    @classmethod
    def tearDownClass(cls):
        cls.media_override.disable()
        cls.tmp.cleanup()
        super().tearDownClass()

    def setUp(self):
        user_model = get_user_model()
        self.admin = user_model.objects.create_superuser('imgadmin', 'img@example.com', 'pass12345')
        self.client.force_login(self.admin)
        self.category = Category.objects.create(name='کتگوری ادمین', slug='admin-cat')
        self.product = Product.objects.create(
            name='محصول ادمین', slug='admin-product', category=self.category,
            description='توضیح', price=2500, stock=4,
        )

    def test_admin_add_view_compresses_png_upload_and_reports_it(self):
        original = noisy_image(1500, 1000, 'RGB', 'PNG')
        upload = SimpleUploadedFile('banner.png', original, content_type='image/png')
        response = self.client.post(
            reverse('admin:Products_Module_productimage_add'),
            {'product': self.product.pk, 'alt_text': 'از پنل', 'order': '0', 'image': upload},
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        obj = ProductImage.objects.get(alt_text='از پنل')
        self.assertTrue(obj.image.name.endswith('.jpg'))
        self.assertLess(obj.image.size, len(original))
        self.assertLessEqual(obj.image.size, MAX_BYTES)
        messages = [str(message) for message in response.context['messages']]
        self.assertTrue(any('فشرده شد' in message for message in messages), messages)

    def test_inline_upload_on_product_form_is_compressed(self):
        original = noisy_image(1500, 1000, 'RGB', 'PNG')
        upload = SimpleUploadedFile('inline.png', original, content_type='image/png')
        data = {
            'name': self.product.name,
            'slug': self.product.slug,
            'category': self.category.pk,
            'brand': '',
            'label': '',
            'description': 'توضیح',
            'full_description': '',
            'additional_info': '',
            'shipping_info': '',
            'price': '2500',
            'old_price': '',
            'stock': '4',
            'is_available': 'on',
            'is_active': 'on',
            'images-TOTAL_FORMS': '1',
            'images-INITIAL_FORMS': '0',
            'images-MIN_NUM_FORMS': '0',
            'images-MAX_NUM_FORMS': '1000',
            'images-0-image': upload,
            'images-0-alt_text': 'اینلاین',
            'images-0-order': '0',
            'colors-TOTAL_FORMS': '0',
            'colors-INITIAL_FORMS': '0',
            'colors-MIN_NUM_FORMS': '0',
            'colors-MAX_NUM_FORMS': '1000',
            'sizes-TOTAL_FORMS': '0',
            'sizes-INITIAL_FORMS': '0',
            'sizes-MIN_NUM_FORMS': '0',
            'sizes-MAX_NUM_FORMS': '1000',
        }
        response = self.client.post(
            reverse('admin:Products_Module_product_change', args=[self.product.pk]),
            data,
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        obj = ProductImage.objects.get(alt_text='اینلاین')
        self.assertTrue(obj.image.name.endswith('.jpg'))
        self.assertLess(obj.image.size, len(original))
        messages = [str(message) for message in response.context['messages']]
        self.assertTrue(any('فشرده شد' in message for message in messages), messages)

    def test_admin_about_page_upload_is_compressed(self):
        from AboutUs_Module.models import AboutPage

        original = transparent_png(900, 700)
        upload = SimpleUploadedFile('team.png', original, content_type='image/png')
        page = AboutPage.objects.create(pk=1)
        response = self.client.post(
            reverse('admin:AboutUs_Module_aboutpage_change', args=[page.pk]),
            {
                'vision_title': 'v', 'vision_description': 'd',
                'mission_title': 'm', 'mission_description': 'd',
                'who_we_are_title': 't', 'who_we_are_subtitle': 's', 'who_we_are_description': 'd',
                'who_we_are_image_front': upload,
                'brands_title': 'b', 'brands_description': 'd',
                'team_title': 't', 'testimonials_title': 't',
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        page.refresh_from_db()
        self.assertTrue(page.who_we_are_image_front.name.endswith('.webp'))
        self.assertLess(page.who_we_are_image_front.size, len(original))
