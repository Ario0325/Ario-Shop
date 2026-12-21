# CONVENTIONS.md — قوانین کدنویسی Ario Shop

> استانداردها و قوانین کدنویسی برای حفظ یکپارچگی پروژه

## ۱. زبان و نام‌گذاری

### ۱.۱ زبان کد
- **کامنت‌ها**: فارسی
- **verbose_name مدل‌ها**: فارسی
- **help_text**: فارسی
- **پیام‌های کاربر**: فارسی
- **نام متغیرها و توابع**: انگلیسی
- **نام کلاس‌ها**: انگلیسی

### ۱.۲ نام‌گذاری Python
```python
# متغیرها: snake_case
product_list = []
cart_total = Decimal('0')

# کلاس‌ها: PascalCase
class ProductReviewForm(forms.ModelForm):
    pass

# ثابت‌ها: UPPER_SNAKE_CASE
CART_SESSION_KEY = 'cart'
DISCOUNT_SESSION_KEY = 'discount_code'

# توابع: snake_case
def gregorian_to_jalali(dt):
    pass

# prefix با _ برای توابع خصوصی
def _get_cart(request):
    pass
```

### ۱.۳ نام‌گذاری Django
```python
# app_name در urls.py اجباری است
app_name = 'products'

# name در URL patterns: snake_case
path('', views.product_list, name='list')
path('<slug:slug>/', views.product_detail, name='detail')

# related_name: snake_case
products = models.ForeignKey(Category, related_name='products')

# verbose_name: فارسی
name = models.CharField(verbose_name='نام محصول')
```

## ۲. ساختار ماژول

### ۲.۱ فایل‌های استاندارد هر ماژول
```
ModuleName_Module/
├── __init__.py
├── apps.py              # AppConfig
├── models.py            # مدل‌ها
├── views.py             # ویوها
├── urls.py              # مسیرها (با app_name)
├── forms.py             # فرم‌ها (یا Forms.py در Contact_Module)
├── admin.py             # تنظیمات ادمین
├── context_processors.py # context processor (اختیاری)
├── templatetags/        # تگ‌های سفارشی (اختیاری)
├── templates/           # تمپلیت‌های ماژول
├── migrations/          # مایگریشن‌ها
├── tests.py             # تست‌ها
└── management/          # کامندهای مدیریتی (اختیاری)
```

### ۲.۲ Template Naming
```
# تمپلیت‌ها در پوشه templates/ModuleName_Module/ یا templates/app_name/
templates/products/product_list.html
templates/products/product_detail.html
templates/accounts/login_register.html
templates/accounts/dashboard.html
templates/cart/cart.html
templates/cart/invoice.html
templates/Contact_Module/Contact.html
templates/AboutUs_Module/about.html
templates/Home_Module/index.html
```

## ۳. مدل‌ها

### ۳.۱ ساختار مدل
```python
class Product(models.Model):
    """توضیح مختصر مدل به فارسی"""

    # فیلدها
    name = models.CharField(max_length=300, verbose_name='نام محصول')
    slug = models.SlugField(max_length=300, unique=True, allow_unicode=True, verbose_name='نامک')
    price = models.DecimalField(max_digits=12, decimal_places=0, verbose_name='قیمت')

    # Meta
    class Meta:
        verbose_name = 'محصول'
        verbose_name_plural = 'محصولات'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['is_active', 'is_available'], name='product_active_avail_idx'),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('products:detail', kwargs={'slug': self.slug})
```

### ۳.۲ قوانین مدل‌ها
- همیشه `verbose_name` فارسی بنویسید
- `__str__` برای هر مدل اجباری است
- `slug` با `allow_unicode=True` برای فارسی
- `save()` سفارشی برای auto-slug
- `get_absolute_url()` برای مدل‌های قابل نمایش
- `indexes` برای فیلدهای پرتکرار
- `related_name` صریح برای ForeignKey‌ها

## ۴. ویوها

### ۴.۱ Function-Based Views (Preferred)
```python
def product_list(request):
    """نمایش لیست محصولات با فیلترینگ"""

    products = Product.objects.filter(is_active=True) \
        .select_related('category', 'brand') \
        .prefetch_related('images')

    # فیلترها...

    # Pagination
    paginator = Paginator(products, 12)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'products': page_obj.object_list,
    }
    return render(request, 'products/product_list.html', context)
```

### ۴.۲ Class-Based Views (فقط برای Auth)
```python
class LoginRegisterView(View):
    """صفحه ورود و ثبت‌نام با تب‌ها"""

    def get(self, request):
        return render(request, 'accounts/login_register.html', {...})

    def post(self, request):
        # تشخیص فرم ارسالی
        if 'login' in request.POST:
            ...
        if 'register' in request.POST:
            ...
```

### ۴.۳ قوانین ویوها
- docstring فارسی برای هر ویو
- `select_related` و `prefetch_related` برای بهینه‌سازی
- `@never_cache` برای صفحات پویا (سبد، پرداخت)
- `@login_required` برای صفحات محافظت‌شده
- `@ratelimit` برای عملیات حساس
- `@require_POST` برای ویوهای POST-only
- `messages.success/error/info/warning` برای بازخورد کاربر
- `redirect()` بعد از POST موفق (PRG pattern)

## ۵. فرم‌ها

```python
class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ['name', 'email', 'phone', 'subject', 'message']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'نام خود را وارد کنید',
            }),
        }
```

### قوانین فرم‌ها
- `widgets` با `class='form-control'` برای استایل یکپارچه
- `placeholder` فارسی
- `labels` فارسی (اختیاری — اگر verbose_name کافی باشد)

## ۶. URL Patterns

```python
app_name = 'products'  # اجباری

urlpatterns = [
    path('', views.product_list, name='list'),
    path('search/', views.search_products, name='search'),
    path('category/<slug:slug>/', views.category_products, name='category'),
    path('<slug:slug>/', views.product_detail, name='detail'),
]
```

### قوانین URL
- `app_name` در هر ماژول اجباری است
- `name` به صورت snake_case
- استفاده از `reverse()` به جای hardcode URL
- `<slug:slug>` برای صفحات محصول و دسته‌بندی

## ۷. Cache Strategy

```python
from django.core.cache import cache

# کلید کش: descriptive_snake_case
cache_key = 'home_new_products'

# خواندن از کش
products = cache.get(cache_key)
if products is None:
    products = list(Product.objects.filter(...))
    cache.set(cache_key, products, 60 * 5)  # 5 دقیقه

# پاک کردن کش هنگام تغییر
cache.delete(cache_key)
```

### قوانین کش
- کلید کش باید یکتا و توصیفی باشد
- TTL مناسب: 5-15 دقیقه برای داده‌های پویا
- پاک کردن کش هنگام تغییر داده مرتبط
- کش مجزا برای هر کاربر (`cart_context_user_{id}`)

## ۸. امنیت

### ۸.۱ Rate Limiting
```python
from django_ratelimit.decorators import ratelimit

@ratelimit(key='user', rate='5/m', block=True)
def my_view(request):
    ...
```

### ۸.۲ مالکیت منابع
```python
# همیشه مالکیت را بررسی کنید
if order.user_id != request.user.id:
    return HttpResponseForbidden('دسترسی مجاز نیست.')
```

### ۸.۳ Transaction Safety
```python
from django.db import transaction

with transaction.atomic():
    # عملیات حساس روی دیتابیس
    product.stock -= quantity
    product.save(update_fields=['stock', 'is_available'])
```

## ۹. Template Best Practices

### ۹.۱ ارث‌بری
```html
{% extends 'shared/base.html' %}
{% load jalali_tags %}

{% block title %}عنوان صفحه{% endblock %}

{% block content %}
<!-- محتوای صفحه -->
{% endblock %}
```

### ۹.۲ Template Tags
```html
<!-- تاریخ شمسی -->
{% load jalali_tags %}
{{ order.created_at|jalali }}

<!-- منو -->
{% load menu_tags %}
{% render_menu 'main' %}

<!-- فیلتر ریاضی -->
{% load math_filters %}
{{ product.price|multiply:quantity }}
```

## ۱۰. Static Files

```
static/
├── css/           # استایل‌ها
├── js/            # جاوااسکریپت‌ها
├── assets/        # تصاویر، فونت‌ها
├── popup/         # پاپ‌آپ خبرنامه
├── email-template/ # قالب ایمیل
└── invoice-template/ # قالب فاکتور
```

### قوانین فایل‌های استاتیک
- فایل‌های عمومی در `static/`
- فایل‌های ادمین در `Core_Module/admin/`
- استفاده از `{% static 'css/style.css' %}` در تمپلیت‌ها

## ۱۱. Migration Rules

```bash
# ایجاد مایگریشن
python manage.py makemigrations

# اعمال مایگریشن
python manage.py migrate

# مایگریشن خاص برای یک ماژول
python manage.py makemigrations Products_Module
```

### قوانین مایگریشن
- مایگریشن‌ها را commit کنید
- قبل از `makemigrations` مطمئن شوید مدل‌ها درست هستند
- برای تغییرات پیچیده از `RunPython` استفاده کنید
- نام مایگریشن‌ها توسط Django تولید می‌شود — تغییر ندهید

## ۱۲. Admin Patterns

```python
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    formfield_overrides = {
        models.DateTimeField: {'widget': JalaliDateTimeWidget},
        models.DateField: {'widget': JalaliDateWidget},
    }

    list_display = ['name', 'category', 'price', 'is_active']
    list_filter = ['is_active', 'category']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['price', 'is_active']
    inlines = [ProductImageInline, ProductColorInline]
    readonly_fields = ['views_count', 'created_at', 'updated_at']

    @admin.display(description='تاریخ ایجاد', ordering='created_at')
    def created_at_persian(self, obj):
        return gregorian_to_jalali_long(obj.created_at)
```

## ۱۳. Error Handling

```python
from django.shortcuts import get_object_or_404
from django.http import Http404, HttpResponseForbidden
from django.contrib import messages

# استفاده از get_object_or_404
product = get_object_or_404(Product, slug=slug, is_active=True)

# بررسی مالکیت
if order.user_id != request.user.id:
    return HttpResponseForbidden('دسترسی مجاز نیست.')

# پیام به کاربر
messages.success(request, 'عملیات با موفقیت انجام شد.')
messages.error(request, 'خطایی رخ داده است.')
```
