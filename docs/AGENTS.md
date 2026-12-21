# AGENTS.md — Ario Shop

> راهنمای دستیار هوش مصنوعی برای کار روی پروژه Ario Shop

## خلاصه پروژه

Ario Shop یک فروشگاه آنلاین فارسی‌زبان ساخته شده با **Django 5.2** است. پروژه از معماری ماژولار استفاده می‌کند و هر بخش کسب‌وکار در یک Django App مستقل قرار دارد.

- **زبان**: Python 3.13 / Django 5.2
- **دیتابیس**: SQLite (پیش‌فرض) / PostgreSQL با `DB_ENGINE=postgresql`
- **کش**: LocMem (نمونه Redis در `settings.py` کامنت شده است)
- **زبان رابط کاربری**: فارسی (RTL)
- **تقویم**: شمسی (Jalali) — تبدیل در لایه نمایش
- **هاست فعلی**: PythonAnywhere (`n8ncloudflare0325.pythonanywhere.com`)

## ساختار دایرکتوری

```
Ario/
├── Ario_Shop/              # پروژه اصلی جنگو (settings, urls, wsgi)
│   ├── settings.py         # تنظیمات پروژه
│   ├── urls.py             # مسیرهای اصلی
│   ├── wsgi.py
│   └── asgi.py
├── Core_Module/             # ماژول هسته — ابزارهای مشترک
│   ├── utils.py            # تبدیل تاریخ شمسی، ابزارهای عمومی
│   ├── admin_widgets.py    # ویجت‌های تاریخ شمسی در ادمین
│   ├── middleware.py       # هدرهای امنیتی و CSP نونسی
│   ├── page_cache.py       # کش تمام‌صفحه‌ای بازدیدکنندگان ناشناس
│   └── templatetags/
│       └── jalali_tags.py  # تگ‌های تمپلیت شمسی
├── Home_Module/             # صفحه اصلی
│   ├── views.py            # ویو index — محصولات جدید، پرفروش، دسته‌بندی‌ها
│   └── urls.py
├── Products_Module/         # ماژول محصولات
│   ├── models.py           # Category, Brand, Product, ProductImage, ProductColor, ProductSize, ProductReview
│   ├── views.py            # لیست، جزئیات، دسته‌بندی، جستجو
│   ├── forms.py            # فرم نظرات
│   ├── urls.py
│   ├── admin.py            # پنل ادمین محصولات
│   ├── context_processors.py # دسته‌بندی‌های نوار ناوبری
│   ├── templatetags/
│   │   └── math_filters.py # فیلترهای ریاضی تمپلیت
│   ├── management/commands/
│   │   └── populate_db.py  # کامند پر کردن دیتابیس
│   └── templates/products/
├── Accounts_Module/         # ماژول کاربران
│   ├── models.py           # UserProfile
│   ├── views.py            # ورود، ثبت‌نام، خروج، داشبورد، سفارشات، بازیابی رمز
│   ├── forms.py            # فرم‌های ورود، ثبت‌نام، پروفایل، بازیابی
│   ├── backends.py         # بک‌اند احراز هویت با ایمیل یا نام کاربری
│   ├── urls.py
│   └── templates/accounts/
├── Cart_Module/             # ماژول سبد خرید و سفارشات
│   ├── models.py           # DiscountCode, Order, OrderItem, CartItem
│   ├── views.py            # سبد، تخفیف، checkout، پرداخت، فاکتور، API ادمین
│   ├── services.py         # سرویس‌های سبد (session sync)، اعتبارسنجی تخفیف
│   ├── urls.py
│   ├── context_processors.py
│   ├── tests/              # تست‌های کد تخفیف، سبد و پرداخت
│   └── templates/cart/
├── Menu_Module/             # ماژول منو (نوار ناوبری و فوتر)
│   ├── models.py           # MenuItem (main/footer، سلسله‌مراتبی)
│   ├── context_processors.py
│   └── templatetags/
│       ├── menu_tags.py
│       └── persian_date_tags.py
├── Contact_Module/          # ماژول تماس با ما
│   ├── models.py           # ContactMessage, ContactInfo
│   ├── views.py            # فرم تماس با Rate Limiting
│   ├── forms.py            # فرم تماس
│   └── templates/Contact_Module/
├── AboutUs_Module/          # ماژول درباره ما
│   ├── models.py           # AboutPage (Singleton), Brand, TeamMember, Testimonial
│   ├── views.py
│   └── templates/AboutUs_Module/
├── templates/
│   ├── shared/             # تمپلیت‌های مشترک (base, header, footer, style, script)
│   └── admin/              # سفارشی‌سازی ادمین
├── static/                  # فایل‌های استاتیک
│   ├── css/
│   ├── js/
│   ├── assets/
│   ├── popup/
│   ├── email-template/
│   └── invoice-template/
├── media/                   # فایل‌های آپلود شده
├── manage.py
├── requirements.txt
└── .env
```

## ماژول‌ها و مسئولیت‌ها

| ماژول | مسئولیت | مدل‌ها |
|---|---|---|
| `Core_Module` | ابزارهای مشترک: تبدیل تاریخ شمسی، ویجت‌های ادمین، میکسین‌ها | — |
| `Home_Module` | صفحه اصلی: محصولات جدید، پرفروش، دسته‌بندی‌ها | — |
| `Products_Module` | مدیریت محصولات، دسته‌بندی، برندها، نظرات، جستجو | Category, Brand, Product, ProductImage, ProductColor, ProductSize, ProductReview |
| `Accounts_Module` | احراز هویت، پروفایل، داشبورد، سفارشات کاربر | UserProfile |
| `Cart_Module` | سبد خرید، کد تخفیف، سفارش، پرداخت، فاکتور | DiscountCode, Order, OrderItem, CartItem |
| `Menu_Module` | منوی نوار ناوبری و فوتر (سلسله‌مراتبی) | MenuItem |
| `Contact_Module` | فرم تماس با ما + اطلاعات تماس | ContactMessage, ContactInfo |
| `AboutUs_Module` | صفحه درباره ما: تیم، برندها، نظرات مشتریان | AboutPage, Brand, TeamMember, Testimonial |

## دستورات مهم

```bash
# اجرای سرور توسعه
python manage.py runserver

# مایگریشن
python manage.py makemigrations
python manage.py migrate

# ایجاد سوپریوزر
python manage.py createsuperuser

# پر کردن دیتابیس با داده نمونه
python manage.py populate_db

# تست‌ها
python manage.py test --parallel=1
```

## قوانین کدنویسی

1. **زبان کامنت‌ها و verbose_name**: فارسی
2. **تاریخ‌ها**: در دیتابیس میلادی، در نمایش شمسی (از `Core_Module.utils`)
3. **سبد خرید**: مبتنی بر سشن (`session`) + همگام‌سازی با دیتابیس برای کاربران لاگین
4. **کش**: استفاده گسترده از `django.core.cache` برای محصولات، دسته‌بندی‌ها، منو
5. **Rate Limiting**: روی ورود، ثبت‌نظر، اعمال تخفیف، checkout، پرداخت، تماس
6. **امنیت**: CSP، HSTS، CSRF، X-Frame-Options، cookie security فعال
7. **احراز هویت**: ورود با ایمیل یا نام کاربری (`EmailOrUsernameBackend`)
8. **Template Inheritance**: همه صفحات از `templates/shared/base.html` ارث‌بری می‌کنند
9. **Context Processors**: منو، دسته‌بندی‌های نوار ناوبری، سبد خرید در همه تمپلیت‌ها در دسترس‌اند
10. **عدم افزودن کامنت اضافی**: فقط در صورت درخواست کاربر

## مسیرهای URL اصلی

| مسیر | ماژول | توضیح |
|---|---|---|
| `/` | Home_Module | صفحه اصلی |
| `/shop/` | Products_Module | لیست محصولات |
| `/shop/search/` | Products_Module | جستجو |
| `/shop/category/<slug>/` | Products_Module | محصولات دسته‌بندی |
| `/shop/<slug>/` | Products_Module | جزئیات محصول |
| `/accounts/login/` | Accounts_Module | ورود/ثبت‌نام |
| `/accounts/dashboard/` | Accounts_Module | داشبورد کاربر |
| `/accounts/orders/` | Accounts_Module | سفارشات کاربر |
| `/cart/` | Cart_Module | سبد خرید |
| `/cart/checkout/` | Cart_Module | ثبت سفارش |
| `/cart/payment/<id>/` | Cart_Module | پرداخت |
| `/cart/invoice/<id>/` | Cart_Module | فاکتور |
| `/Contact_us/` | Contact_Module | تماس با ما |
| `/About_us/` | AboutUs_Module | درباره ما |
| `/admin/` | Django Admin | پنل مدیریت |

## نکات مهم برای AI

- پروژه **RTL** است — تمام تمپلیت‌ها و CSS‌ها فارسی هستند
- مدل `AboutPage` یک **Singleton** است (فقط یک رکورد)
- `CartItem` سبد را در دیتابیس ذخیره می‌کند ولی منبع اصلی **session** است
- ویو `payment_view` موجودی انبار را کم می‌کند — با `transaction.atomic()` محافظت می‌شود
- API داخلی `/cart/api/new-orders/` برای نوتیفیکیشن سفارشات جدید در ادمین است
- `DiscountCode` هم scope کل سبد و هم scope محصول خاص دارد
- وابستگی‌های پروژه در `requirements.txt` ثبت شده‌اند؛ قبل از افزودن پکیج جدید از کاربر بپرسید
