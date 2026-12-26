"""فشرده‌سازی تصاویر آپلودی و موجود در media با Pillow.

هر تصویر آپلودی (از پنل مدیریت یا هر فرم دیگری) پیش از ذخیره روی دیسک از این
مسیر عبور می‌کند:

* بزرگ‌ترین ضلع تا ``MAX_DIMENSION`` کوچک می‌شود و چرخش EXIF اعمال می‌شود.
* فرمت خروجی هوشمند انتخاب می‌شود: JPEG برای عکس‌های بدون شفافیت، WebP برای
  تصاویر دارای شفافیت (PNG/WebP/GIF) و WebP برای WebPهای اصلی. PNGهای سنگین
  (اسکرین‌شات، لوگو، عکس با پسوند png) به JPEG یا WebP تبدیل و پسوند فایل هم
  اصلاح می‌شود تا نوع محتوا با پسوند یکی باشد.
* کیفیت پله‌ای کم می‌شود و در صورت نیاز ابعاد کمی کوچک‌تر می‌شود تا حجم خروجی
  زیر ``MAX_BYTES`` برسد.
* اگر فشرده‌سازی نتیجه‌ای بهتر از فایل اصلی نداشته باشد، فایل اصلی دست‌نخورده
  می‌ماند (هیچ‌وقت حجم را بزرگ‌تر نمی‌کنیم).
"""
import logging
from io import BytesIO
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from PIL import Image, ImageOps, features

logger = logging.getLogger(__name__)

MAX_DIMENSION = 1600
JPEG_QUALITY = 82
WEBP_QUALITY = 82
MAX_BYTES = 300 * 1024
MIN_DIMENSION = 480
MAX_UPLOAD_IMAGE_BYTES = 15 * 1024 * 1024  # 15 MB file cap (checked before decode)
MAX_INPUT_PIXELS = 40_000_000  # 40 megapixels — blocks decompression bombs
# Pillow warns at MAX_IMAGE_PIXELS and raises DecompressionBombError at 2x.
Image.MAX_IMAGE_PIXELS = MAX_INPUT_PIXELS
QUALITY_STEPS = (82, 74, 66, 58, 50)
SUPPORTED_FORMATS = ('JPEG', 'PNG', 'WEBP', 'MPO', 'GIF', 'BMP', 'TIFF')

_EXTENSIONS = {'JPEG': '.jpg', 'WEBP': '.webp', 'PNG': '.png'}

# iPhoneها اغلب HEIC می‌فرستند؛ اگر افزونهٔ pillow-heif نصب باشد باز می‌شود.
try:  # pragma: no cover - به pillow-heif وابسته است
    from pillow_heif import register_heif_opener

    register_heif_opener()
except Exception:  # noqa: BLE001 - نبودن افزونه نباید چیزی را بشکند
    pass


def _webp_available():
    try:
        return bool(features.check('webp'))
    except Exception:  # noqa: BLE001
        return False


def format_size(num_bytes):
    """حجم را به شکل خوانا برمی‌گرداند؛ مثلاً ``184 KB`` یا ``2.4 MB``."""
    if num_bytes is None:
        return '—'
    if num_bytes >= 1024 * 1024:
        return f'{num_bytes / (1024 * 1024):.1f} MB'
    return f'{max(round(num_bytes / 1024), 1)} KB'


def _flatten(image):
    """شفافیت را روی پس‌زمینهٔ سفید می‌نشاند و RGB برمی‌گرداند."""
    if image.mode == 'RGBA':
        background = Image.new('RGB', image.size, (255, 255, 255))
        background.paste(image, mask=image.split()[-1])
        return background
    if image.mode != 'RGB':
        return image.convert('RGB')
    return image


def _encode(image, image_format, quality):
    buffer = BytesIO()
    if image_format == 'JPEG':
        save_kwargs = {
            'format': 'JPEG',
            'quality': quality,
            'optimize': True,
            'progressive': True,
        }
        _flatten(image).save(buffer, **save_kwargs)
    elif image_format == 'WEBP':
        if image.mode not in ('RGB', 'RGBA'):
            image = image.convert('RGBA' if 'A' in image.getbands() else 'RGB')
        # method=6 روی تصاویر دارای آلفا چند ده برابر کندتر است و حجم را
        # تقریباً تغییر نمی‌دهد؛ method=4 تعادل درست سرعت و حجم است.
        image.save(buffer, format='WEBP', quality=quality, method=4)
    else:
        if image.mode not in ('RGB', 'RGBA', 'L'):
            image = image.convert('RGBA' if 'A' in image.getbands() else 'RGB')
        image.save(buffer, format='PNG', optimize=True)
    return buffer.getvalue()


def _best_encoding(image, target_format, quality_steps, max_bytes):
    """بهترین کدگذاری در میان پله‌های کیفیت؛ اولی که به بودجه برسد کافی است."""
    best = None
    for step in quality_steps:
        candidate = _encode(image, target_format, step)
        if best is None or len(candidate) < len(best):
            best = candidate
        if len(best) <= max_bytes:
            break
    return best


def _quality_ladder(quality):
    steps = [quality]
    for step in QUALITY_STEPS:
        if step < quality and step not in steps:
            steps.append(step)
    return tuple(steps)


def _prepare_image(source):
    """اعمال چرخش EXIF، نرمال‌سازی حالت رنگ و کوچک‌کردن تا سقف ابعاد."""
    image = ImageOps.exif_transpose(source)
    image.load()

    if image.mode == 'P':
        image = image.convert('RGBA' if 'transparency' in image.info else 'RGB')
    elif image.mode in ('LA', 'PA'):
        image = image.convert('RGBA')
    elif image.mode == 'CMYK':
        image = image.convert('RGB')
    elif image.mode not in ('RGB', 'RGBA', 'L'):
        image = image.convert('RGBA' if 'A' in image.getbands() else 'RGB')
    return image


def _target_format(source_format, has_alpha, keep_format=False):
    if keep_format:
        if source_format in ('JPEG', 'MPO'):
            return 'JPEG'
        if source_format == 'PNG':
            return 'PNG'
        if source_format == 'WEBP' and _webp_available():
            return 'WEBP'
    if has_alpha:
        return 'WEBP' if _webp_available() else 'PNG'
    if source_format in ('JPEG', 'MPO'):
        return 'JPEG'
    if source_format == 'WEBP':
        return 'WEBP' if _webp_available() else 'JPEG'
    if source_format == 'PNG':
        return 'JPEG'
    return 'WEBP' if _webp_available() else 'JPEG'


def validate_image_file(file):
    """اعتبارسنجی حجم و ابعاد فایل تصویری پیش از ذخیره شدن.

    فقط هدر فایل خوانده می‌شود (بدون رمزگشایی کامل پیکسل‌ها در حافظه) و سپس
    نشانگر فایل به ابتدا برگردانده می‌شود تا ذخیرهٔ Django آسیب نبیند.
    ``DATA_UPLOAD_MAX_MEMORY_SIZE`` در جنگو روی فایل‌های آپلودی اعمال نمی‌شود،
    بنابراین این اعتبارسنجی سقف حجم واقعی را تضمین می‌کند.
    """
    if not file:
        return
    size = getattr(file, 'size', 0) or 0
    if size > MAX_UPLOAD_IMAGE_BYTES:
        raise ValidationError('حجم تصویر نباید بیشتر از ۱۵ مگابایت باشد.')
    try:
        file.seek(0)
        with Image.open(file) as image:
            width, height = image.size
    except Exception as exc:  # noqa: BLE001
        raise ValidationError('فایل انتخابی یک تصویر معتبر نیست.') from exc
    finally:
        try:
            file.seek(0)
        except Exception:  # noqa: BLE001
            pass
    if width * height > MAX_INPUT_PIXELS:
        raise ValidationError('ابعاد تصویر بیش از حد مجاز (۴۰ مگاپیکسل) است.')


def optimize_image(data, max_dimension=MAX_DIMENSION, quality=JPEG_QUALITY,
                   max_bytes=MAX_BYTES, keep_format=False):
    """نسخهٔ فشرده‌شده را به شکل ``(bytes, format)`` برمی‌گرداند یا ``None``.

    ``None`` یعنی یا فرمت پشتیبانی نمی‌شود (مثلاً GIF متحرک) یا فشرده‌سازی
    فایده‌ای نداشته است. با ``keep_format=True`` فرمت اصلی حفظ می‌شود (برای
    بازنویسی درجای فایل‌های موجود).
    """
    try:
        with Image.open(BytesIO(data)) as source:
            source_format = (source.format or '').upper()
            # انیمیشن‌ها را دست نمی‌زنیم تا حرکتشان از بین نرود.
            if getattr(source, 'is_animated', False) and source_format in ('GIF', 'WEBP', 'PNG'):
                return None
            # پیش از رمزگشایی کامل پیکسل‌ها، حجم بیت‌مپ مورد نیاز را از روی هدر می‌سنجیم.
            if source.width * source.height > MAX_INPUT_PIXELS:
                logger.warning('image skipped: exceeds %s pixels', MAX_INPUT_PIXELS)
                return None
            image = _prepare_image(source)
    except Exception:  # noqa: BLE001 - فایل خراب/ناشناخته: اصل فایل ذخیره شود
        logger.warning('image optimization failed', exc_info=True)
        return None

    try:
        if max_dimension and max(image.size) > max_dimension:
            image.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)

        has_alpha = 'A' in image.getbands()
        target = _target_format(source_format, has_alpha, keep_format=keep_format)
        steps = _quality_ladder(quality)
        best = _best_encoding(image, target, steps, max_bytes)

        # اگر هنوز از بودجه بزرگ‌تر است، کم‌کم کوچک‌تر می‌کنیم.
        rounds = 0
        while len(best) > max_bytes and min(image.size) > MIN_DIMENSION and rounds < 5:
            rounds += 1
            width = max(int(image.width * 0.82), 1)
            height = max(int(image.height * 0.82), 1)
            image = image.resize((width, height), Image.Resampling.LANCZOS)
            candidate = _best_encoding(image, target, steps, max_bytes)
            if len(candidate) < len(best):
                best = candidate
            if len(best) <= max_bytes:
                break
    except Exception:  # noqa: BLE001
        logger.warning('image optimization failed', exc_info=True)
        return None

    if not best or len(best) >= len(data):
        return None
    return best, target


def optimize_image_bytes(data, max_dimension=MAX_DIMENSION, quality=JPEG_QUALITY,
                         max_bytes=MAX_BYTES, keep_format=False):
    """مثل :func:`optimize_image` ولی فقط بایت‌ها را برمی‌گرداند (سازگاری)."""
    result = optimize_image(
        data,
        max_dimension=max_dimension,
        quality=quality,
        max_bytes=max_bytes,
        keep_format=keep_format,
    )
    return result[0] if result else None


def name_for_format(name, image_format):
    """نام فایل را با پسوند متناسب با فرمت خروجی هم‌راستا می‌کند."""
    path = Path(name or '')
    stem = path.stem or 'image'
    return f'{stem}{_EXTENSIONS.get(image_format, path.suffix.lower() or ".jpg")}'


def optimize_image_field(field_file, **kwargs):
    """فایل آپلودشده (هنوز ذخیره‌نشده) را در حافظه فشرده می‌کند."""
    if not field_file or getattr(field_file, '_committed', True):
        return False
    try:
        field_file.seek(0)
        original = field_file.read()
        field_file.seek(0)
        result = optimize_image(original, **kwargs)
        if result is None:
            return False
        optimized, image_format = result
        old_name = field_file.name or ''
        new_name = name_for_format(old_name, image_format)
        field_file.file = ContentFile(optimized, name=new_name)
        if new_name != old_name:
            field_file.name = new_name
        field_file._ario_optimized = {
            'before': len(original),
            'after': len(optimized),
            'format': image_format,
            'name': new_name,
        }
        return True
    except Exception:  # noqa: BLE001
        logger.warning('uploaded image optimization failed', exc_info=True)
        try:
            field_file.seek(0)
        except Exception:  # noqa: BLE001
            pass
        return False


def optimize_uploaded_fields(instance, *field_names):
    """همهٔ فیلدهای تصویری جدید همان مدل را قبل از ذخیره فشرده می‌کند."""
    savings = []
    for field_name in field_names:
        field_file = getattr(instance, field_name, None)
        if optimize_image_field(field_file):
            info = getattr(field_file, '_ario_optimized', None)
            if info:
                savings.append((field_name, info['before'], info['after']))
    instance._ario_image_savings = savings
    return savings


_IMAGE_FIELDS = (
    ('Products_Module', 'ProductImage', 'image'),
    ('Products_Module', 'Category', 'image'),
    ('Products_Module', 'Brand', 'logo'),
    ('AboutUs_Module', 'AboutPage', 'who_we_are_image_front'),
    ('AboutUs_Module', 'AboutPage', 'who_we_are_image_back'),
    ('AboutUs_Module', 'Brand', 'logo'),
    ('AboutUs_Module', 'TeamMember', 'photo'),
    ('AboutUs_Module', 'Testimonial', 'photo'),
)


def referenced_media_names():
    """نام فایل‌های media که در دیتابیس به آن‌ها ارجاع شده است."""
    from django.apps import apps

    names = set()
    for app_label, model_name, field_name in _IMAGE_FIELDS:
        model = apps.get_model(app_label, model_name)
        for name in model.objects.values_list(field_name, flat=True):
            if name:
                names.add(name)
    return names
