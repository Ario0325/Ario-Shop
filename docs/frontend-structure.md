# ساختار فرانت‌اند پروژه آریو شاپ

## 1. نمای کلی

این پروژه یک فروشگاه آنلاین مبتنی بر **Django** است که از قالب‌بندی سمت سرور (Server-Side Rendering) با **Django Templates** استفاده می‌کند. طراحی **RTL** (راست‌به‌چپ) و فارسی است.

**تکنولوژی‌های فرانت‌اند:**
- Bootstrap 4 + Bootstrap RTL
- jQuery
- Owl Carousel (اسلایدر)
- Magnific Popup (پاپ‌آپ)
- Font Awesome + Line Awesome (آیکون‌ها)
- فونت‌های فارسی: Vazir، IRANSans، Dana

---

## 2. ساختار پوشه‌بندی کلی

```
Ario/
├── templates/                          # قالب‌های سراسری (Shared)
│   ├── shared/
│   │   ├── base.html                   # قالب پایه (Base Template)
│   │   ├── style.html                  # لینک‌های CSS سراسری
│   │   ├── script.html                 # اسکریپت‌های JS سراسری
│   │   ├── navbar_modern.html          # نوبار بالای سایت
│   │   ├── footer.html                 # فوتر سایت
│   │   ├── mobile_menu.html            # منوی موبایل
│   │   └── newsletter_popup.html       # پاپ‌آپ خبرنامه
│   └── admin/
│       ├── base_site.html              # قالب پایه پنل ادمین
│       ├── index.html                  # داشبورد ادمین
│       └── login.html                  # صفحه لاگین ادمین
│
├── static/                             # فایل‌های استاتیک
│   ├── assets/                         # منابع اصلی تم
│   │   ├── css/                        # استایل‌ها
│   │   ├── js/                         # اسکریپت‌ها
│   │   ├── fonts/                      # فونت‌ها
│   │   ├── images/                     # تصاویر
│   │   └── vendor/                     # کتابخانه‌های جانبی
│   ├── css/                            # CSSهای سفارشی ماژول‌ها
│   ├── js/                             # JSهای سفارشی ماژول‌ها
│   ├── admin/                          # فایل‌های استاتیک ادمین
│   ├── popup/                          # پاپ‌آپ‌ها
│   ├── email-template/                 # قالب‌های ایمیل
│   ├── invoice-template/               # قالب‌های فاکتور
│   ├── sw.js                           # Service Worker
│   └── preview_header.html             # پیش‌ویو هدر
│
├── Home_Module/                        # ماژول صفحه اصلی
│   └── templates/Home_Module/
│       └── index.html
│
├── Products_Module/                    # ماژول محصولات
│   ├── templates/products/
│   │   ├── product_list.html
│   │   └── product_detail.html
│   └── templatetags/
│       └── math_filters.py
│
├── Accounts_Module/                    # ماژول حساب کاربری
│   ├── templates/accounts/
│   │   ├── login_register.html
│   │   ├── dashboard.html
│   │   ├── orders.html
│   │   ├── order_detail.html
│   │   ├── comments.html
│   │   ├── verify_email.html
│   │   ├── forget_password.html
│   │   ├── forget_password_verify.html
│   │   ├── forget_password_done.html
│   │   ├── forget_password_confirm.html
│   │   ├── forget_password_complete.html
│   │   └── emails/
│   │       └── password_reset_email.html
│   └── ...
│
├── Cart_Module/                        # ماژول سبد خرید
│   ├── templates/cart/
│   │   ├── cart.html
│   │   ├── cart_empty.html
│   │   ├── payment.html
│   │   └── invoice.html
│   └── ...
│
├── Contact_Module/                     # ماژول تماس با ما
│   └── templates/Contact_Module/
│       └── Contact.html
│
├── AboutUs_Module/                     # ماژول درباره ما
│   └── templates/AboutUs_Module/
│       └── about.html
│
├── Menu_Module/                        # ماژول منو (بدون صفحه HTML)
│   └── templatetags/
│       ├── menu_tags.py
│       └── persian_date_tags.py
│
└── Core_Module/                        # ماژول هسته (تنظیمات سایت)
    └── templatetags/
        ├── jalali_tags.py
        └── admin_dashboard.py
```

---

## 3. سیستم قالب‌بندی (Template Inheritance)

### 3.1 قالب پایه: `templates/shared/base.html`

همه صفحات سایت از این قالب ارث‌بری می‌کنند:

```html
<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
    <meta charset="UTF-8">
    <title>{% block title %}عنوان پیش‌فرض{% endblock %}</title>
    <meta name="keywords" content="{% block keywords %}...{% endblock %}">
    <meta name="description" content="{% block meta_description %}...{% endblock %}">

    {% include 'shared/style.html' %}          <!-- CSSهای سراسری -->
    {% block extra_css %}{% endblock %}         <!-- CSSهای اضافی هر صفحه -->
</head>
<body>
    <a class="ario-skip-link" href="#main-content">پرش به محتوای اصلی</a>

    <div class="page-wrapper">
        {% include 'shared/navbar_modern.html' %}   <!-- نوبار -->

        <main class="main main-content-animate" id="main-content" tabindex="-1">
            {% block content %}{% endblock %}        <!-- محتوای اصلی -->
        </main>

        <!-- Toast Messages -->
        {% if messages %}...{% endif %}

        {% include 'shared/footer.html' %}           <!-- فوتر -->
    </div>

    <button id="scroll-top">...</button>
    {% if site_settings.show_newsletter_popup %}
        {% include 'shared/newsletter_popup.html' %}
    {% endif %}

    {% include 'shared/script.html' %}               <!-- JSهای سراسری -->
    {% block extra_js %}{% endblock %}               <!-- JSهای اضافی هر صفحه -->
</body>
</html>
```

**بلاک‌های قابل override:**
| بلاک | کاربرد |
|-------|--------|
| `title` | عنوان صفحه |
| `keywords` | متای کلمات کلیدی |
| `meta_description` | متای توضیحات |
| `extra_css` | CSS اختصاصی صفحه |
| `content` | محتوای اصلی صفحه |
| `extra_js` | JS اختصاصی صفحه |

### 3.2 الگوی استفاده در صفحات داخلی

```html
{% extends 'shared/base.html' %}
{% load static %}

{% block title %}عنوان صفحه{% endblock %}

{% block extra_css %}
<link rel="stylesheet" href="{% static 'css/custom-page.css' %}">
{% endblock %}

{% block content %}
    <!-- محتوای صفحه -->
{% endblock %}

{% block extra_js %}
<script src="{% static 'js/custom-page.js' %}"></script>
{% endblock %}
```

### 3.3 قالب پایه‌ی حساب کاربری: `templates/shared/account_base.html`

صفحات داشبورد، سفارش‌ها، جزئیات سفارش و نظرات از این قالب ارث‌بری می‌کنند و
به‌جای تکرار منوی کناری، از بلوک `account_content` استفاده می‌کنند:

```html
{% extends 'shared/account_base.html' %}

{% block account_crumb %}سفارشات من{% endblock %}

{% block account_content %}
    <!-- محتوای صفحه -->
{% endblock %}
```

### 3.4 کامپوننت مشترک کارت محصول: `templates/shared/product_card.html`

```html
{% include 'shared/product_card.html' with product=product %}
```

فلگ‌های اختیاری: `hide_add_to_cart=True` و `hide_swatches=True`.

---

## 4. ساختار CSS

### 4.1 لایه‌بندی CSS (از پایه به بالا)

```
1. bootstrap.min.css          → فریمورک پایه
2. bootstrap-rtl.min.css      → نسخه RTL بوت‌استرپ
3. plugins/*.css              → پلاگین‌ها (Owl Carousel, Magnific Popup, noUiSlider)
4. style.css                  → استایل اصلی تم (Molla)
5. demos/demo-12.css          → استایل دمو انتخابی
6. ui-animations.css          → انیمیشن‌های UI (لایه‌ی قدیمی)
7. tokens.css                 → توکن‌های طراحی + استایل پایه (پس از تم، پس برنده است)
8. ario-components.css        → کامپوننت‌های مشترک (دکمه، پنل، کارت، توست، فوتر…)
9. navbar-modern.css          → هدر (کامپوننت az-*)
10. home-modern.css           → صفحه اصلی
11. shop-modern.css           → فروشگاه و فیلترها
12. account-modern.css        → حساب کاربری، سفارش‌ها، نظرات
13. pages-modern.css          → سبد، پرداخت، فاکتور، تماس، درباره ما
14. auth-modern.css           → صفحات ورود/ثبت‌نام و بازیابی رمز
15. mobile-overrides.css      → بازنویسی‌های موبایل (آخرین لایه)
16. [page-specific].css       → استایل اختصاصی ماژول (از طریق {% block extra_css %})
```

> ترتیب لایه‌ها در `templates/shared/style.html` تعریف می‌شود. قاعده: هر لایه فقط
> روی لایه‌های قبلی خودش اثر می‌گذارد؛ برای تغییر ظاهر پایه از توکن‌ها استفاده کنید
> و از `!important` بی‌رویه پرهیز کنید.

### 4.2 فایل‌های CSS سفارشی ماژول‌ها (در `static/css/`)

| فایل | ماژول مربوطه |
|------|-------------|
| `modern-product-gallery.css` | Products_Module |
| `product-discount-box.css` | Products_Module |
| `discount-widget.css` | Cart_Module (رنگ‌ها به توکن‌ها وصل شده) |
| `user-orders.css` | Accounts_Module |
| `user-comments.css` | Accounts_Module |
| `order-detail.css` | Accounts_Module |

### 4.3 فایل‌های CSS سراسری (در `static/assets/css/`)

| فایل | کاربرد |
|------|--------|
| `style.css` | استایل اصلی تم |
| `tokens.css` | توکن‌های طراحی و استایل پایه |
| `ario-components.css` | کامپوننت‌های مشترک |
| `auth-modern.css` | صفحات ورود/ثبت‌نام |
| `navbar-modern.css` | هدر |
| `home-modern.css` | صفحه اصلی |
| `shop-modern.css` | فروشگاه |
| `account-modern.css` | حساب کاربری |
| `pages-modern.css` | سبد، پرداخت، فاکتور، تماس، درباره ما |
| `mobile-overrides.css` | بازنویسی موبایل |
| `ui-animations.css` | انیمیشن‌ها |

> مستند سیستم طراحی (توکن‌ها و قواعد استفاده): `DESIGN.md`

---

## 5. ساختار JavaScript

### 5.1 لایه‌بندی JS (از پایه به بالا)

```
1. jquery.min.js              → jQuery
2. bootstrap.bundle.min.js    → بوت‌استرپ
3. plugins/*.js               → پلاگین‌ها (hoverIntent, waypoints, superfish, owl.carousel, etc.)
4. main.js                    → اسکریپت اصلی تم
5. demos/demo-12.js           → اسکریپت دمو
6. navbar-modern.js           → رفتار هدر (منو، جستجو، سبد، drawer موبایل)
7. ario-ui.js                 → رفتارهای مشترک (توست، فیلتر فروشگاه، نمای شبکه/لیست، اسکرول)
8. [page-specific].js         → اسکریپت اختصاصی هر صفحه
```

> توست‌ها از `window.arioToast(message, type)` استفاده می‌کنند؛ در فایل‌های ماژول
> تابع `showToast` فقط یک نازک‌کار روی همان تابع سراسری است.

### 5.2 فایل‌های JS سفارشی ماژول‌ها (در `static/js/`)

| فایل | ماژول مربوطه |
|------|-------------|
| `modern-product-gallery.js` | Products_Module |
| `product-discount-box.js` | Products_Module |
| `discount-widget.js` | Cart_Module |
| `user-orders.js` | Accounts_Module |
| `user-comments.js` | Accounts_Module |
| `order-detail.js` | Accounts_Module |

### 5.3 فایل‌های JS ادمین (در `static/admin/js/`)

| فایل | کاربرد |
|------|--------|
| `ario-admin.js` | تم روشن/تیره، اعلان‌های ادمین، رفتارهای مشترک پنل |
| `dashboard.js` | داشبورد ادمین |
| `discount_code_admin.js` | مدیریت کد تخفیف |

> فایل‌های قدیمی `theme-switcher.js`، `admin_animations.js`، `order-notifications.js`، `custom_admin.css` و `css/themes/*` (بدون ارجاع) حذف شدند؛ استایل پنل ادمین فقط `admin/css/ario-admin.css` است.

---

## 6. ساختار تصاویر (`static/assets/images/`)

```
images/
├── demos/demo-12/            # تصاویر دمو (لوگو، اسلایدر، بنرها)
├── backgrounds/              # پس‌زمینه‌ها
├── products/                 # تصاویر پیش‌فرض محصولات
├── category/                 # تصاویر دسته‌بندی‌ها
├── icons/                    # فاویکون و آیکون‌ها
├── banners/                  # بنرها
├── slider/                   # اسلایدرها
├── about/                    # تصاویر درباره ما
├── brands/                   # برندها
└── ...
```

---

## 7. ساختار فونت‌ها (`static/assets/fonts/`)

| فونت | فرمت‌ها | کاربرد |
|------|---------|--------|
| Vazir | woff2, woff, ttf, eot | فونت اصلی فارسی |
| IRANSans | woff2, woff | فونت فارسی (وزن Light) |
| Dana | woff2, woff | فونت فارسی (Fanum) |
| molla | eot, svg, ttf, woff | آیکون‌های تم |
| icon51c1 | eot, svg, ttf, woff, woff2 | آیکون‌های سفارشی |
| Font Awesome 4.7 | woff2, woff, ttf, svg, eot | آیکون‌های Font Awesome |
| Line Awesome | - | آیکون‌های Line Awesome |

---

## 8. تنظیمات Django مرتبط با فرانت‌اند

### 8.1 settings.py

```python
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / "templates"],      # پوشه templates سراسری
        'APP_DIRS': True,                       # جستجوی templates در هر اپ
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'Menu_Module.context_processors.menu_items',        # آیتم‌های منو
                'Cart_Module.context_processors.cart_context',       # اطلاعات سبد خرید
                'Products_Module.context_processors.navbar_categories',  # دسته‌بندی‌های نوبار
                'Core_Module.context_processors.site_settings',     # تنظیمات سایت
            ],
        },
    },
]

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / "static"]
```

### 8.2 Context Processors (اطلاعات سراسری در همه قالب‌ها)

| Processor | متغیرهای ارائه شده |
|-----------|-------------------|
| `Menu_Module.context_processors.menu_items` | `main_menu_items` |
| `Cart_Module.context_processors.cart_context` | `cart_count`, `cart_items_preview`, `cart_total` |
| `Products_Module.context_processors.navbar_categories` | `navbar_categories` |
| `Core_Module.context_processors.site_settings` | `site_settings` |

### 8.3 Template Tags سفارشی

| فایل | تگ‌ها |
|------|-------|
| `Menu_Module/templatetags/menu_tags.py` | `{% load menu_tags %}` |
| `Menu_Module/templatetags/persian_date_tags.py` | `{% load persian_date_tags %}` |
| `Products_Module/templatetags/math_filters.py` | `{% load math_filters %}` |
| `Core_Module/templatetags/jalali_tags.py` | `{% load jalali_tags %}` |

---

## 9. الگوی پوشه‌بندی هر ماژول Django

هر ماژول (Django App) ساختار زیر را دارد:

```
ModuleName_Module/
├── __init__.py
├── apps.py
├── models.py
├── views.py
├── urls.py
├── forms.py              (اختیاری)
├── admin.py
├── context_processors.py (اختیاری)
├── services.py           (اختیاری)
├── signals.py            (اختیاری)
├── templates/
│   └── module_name/      ← نام پوشه = نام اپ
│       ├── page1.html
│       └── page2.html
├── templatetags/         (اختیاری)
│   ├── __init__.py
│   └── custom_tags.py
└── migrations/
```

**نکات مهم:**
- پوشه `templates` داخل هر اپ قرار دارد (به لطف `APP_DIRS: True`)
- نام پوشه داخل `templates` باید با نام اپ یکسان باشد تا تداخل پیش نیاید
- بعضی ماژول‌ها از `ModuleName/` و بعضی از `module_name/` استفاده می‌کنند (نامنظم)

**نام‌گذاری پوشه‌های template در ماژول‌های مختلف:**

| ماژول | مسیر template |
|-------|--------------|
| Home_Module | `Home_Module/index.html` |
| Products_Module | `products/product_list.html` |
| Accounts_Module | `accounts/login_register.html` |
| Cart_Module | `cart/cart.html` |
| Contact_Module | `Contact_Module/Contact.html` |
| AboutUs_Module | `AboutUs_Module/about.html` |

---

## 10. Vendor Libraries (`static/assets/vendor/``)

| کتابخانه | مسیر | کاربرد |
|----------|------|--------|
| Font Awesome | `vendor/font-awesome/` | آیکون‌ها |
| Line Awesome | `vendor/line-awesome/` | آیکون‌ها |
| Scroll Menu | `vendor/scrollmenu/` | منوی اسکرولی |
| timeTo | `vendor/timeTo/` | تایمر/شمارش معکوس |

---

## 11. فایل‌های خاص

| فایل | مسیر | کاربرد |
|------|------|--------|
| Service Worker | `static/sw.js` | PWA و آفلاین |
| Email Templates | `static/email-template/` | قالب ایمیل (سفارشی + تبلیغاتی + سفارش موفق) |
| Invoice Templates | `static/invoice-template/` | قالب فاکتور (2 نسخه) |
| Popup Templates | `static/popup/` | پاپ‌آپ Quick View |

---

## 12. چک‌لیست انتقال به پروژه جدید

### قدم ۱: ساختار پایه
```
mkdir -p templates/shared
mkdir -p static/assets/{css,js,fonts,images,vendor}
mkdir -p static/css static/js
```

### قدم ۲: فایل‌های ضروری
- [ ] `templates/shared/base.html` → قالب پایه
- [ ] `templates/shared/style.html` → لینک‌های CSS
- [ ] `templates/shared/script.html` → اسکریپت‌های JS
- [ ] `templates/shared/navbar_modern.html` → نوبار
- [ ] `templates/shared/footer.html` → فوتر

### قدم ۳: فایل‌های استاتیک پایه
- [ ] `bootstrap.min.css` + `bootstrap-rtl.min.css`
- [ ] `style.css` (تم اصلی)
- [ ] `jquery.min.js` + `bootstrap.bundle.min.js`
- [ ] `main.js`
- [ ] فونت‌های فارسی

### قدم ۴: تنظیمات Django
- [ ] `TEMPLATES.DIRS` → `BASE_DIR / "templates"`
- [ ] `APP_DIRS` → `True`
- [ ] `STATICFILES_DIRS` → `[BASE_DIR / "static"]`
- [ ] Context Processors مورد نیاز

### قدم ۵: ماژول‌ها
- [ ] هر ماژول: `templates/module_name/page.html`
- [ ] هر صفحه: `{% extends 'shared/base.html' %}`
- [ ] CSS/JS اختصاصی: `{% block extra_css %}` و `{% block extra_js %}`

---

## 13. سیستم طراحی «آتلیر پلام» و لایه‌ی موشن

رابط کاربری فعلی روی لایه‌های `ar-*` در `static/assets/css` و `static/assets/js` ساخته شده است
(پالت plum / sand / peach دست‌نخورده باقی مانده است).

### 13.1 خط لوله‌ی دارایی‌ها و ترتیب بارگذاری

منبع‌ها دست‌نویس می‌مانند، اما مرورگر مستقیماً آن‌ها را لینک نمی‌کند. `python tools/build_assets.py` (پیش از هر دیپلوی) این خروجی‌ها را می‌سازد:

| خروجی | نقش |
|------|-----|
| `static/assets/css/ario.bundle.min.css` | همه‌ی لایه‌ها به ترتیب آبشاری زیر، مینیفای‌شده؛ در `style.html` با `<link rel="preload" as="style" data-ar-full-css>` + اسکریپت inline (nonce) به‌صورت async اعمال می‌شود |
| `templates/shared/ar-critical.css` | قواعد CSS بالای صفحه (موبایل/تبلت/دسکتاپ، تم روشن/تیره) برای صفحات عمومی و احراز هویت‌شده؛ با تگ `{% critical_css %}` (در `Core_Module/templatetags/asset_tags.py`) در `<head>` درون‌خطی می‌شود و URLهای `__AR_STATIC__` را از طریق `staticfiles_storage` (هش‌دار در تولید) حل می‌کند |
| `static/assets/js/ar.min.js`، `ar-motion.min.js` | نسخه‌ی مینیفای `ar.js` و `ar-motion.js` (esbuild) |

ترتیب آبشاری منبع‌ها (و باندل):

```
ario-icons.css → ar-tokens.css → ar-core.css → ar-components.css → ar-pages.css → ar-motion.css → ar-glass.css
```

پس از اعمال باندل، اسکریپت `style.html` تگ `<style data-ar-critical>` را حذف می‌کند تا فقط یک آبشار در موتور استایل بماند؛ بازدیدکننده بدون JS از طریق `<noscript>` همان باندل را می‌گیرد. فونت‌ها با `python tools/subset_fonts.py` به بازه‌های فارسی/لاتین زیرمجموعه شده‌اند (بدون hinting). تست `Core_Module/tests/test_assets.py` کهنگی خروجی‌ها و سیم‌کشی قالب‌ها را تضمین می‌کند.

| فایل | نقش |
|------|-----|
| `ar-tokens.css` | توکن‌های رنگ (روشن/تاریک)، تایپوگرافی، فاصله‌ها، سایه‌ها و **توکن‌های موشن** |
| `ar-core.css` | ریست، تایپوگرافی پایه، اسکرول‌بار، دسترس‌پذیری (پرش به محتوا، فوکوس) |
| `ar-components.css` | دکمه‌ها، هدر، مگامنو، دراورها، کارت محصول، توست‌ها، فوتر، پری‌لودر |
| `ar-pages.css` | چیدمان صفحه‌ها: خانه، فروشگاه، محصول، سبد، ورود، درباره ما، تماس |
| `ar-motion.css` | **لایه‌ی موشن/انیمیشن** (بدون تغییر رنگ یا چیدمان پایه) |

توکن‌های موشن کلیدی در `ar-tokens.css`:

| توکن | مقدار | کاربرد |
|------|-------|--------|
| `--ease` / `--ease-out` | cubic-bezier استاندارد | ترنزیشن‌های عمومی UI |
| `--ease-spring` / `--ease-spring-soft` | فنری ملایم | بازخورد انتخاب (سوآچ، سایز، آیکون تم) |
| `--ease-drawer` | `cubic-bezier(.32, .72, 0, 1)` | دراورها و شیت‌های موبایل |
| `--t-press` / `--t-fast` / `--t-base` / `--t-pop` / `--t-slow` / `--t-slower` / `--t-sheet` / `--t-cinematic` | 120ms → 1100ms | مدت ترنزیشن‌ها |

### 13.2 `static/assets/css/ar-motion.css`

بخش‌های اصلی:
1. **View Transitions**: `@view-transition { navigation: auto }`، نام مشترک `ar-product-hero` برای تصویر کارت ↔ گالری محصول، نام‌های پایدار هدر و ناوبری پایین؛ در گذار بین صفحه‌ها اسنپ‌شات صفحه‌ی قدیمی کاملاً مات زیر صفحه‌ی جدید می‌ماند (تا پس‌زمینه‌ی تیره‌ی مرورگر هنگام کراس‌فید دیده نشود)؛ و **چرخش تم با آشکارسازی دایره‌ای** (کلاس `html.ar-theme-vt` + `clip-path` روی `::view-transition-new(root)` که `ar.js` با WAAPI و ۵۶۰ms اجرا می‌کند؛ در همین حالت نام‌های view-transition هدر/ناوبری پایین/تصویر محصول حذف می‌شوند تا کل صفحه یک‌دست آشکار شود).
2. **ورود هیرو**: هماهنگ‌سازی CSS برای تصویر، پرده، فلگ، تیتر خطی (`.ar-line > span`) و حلقه‌های پنل؛ از اولین رنگ‌آمیزی اجرا می‌شود.
3. **کورئوگرافی اسکرول**: `data-ar-reveal="head" | "product"` با استگر غیریکنواخت و کوتاه‌شونده (`--ar-delay-ms`؛ ۰، ۴۲، ۷۸، ۱۰۸، ۱۳۲، ۱۵۰ms) و **دریفت اسکرول‌محور تصاویر ادیتوریال** (`.ar-split__story img`, `.ar-cat__media img`) با `animation-timeline: view()` و ویژگی‌های `scale`/`translate` (ترکیب‌پذیر با زوم هاور، فقط در مرورگرهای پشتیبان و بدون reduced-motion).
4. **هدر و ناوبری**: نشانگر مرکب منو (`.ar-nav-ink` با `--ink-x/--ink-w`)، استگر ستون‌های مگامنو، جابه‌جایی فنری آیکون تم؛ **قرص لغزان ناوبری پایین موبایل** (`.ar-bnav__ink` با `--bnav-x/--bnav-y`) که با آیتم فعال هم‌تراز می‌شود و هنگام باز بودن جستجو/سبد موقتاً به همان دکمه می‌رود.
5. **دراورها/شیت‌ها/مودال/جستجو**: ورود با `--ease-drawer`، استگر آیتم‌ها با `--i`، استگر ردیف‌های سبد (`[data-ar-cart-drawer-list] > .ar-cartline`) با تاخیرهای `:nth-child`؛ در موبایل (`≤768px`) سبد خرید و فیلترها به **باتم‌شیت** با دستگیره، گوشه‌های گرد، فوتر چسبان و **بستن با کشیدن** تبدیل می‌شوند (`.ar-drawer.is-dragging`)؛ نوار خرید چسبان موبایل (`.ar-buybar`) با `translate3d`؛ توست‌ها هنگام باز بودن لایه در موبایل به لبه بالا منتقل می‌شوند (`html.ar-layer-open`) تا روی CTA شیت نیفتند.
6. **کارت محصول و سبد**: درخشش هاور، بالا آمدن کارت، `arAddedPop`، شبح پرواز به سبد (`.ar-fly`) و حلقه‌ی هدف (`.is-fly-target`)؛ خنثی‌سازی هاورهای چسبنده روی `hover: none` (از جمله نمایش دکمه افزودن سریع روی تبلت‌های لمسی).
7. **صفحه محصول**: زوم گالری با `--zx/--zy`، **شمارنده تصویر** (`.ar-gallery__counter` با `data-ar-gallery-current`)، ورود/خروج نرم دیالوگ زوم با `@starting-style`، استگر اطلاعات، `::details-content` برای آکاردئون‌ها.
8. **توست/شمارنده/بازگشت به بالا**: توست‌ها با ترنزیشن (نه keyframe)، حلقه‌ی پیشرفت `conic-gradient` روی `#scroll-top`، نوار ارسال با `scaleX`.
9. **دسترس‌پذیری و موبایل**: حلقه‌ی فوکوس، اهداف ۴۴px در `pointer: coarse`، قرص لغزان تب‌ها (`.ar-tabs--ink::before` با `--ar-pill-x/y/w/h`)، پایه‌ی پلتفرم موبایل در `ar-core.css` (`touch-action: manipulation`، ورودی‌های ۱۶px روی `pointer: coarse` برای جلوگیری از زوم iOS، `user-select: none` روی کنترل‌ها)، و بلوک کامل `prefers-reduced-motion` (حذف حرکت، حفظ تغییر رنگ/شفافیت).

### 13.3 `static/assets/js/ar-motion.js` (`window.ArioMotion`)

پیش‌رونده (progressive enhancement) و مستقل از `ar.js`؛ اگر بارگذاری نشود سایت کار می‌کند:
- `initHeroParallax` — پارالاکس اشاره‌گر/اسکرول روی کاشی هیرو (فقط پس از پایان پری‌لودر، با rAF).
- `initCountUp` — شمارش اعداد آماری با ارقام فارسی.
- `initNavInk` — نشانگر شناور منو با اندازه‌گیری `offsetLeft/offsetWidth` (سازگار با RTL).
- `initTabInk` — قرص لغزان تب‌ها؛ هندسه‌ی تب فعال را با `getBoundingClientRect` (سازگار با RTL و اسکرول افقی موبایل) در متغیرهای `--ar-pill-*` می‌نویسد و با `MutationObserver` روی `class/aria-selected` تغییر تب (کلیک یا کلید جهت‌دار) را دنبال می‌کند.
- `initDrawerIndex` — ست‌کردن `--i` برای استگر آیتم‌های دراور.
- `initBottomNav` — هندسه‌ی قرص لغزان ناوبری پایین موبایل (`--bnav-x/--bnav-y`)، هم‌گام با `ar:open`/`ar:close` لایه‌های جستجو و سبد.
- `initSheetGestures` — کشیدن برای بستن: دراور ناوبری با کشش افقی (سازگار با RTL) و باتم‌شیت‌های سبد/فیلتر با کشش رو به پایین از دستگیره؛ دنبال‌کردن انگشت، مقاومت در جهت مخالف، بستن با آستانه‌ی فاصله/سرعت، جلوگیری از کلیک ناخواسته و بازگردانی نرم در صورت رهاکردن.
- `initFlyToCart` — شنود `submit` فرم‌های `[data-ar-cart-add]` و رویداد `ar:cart:updated` برای انیمیشن پرواز تصویر به سبد (WAAPI).
- `initGalleryZoom` — زوم گالری محصول با هاور (فقط اشاره‌گر دقیق).
- `initScrollRing` — پیشرفت اسکرول روی دکمه‌ی بازگشت به بالا.
- `initProductHeroTransition` — تخصیص `view-transition-name` هنگام کلیک روی کارت محصول.
- `initHeroSlider` — اسلایدر هیرو: کراس‌فید خودکار هر ۶ ثانیه (بدون دکمه‌ی توقف/نوار کنترل؛ فقط با پنهان‌شدن تب متوقف می‌شود)؛ کشیدن لمسی و کلیدهای جهت‌دار فقط شمارش را از نو شروع می‌کنند.
- `initMarqueeToggle` — دکمه‌ی توقف/پخش نوار اطلاع‌رسانی (`aria-pressed`).

### 13.4 نکات `ar.js`

- پری‌لودر پس از `dismiss` رویداد `ar:preloaded` را روی `document` می‌فرستد و کلاس `is-preloaded` را به `<html>` اضافه می‌کند.
- `initReveal` آیتم‌های داخل ریل‌های افقی (`[data-ar-shelf]`, `.ar-cats`) را با مشاهده‌ی خود ریل آزاد می‌کند تا کارت‌های خارج از دید افقی هرگز نامرئی نمانند؛ تاخیر گروه‌ها را به‌صورت غیریکنواخت در `--ar-delay-ms` می‌نویسد.
- `initTheme` جابه‌جایی تم را (در صورت پشتیبانی مرورگر و نبود reduced-motion) داخل `document.startViewTransition` انجام می‌دهد و کلاس `ar-theme-vt` را تا پایان ترنزیشن نگه می‌دارد؛ `paintTheme` متای `theme-color` و `color-scheme` را هم به‌روز می‌کند.
- اسکریپت درون‌خطی `base.html` پیش از اولین رنگ‌آمیزی، تم را قطعی می‌کند: `data-theme` همیشه صریحاً روی `light` یا `dark` تنظیم می‌شود (نه فقط `dark`) و `meta[name="color-scheme"]` هم با آن هم‌گام می‌شود؛ بنابراین کاربر با تم ذخیره‌شده‌ی روشن و سیستم تیره، هنگام رفتن به صفحه‌ی جدید لحظه‌ای تم تیره نمی‌بیند.
- `openLayer`/`closeLayer` کلاس `ar-layer-open` را روی `<html>` نگه می‌دارند (جابه‌جایی توست‌ها در موبایل) و رویدادهای `ar:open`/`ar:close` را روی خود لایه می‌فرستند.
- `initGalleries` شمارنده‌ی تصویر (`[data-ar-gallery-current]`) را هم‌زمان با نقطه‌ها/تامبنیل‌ها به‌روز می‌کند و `initReveal`/`initShelves` مثل قبل کار می‌کنند.
- تب‌ها با کلیدهای جهت‌دار و آگاه از RTL کار می‌کنند؛ ورودی‌های واریانت در `product_detail.html` با `form="ar-product-form"` به فرم افزودن متصل شده‌اند.
- پیشرفت اسکرول (`[data-ar-scroll-progress]`) مقدار `scrollHeight` را کش می‌کند و با `resize`/`ResizeObserver` به‌روز می‌کند.

### 13.5 نسخه‌گذاری استاتیک و Service Worker

- پارامتر `?v=` در `style.html` و `script.html` (فعلاً `2026-12-29a`) و `CACHE_NAME` در `static/sw.js` (فعلاً `ario-shop-v29`) باید همراه هم به‌روز شوند؛ `ar-motion.css` و `ar-motion.js` در `STATIC_ASSETS` ثبت شده‌اند.

### 13.6 ابزار QA موشن

`tools/motion_qa.py` با Playwright (دسکتاپ ۱۴۴۰×۱۰۰۰، موبایل ۳۹۰×۸۴۴، تم تاریک، reduced-motion) اسکرین‌شات‌ها و گزارش `_shots/qa/report.json` را می‌سازد و این موارد را بررسی می‌کند: خطاهای کنسول، سرریز افقی، کامل‌شدن reveal، و تعامل‌ها (افزودن به سبد + پرواز، توست، دراور، مگامنو، زوم گالری، تب‌های RTL، نوار خرید موبایل، قرص ناوبری پایین، باتم‌شیت سبد/فیلتر و کشیدن برای بستن، شمارنده‌ی گالری، چرخش تم با View Transition، حداقل ۱۶px ورودی‌های موبایل).
