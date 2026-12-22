"""Mixinهای مشترک پنل مدیریت آریو شاپ."""
from django.contrib import messages

from Core_Module.images import format_size
from Core_Module.templatetags.number_tags import fa_digits


def _pretty_size(num_bytes):
    text = format_size(num_bytes).replace('MB', 'مگابایت').replace('KB', 'کیلوبایت')
    return fa_digits(text)


class ImageOptimizationFeedbackMixin:
    """نتیجهٔ فشرده‌سازی تصاویر آپلودشده را پس از ذخیره به مدیر نشان می‌دهد.

    مدل‌ها هنگام ``save`` فهرست صرفه‌جویی را روی نمونه در
    ``_ario_image_savings`` می‌گذارند؛ این mixin بعد از ذخیرهٔ فرم اصلی یا
    فرم‌ست‌های inline آن را به یک پیام اطلاعاتی تبدیل می‌کند.
    """

    def _report_image_savings(self, request, objects):
        items = []
        for obj in objects:
            for _field, before, after in getattr(obj, '_ario_image_savings', None) or []:
                if before and after and after < before:
                    items.append((before, after))
        if not items:
            return

        total_before = sum(before for before, _ in items)
        total_after = sum(after for _, after in items)
        saved = max(round((1 - total_after / total_before) * 100), 1) if total_before else 0
        if len(items) == 1:
            before, after = items[0]
            text = (
                'تصویر فشرده شد: از {b} به {a} ({p}٪ کاهش حجم).'.format(
                    b=_pretty_size(before), a=_pretty_size(after), p=fa_digits(saved)
                )
            )
        else:
            text = (
                '{n} تصویر فشرده شد: از {b} به {a} ({p}٪ کاهش حجم).'.format(
                    n=fa_digits(len(items)),
                    b=_pretty_size(total_before),
                    a=_pretty_size(total_after),
                    p=fa_digits(saved),
                )
            )
        self.message_user(request, text, level=messages.INFO)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        self._report_image_savings(request, [obj])

    def save_formset(self, request, form, formset, change):
        super().save_formset(request, form, formset, change)
        objects = list(getattr(formset, 'new_objects', None) or [])
        objects += [obj for obj, _changed in (getattr(formset, 'changed_objects', None) or [])]
        self._report_image_savings(request, objects)
