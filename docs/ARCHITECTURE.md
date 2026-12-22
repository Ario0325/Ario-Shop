# ARCHITECTURE.md — معماری Ario Shop

> مستندات فنی معماری پروژه برای توسعه‌دهندگان و دستیارهای AI
>
> **یادداشت (آذر ۱۴۰۵):** این سند ساختار پایه پروژه (خرداد ۱۴۰۵) را توصیف می‌کند. تغییرات جدیدتر — انتخاب دیتابیس با `DB_ENGINE` (SQLite/PostgreSQL)، میدل‌ور `SecurityHeadersMiddleware` با CSP نونسی، کش تمام‌صفحه‌ای `PageCacheMiddleware` برای بازدیدکنندگان ناشناس، باطل‌سازی کش با سیگنال‌ها، داده ساختاریافته JSON-LD (`Core_Module/templatetags/seo_tags.py`) و وبهوک‌های n8n — در `docs/reports/BENCHMARK_REPORT.md` (بخش ۱۱) فهرست شده‌اند.
>
> **بازبینی معماری (آذر ۱۴۰۵):** چرخه حیات سفارش (ثبت/پرداخت/لغو) به سرویس‌های دامنه در `Cart_Module/services.py` (`place_order`, `pay_order`, `cancel_order`) منتقل شد؛ پرداخت idempotent و اتمیک است، لغو سفارش فقط در صورت رزرو واقعی موجودی انبار را برمی‌گرداند و سهم کد تخفیف را آزاد می‌کند. OTPها محدودیت تلاش دارند (`OTP_MAX_ATTEMPTS`) و ارسال وبهوک‌ها از کلاینت مشترک `Core_Module/webhooks.py` با تنظیمات پویا و `ThreadPoolExecutor` انجام می‌شود. جزئیات در `docs/reports/ARCHITECTURE_REVIEW_2026-12.md`.

## ۱. نمای کلی معماری

پروژه Ario Shop از معماری **Monolithic Modular** استفاده می‌کند. کل پروژه یک واحد Django است اما هر بخش کسب‌وکار در یک Django App مستقل قرار دارد. این ساختار امکان توسعه مستقل هر ماژول را فراهم می‌کند.

```
┌─────────────────────────────────────────────────────┐
│                   Ario_Shop (Main)                   │
│              settings.py / urls.py / wsgi            │
├─────────┬──────────┬──────────┬──────────┬──────────┤
│  Core   │  Home    │Products  │Accounts  │  Cart    │
│ Module  │ Module   │ Module   │ Module   │ Module   │
├─────────┼──────────┼──────────┼──────────┼──────────┤
│  Menu   │ Contact  │AboutUs   │          │          │
│ Module  │ Module   │ Module   │          │          │
└─────────┴──────────┴──────────┴──────────┴──────────┘
```

## ۲. لایه‌بندی برنامه

### ۲.۱ لایه نمایش (Presentation Layer)
- **Template Inheritance**: تمام صفحات از `templates/shared/base.html` ارث‌بری می‌کنند
- **Component Templates**: هدر، فوتر، منوی موبایل، پاپ‌آپ خبرنامه در `templates/shared/`
- **Template Tags**: تگ‌های سفارشی برای منو، تاریخ شمسی، فیلترهای ریاضی
- **Context Processors**: منو، دسته‌بندی‌ها، سبد خرید در تمام تمپلیت‌ها در دسترس

### ۲.۲ لایه منطق (Business Logic Layer)
- **Views**: تابع‌محور (Function-Based Views) به جز Accounts که Class-Based است
- **Services**: منطق پیچیده سبد خرید و تخفیف در `Cart_Module/services.py`
- **Forms**: اعتبارسنجی ورودی‌ها در هر ماژول

### ۲.۳ لایه داده (Data Layer)
- **Models**: ORM جنگو با SQLite
- **Cache**: `django.core.cache` برای محصولات، دسته‌بندی‌ها، منو
- **Session**: ذخیره سبد خرید در سشن + همگام‌سازی با دیتابیس

## ۳. جریان داده

### ۳.۱ سبد خرید (Cart Flow)
```
کاربر مهمان: Session فقط
     │
     ▼
کاربر لاگین: Session + DB Sync
     │
     ├── load_cart_from_db() ← هنگام ورود
     ├── sync_cart_to_db()   ← هنگام تغییر سبد / خروج
     │
     ▼
checkout: Order ایجاد می‌شود
     │
     ▼
payment: موجودی انبار کم می‌شود (atomic)
     │
     ▼
invoice: فاکتور نمایش داده می‌شود
```

### ۳.۲ سیستم تخفیف (Discount Flow)
```
کد تخفیف وارد می‌شود
     │
     ▼
validate_discount_code()
     ├── بررسی فعال بودن
     ├── بررسی تاریخ
     ├── بررسی سقف استفاده
     ├── بررسی حداقل مبلغ
     └── بررسی محصول (scope=product)
     │
     ▼
apply_discount_to_session() → ذخیره در سشن
     │
     ▼
checkout → اعتبارسنجی مجدد → اعمال روی سفارش
```

### ۳.۳ احراز هویت (Auth Flow)
```
ورود با ایمیل یا نام کاربری
     │
     ▼
EmailOrUsernameBackend.authenticate()
     ├── تشخیص @ در ورودی → جستجو با email
     └── بدون @ → جستجو با username
     │
     ▼
cycle_key() → جلوگیری از Session Fixation
     │
     ▼
load_cart_from_db() → همگام‌سازی سبد
```

## ۴. مدل‌های داده

### ۴.۱ Products_Module
```
Category ──┬── name, slug, image, parent(self), is_active
            └── children (self-relation)

Brand ──────── name, slug, logo, is_active

Product ──┬── name, slug, category(FK), brand(FK)
           ├── description, full_description, additional_info, shipping_info
           ├── price, old_price, stock, is_available, is_active
           ├── label (new/sale/hot/top/out)
           └── views_count

ProductImage ─ product(FK), image, alt_text, is_main, order
ProductColor ─ product(FK), name, code(#hex), is_available
ProductSize ── product(FK), size(xs-xxl), is_available
ProductReview ─ product(FK), user(FK), name, email, rating(1-5), title, comment, is_approved
```

### ۴.۲ Accounts_Module
```
User (Django built-in) ── username, email, password

UserProfile ── user(OneToOne), full_name, phone, address, postal_code, city
```

### ۴.۳ Cart_Module
```
DiscountCode ── code, title, description
                ├── discount_type (percent/fixed)
                ├── scope (cart/product), product(FK)
                ├── value, max_discount_amount
                ├── min_order_amount
                ├── starts_at, ends_at
                ├── usage_limit_total, usage_limit_per_user
                └── used_count, is_active

Order ──┬── user(FK), order_number, status
         ├── full_name, phone, email, address, postal_code, city
         ├── subtotal, discount_code(FK), discount_amount, total
         ├── shipping_cost, tax
         └── created_at, updated_at

OrderItem ── order(FK), product(FK), product_name, quantity, price, total
CartItem ─── user(FK), product(FK), quantity
```

### ۴.۴ Menu_Module
```
MenuItem ── title, url, parent(self), order, is_active, menu_type(main/footer)
```

### ۴.۵ Contact_Module
```
ContactMessage ── name, email, phone, subject, message, is_read
ContactInfo ───── office_address, email, phone1, phone2, map_embed, social URLs
```

### ۴.۶ AboutUs_Module
```
AboutPage (Singleton) ── vision, mission, who_we_are, brands, team, testimonials sections
Brand ─────────────────── name, logo, website, order, is_active
TeamMember ────────────── name, position, photo, bio, social URLs, order
Testimonial ───────────── customer_name, customer_role, photo, review, order
```

## ۵. سیستم کش

| کلید کش | مدت | محتوا | ماژول |
|---|---|---|---|
| `home_new_products` | 5 min | 8 محصول جدید | Home_Module |
| `home_trending_products` | 10 min | 8 محصول پرفروش | Home_Module |
| `home_main_categories` | 15 min | دسته‌بندی‌های اصلی | Home_Module |
| `navbar_categories` | 15 min | دسته‌بندی‌های نوار ناوبری | Products_Module |
| `all_active_categories_with_count` | 15 min | همه دسته‌بندی‌ها با تعداد | Products_Module |
| `all_active_brands_with_count` | 15 min | همه برندها با تعداد | Products_Module |
| `active_products_price_range` | 15 min | محدوده قیمت | Products_Module |
| `product_{id}_approved_reviews` | 5 min | نظرات تایید شده محصول | Products_Module |
| `main_menu_items` | 15 min | آیتم‌های منو | Menu_Module |
| `parent_categories` | 15 min | دسته‌بندی‌های والد | Menu_Module |
| `cart_context_user_{id}` | 2 min | سبد کاربر لاگین | Cart_Module |
| `cart_context_session_{key}` | 2 min | سبد کاربر مهمان | Cart_Module |
| `last_review_{user_id}` | 5 min | cooldown نظر | Products_Module |

## ۶. سیستم امنیت

### ۶.۱ تنظیمات فعال
- `SECURE_CONTENT_TYPE_NOSNIFF = True`
- `SECURE_BROWSER_XSS_FILTER = True`
- `X_FRAME_OPTIONS = 'DENY'`
- `SESSION_COOKIE_SECURE = True`
- `SESSION_COOKIE_HTTPONLY = True`
- `CSRF_COOKIE_SECURE = True`
- `CSRF_COOKIE_HTTPONLY = True`
- `REFERRER_POLICY = 'strict-origin-when-cross-origin'`
- CSP (Content Security Policy) فعال

### ۶.۲ Rate Limiting (`django-ratelimit`)
| ویو | محدودیت | کلید |
|---|---|---|
| ورود | 5/min | user |
| ثبت نظر | 5/min (cache-based) | user |
| اعمال تخفیف | 10/min | user |
| checkout | 5/min | user |
| پرداخت | 10/min | user |
| تماس | 5/min (IP) + 10/day (email) | ip, post:email |

### ۶.۳ سایر اقدامات
- `cycle_key()` پس از ورود/ثبت‌نام (جلوگیری از Session Fixation)
- اعتبارسنجی مالکیت سفارش (`order.user_id != request.user.id`)
- `transaction.atomic()` برای کاهش موجودی انبار
- تولید شماره سفارش با UUID (غیرقابل پیش‌بینی)

## ۷. Template Architecture

```
templates/shared/base.html          ← پایه تمام صفحات
├── style.html                      ← CSS‌ها
├── header.html / new_header.html   ← هدر و نوار ناوبری
│   ├── modern_navbar.html
│   ├── navbar_modern.html
│   └── mobile_menu.html
├── footer.html                     ← فوتر
├── script.html                     ← JavaScript‌ها
└── newsletter_popup.html           ← پاپ‌آپ خبرنامه

templates/admin/                    ← سفارشی‌سازی ادمین
├── base_site.html
├── index.html
└── login.html
```

## ۸. Template Tags سفارشی

| تگ | فایل | کاربرد |
|---|---|---|
| `jalali_tags` | `Core_Module/templatetags/jalali_tags.py` | تبدیل تاریخ شمسی در تمپلیت |
| `menu_tags` | `Menu_Module/templatetags/menu_tags.py` | رندر منوی سلسله‌مراتبی |
| `persian_date_tags` | `Menu_Module/templatetags/persian_date_tags.py` | نمایش تاریخ شمسی |
| `math_filters` | `Products_Module/templatetags/math_filters.py` | عملیات ریاضی در تمپلیت |

## ۹. Context Processors

| Processor | ماژول | متغیرهای ارائه شده |
|---|---|---|
| `menu_items` | Menu_Module | `main_menu_items`, `categories` |
| `navbar_categories` | Products_Module | `navbar_categories` |
| `cart_context` | Cart_Module | `cart_count`, `cart_total`, `cart_items_preview` |

## ۱۰. Admin Customization

- ویجت‌های تاریخ شمسی (`JalaliDateWidget`, `JalaliDateTimeWidget`)
- میکسین‌های `JalaliDateMixin`, `JalaliReadonlyMixin`
- Inline‌ها: `ProductImageInline`, `ProductColorInline`, `ProductSizeInline`
- نمایش تاریخ شمسی در `list_display` با `created_at_persian`

## ۱۱. مدیریت خطا و پیام‌ها

- `django.contrib.messages` برای پیام‌های flash
- `HttpResponseForbidden` برای دسترسی غیرمجاز
- `Http404` برای یافت نشدن منابع
- پیام‌های فارسی برای کاربر نهایی
