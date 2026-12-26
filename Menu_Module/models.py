from urllib.parse import urlsplit

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver


ALLOWED_MENU_SCHEMES = ('http', 'https')


def is_safe_menu_url(value):
    """فقط مسیر داخلی (/...)، لنگر (#...) یا URL کامل با اسکیمای http(s) مجاز است.

    مقادیر ``javascript:``، ``data:``، ``vbscript:``، URLهای پروتکل‌نسبی ``//host``
    و کاراکترهای کنترلی پنهان رد می‌شوند (محافظت در برابر Stored XSS و لینک مخرب).
    """
    if value is None:
        return True
    raw = str(value).strip()
    if raw in ('', '#') or raw.startswith('#'):
        return True
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
        return False
    if raw.startswith('//') or '\\' in raw:
        return False
    if raw.startswith('/'):
        return True
    lowered = raw.lower()
    if not (lowered.startswith('https://') or lowered.startswith('http://')):
        return False
    try:
        parts = urlsplit(raw)
        return parts.scheme.lower() in ALLOWED_MENU_SCHEMES and bool(parts.hostname)
    except ValueError:
        return False


class MenuItem(models.Model):
    title = models.CharField(max_length=100, verbose_name='عنوان')
    url = models.CharField(max_length=255, verbose_name='آدرس', blank=True, null=True)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='children', verbose_name='منوی والد')
    order = models.IntegerField(default=0, validators=[MinValueValidator(0), MaxValueValidator(1000)], verbose_name='ترتیب نمایش')
    is_active = models.BooleanField(default=True, verbose_name='فعال')
    menu_type = models.CharField(max_length=20, choices=[
        ('main', 'منوی اصلی'),
        ('footer', 'منوی فوتر'),
    ], default='main', verbose_name='نوع منو')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاریخ بروزرسانی')

    class Meta:
        verbose_name = 'آیتم منو'
        verbose_name_plural = 'آیتم های منو'
        ordering = ['order', 'id']
        indexes = [
            models.Index(fields=['menu_type', 'is_active', 'parent'], name='menu_type_active_par_idx'),
        ]

    def __str__(self):
        return self.title

    def get_children(self):
        prefetched = getattr(self, '_prefetched_objects_cache', {}).get('children')
        if prefetched is not None:
            return sorted((child for child in prefetched if child.is_active), key=lambda child: child.order)
        return self.children.filter(is_active=True).order_by('order')

    def _normalize_url(self, url_value: str) -> str:
        if not url_value:
            return '#'

        if url_value.startswith('http://') or url_value.startswith('https://'):
            return url_value

        if url_value.startswith('/products/'):
            return url_value.replace('/products/', '/shop/', 1)

        if url_value == '/products':
            return '/shop/'

        if url_value == '/about/':
            return '/About_us/'

        if url_value == '/contact/':
            return '/Contact_us/'

        return url_value

    def clean(self):
        super().clean()
        if not is_safe_menu_url(self.url):
            raise ValidationError({
                'url': 'آدرس منو باید یک مسیر داخلی (شروع‌شونده با /)، لنگر (#) یا URL معتبر http(s) باشد.'
            })
        if self.parent_id and self.pk and self.parent_id == self.pk:
            raise ValidationError({'parent': 'یک منو نمی‌تواند والد خودش باشد.'})

    @property
    def resolved_url(self):
        url = (self._normalize_url(self.url) or '').strip()
        return url if is_safe_menu_url(url) else '#'

    @property
    def has_children(self):
        cached = getattr(self, '_has_children', None)
        if cached is None:
            prefetched = getattr(self, '_prefetched_objects_cache', {}).get('children')
            if prefetched is not None:
                cached = any(child.is_active for child in prefetched)
            else:
                cached = self.children.filter(is_active=True).exists()
            self._has_children = cached
        return cached


@receiver([post_save, post_delete], sender=MenuItem)
def _invalidate_menu_cache(sender, **kwargs):
    cache.delete('main_menu_items')