# گزارش بازبینی معماری و طراحی سیستم — آریو شاپ

> تاریخ: آذر ۱۴۰۵ (دسامبر ۲۰۲۶) · دامنه بررسی: کل کدبیس Django (`Ario_Shop`، `Core_Module`، `Products_Module`، `Accounts_Module`، `Cart_Module`، `Contact_Module`، `Home_Module`، `Menu_Module`، `AboutUs_Module`)

## ۱. حکم کلی

معماری کلی پروژه **حرفه‌ای و استاندارد** است: مونولیت ماژولار بر پایه Django 5.2، تفکیک مسئولیت‌ها بر اساس دامنه کسب‌وکار، لایه سرویس برای سبد/تخفیف، کش صفحه با باطل‌سازی سیگنالی، CSP نونسی، محدودیت نرخ، تست خودکار و مستندسازی خوب. برای یک فروشگاه کوچک/متوسط با استقرار روی PythonAnywhere، ساختار مناسب و قابل نگهداری است.

با این حال بازبینی چند **نقص جدی در صحت تراکنش‌های مالی/انبار، امنیت کدهای یک‌بارمصرف و پایداری تحویل اعلان‌ها** و چند ناهماهنگی مدل/مایگریشن نشان داد که در این پاس رفع شدند. موارد باقی‌مانده (پیشنهادهای معماری برای فاز بعد) در بخش ۶ آمده است.

| حوزه | ارزیابی قبل از اصلاح | وضعیت پس از اصلاح |
|---|---|---|
| ساختار و ماژولاریتی | خوب | خوب |
| صحت تراکنش‌های سفارش/انبار/تخفیف | **ضعیف (باگ‌های بحرانی)** | قابل قبول |
| امنیت احراز هویت (OTP) | **ضعیف (بدون محدودیت تلاش)** | قابل قبول |
| لایه یکپارچه‌سازی بیرونی (n8n) | متوسط (کد تکراری، تنظیمات استاتیک، ترد بی‌مهار) | خوب |
| هماهنگی مدل با مایگریشن‌ها | **ناهماهنگ (drift)** | هماهنگ |
| تست و پوشش | خوب (۵۱ تست) | بهتر (۷۷ تست) |

## ۲. نقاط قوت

- **ماژولاریتی دامنه‌محور:** هر بخش کسب‌وکار یک Django App مستقل با `urls.py`، `models.py`، `services.py` و تست‌های خودش است؛ `Core_Module` نقش زیرساخت مشترک را دارد.
- **لایه سرویس:** منطق سبد، تخفیف و ساخت payload وبهوک از ویو جدا شده است.
- **امنیت لبه:** CSP نونسی، `Permissions-Policy`، `Cross-Origin-Resource-Policy`، هدرهای HSTS/SSL در production، Argon2، `cycle_key()` پس از ورود، `hmac.compare_digest` برای OTP، محدودیت نرخ روی مسیرهای حساس.
- **کارایی:** کش تمام‌صفحه‌ای برای بازدیدکننده ناشناس با تعویض CSRF/Nonce، `select_related/prefetch_related` و `for_cards()` برای جلوگیری از N+1، بندانگشتی WebP، WhiteNoise.
- **SEO و دسترسی‌پذیری:** sitemap، canonical، JSON-LD، `robots.txt`، ساختار heading و ARIA.
- **الگوهای خوب موجود:** `transaction.atomic()` در پرداخت، `on_commit` برای وبهوک، شماره سفارش UUID، اسنپ‌شات قیمت/نام در `OrderItem`.

## ۳. یافته‌های بحرانی و مهم (رفع شد)

### ۳.۱ پرداخت غیر idempotent و بدون بررسی وضعیت سفارش — بحرانی
**محل:** `Cart_Module/views.py` (`payment_view`)
ارسال دوباره فرم پرداخت برای همان سفارش، موجودی انبار را **دو بار** کم می‌کرد، رویداد `paid` و اعلان‌ها را دوباره می‌فرستاد و سفارش‌های `cancelled`/`delivered` هم قابل «پرداخت» بودند.
**رفع:** منطق به سرویس دامنه `pay_order()` در `Cart_Module/services.py` منتقل شد: قفل ردیف سفارش با `select_for_update()`، بررسی وضعیت (`pending`)، بازگشت `(order, changed)` برای پرداخت تکراری بدون اثر جانبی، قفل کالاها به ترتیب `product_id` (جلوگیری از deadlock) و ثبت `on_commit` داخل همان تراکنش. در ویو، سفارش‌های غیرقابل‌پرداخت به صفحه جزئیات سفارش هدایت می‌شوند.

### ۳.۲ لغو سفارش `pending` موجودی انبار را افزایش می‌داد — بحرانی
**محل:** `Accounts_Module/views.py` (`user_order_cancel_view`)
موجودی فقط در زمان پرداخت کم می‌شود، اما لغو سفارش پرداخت‌نشده هم موجودی را برمی‌گرداند → تورم موجودی (هر بار ثبت‌نام/لغو یکی به انبار اضافه می‌شد). همچنین سهم مصرف کد تخفیف آزاد نمی‌شد و شمارش سقف هر کاربر، سفارش‌های لغوشده را هم حساب می‌کرد.
**رفع:** سرویس `cancel_order()`: برگشت موجودی فقط برای وضعیت‌های `paid`/`processing`، آزادسازی `used_count` کد تخفیف، قفل ردیف سفارش؛ `DiscountCode.user_can_use()` سفارش‌های `cancelled` را مستثنی می‌کند.

### ۳.۳ نبود محدودیت تلاش برای OTP شش‌رقمی — بحرانی (امنیت)
**محل:** `Accounts_Module/views.py` (`VerifyEmailView.post`, `ForgetPasswordVerifyView.post`)
کد ۶ رقمی با اعتبار ۱۵ دقیقه و **بدون شمارنده تلاش** قابل brute-force بود. علاوه بر آن، فرم بازیابی رمز، سیاست‌های رمز عبور جنگو (`AUTH_PASSWORD_VALIDATORS`) را اعمال نمی‌کرد و مصرف کد به‌صورت اتمیک نبود.
**رفع:**
- فیلد `attempts` روی `UserVerification` و `PasswordResetToken` + مایگریشن `Accounts_Module/0004`.
- سرویس‌های `verify_email_code()` و `reset_password_with_code()`: بررسی و مصرف اتمیک با `select_for_update()`، افزایش شمارنده تلاش، باطل‌شدن کد پس از `OTP_MAX_ATTEMPTS` (پیش‌فرض ۵، قابل تنظیم با متغیر محیطی).
- اعمال `validate_password` در `ResetPasswordWithCodeForm`.
- ریست شدن شمارنده در `refresh_code()` هنگام ارسال مجدد.

### ۳.۴ بن‌بست ثبت‌نام با ایمیل حساب تأییدنشده — مهم
**محل:** `Accounts_Module/forms.py`, `Accounts_Module/views.py`, `Accounts_Module/backends.py`
اگر ثبت‌نامی نیمه‌کاره می‌ماند (کاربر `is_active=False`)، همان ایمیل برای همیشه «قبلاً ثبت شده» رد می‌شد و کاربر نمی‌توانست نه وارد شود نه دوباره ثبت‌نام کند. ورود با ایمیل هم حساس به حروف بزرگ/کوچک بود.
**رفع:** ثبت‌نام مجدد با ایمیل حساب غیرفعال، رکورد قبلی را پاک و از نو می‌سازد؛ ایمیل نرمال‌سازی (lowercase) می‌شود؛ `clean_email` فقط کاربران فعال را مانع می‌داند؛ بک‌اند ورود با `email__iexact`/`username__iexact` کار می‌کند و در برابر رکورد تکراری مقاوم است.

### ۳.۵ ناهماهنگی مدل و مایگریشن (Schema Drift) — مهم
**محل:** `Products_Module`, `AboutUs_Module`, `Contact_Module`, `Menu_Module`
`makemigrations --check` برای چهار ماژول `AlterField(id)` پیشنهاد می‌داد (مدل‌ها `BigAutoField` از تنظیمات سراسری، مایگریشن‌ها `AutoField`) و مهم‌تر اینکه `unique_together = ('product', 'name')` روی `ProductColor` در مدل بود ولی **هرگز مایگریشن نشده بود** (قید یکتایی در دیتابیس وجود نداشت).
**رفع:** `default_auto_field = AutoField` در `AppConfig` چهار ماژول (هم‌راستا با مایگریشن‌های موجود، بدون تغییر اسکیما) + مایگریشن `Products_Module/0004_alter_productcolor_unique_together` برای اعمال قید یکتایی. اکنون `makemigrations --check` گزارش «No changes detected» می‌دهد.

### ۳.۶ لایه وبهوک n8n: کد تکراری، تنظیمات استاتیک، ترد بی‌مهار — مهم (معماری)
**محل:** `Accounts_Module/services.py`, `Cart_Module/services.py`
- دو کلاس `N8nAuthService` و `N8nOrderService` منطق HTTP تکراری داشتند.
- `WEBHOOK_URL = settings.N8N_...` در زمان import خوانده می‌شد؛ بنابراین `override_settings`، تغییر تنظیمات در زمان اجرا و تست‌پذیری درست کار نمی‌کرد.
- `notify_order_async` برای هر سفارش یک `threading.Thread` جدید می‌ساخت (بدون سقف).
- اگر URL تنظیم نشده بود، بی‌صدا درخواست به آدرس خالی ارسال می‌شد.

**رفع:** ماژول مشترک `Core_Module/webhooks.py` با تابع `post_webhook()` (مدیریت متمرکز Timeout/ConnectionError/HTTPError/لاگ)، خواندن تنظیمات در زمان فراخوانی در هر دو سرویس، و جایگزینی تردهای بی‌مهار با `ThreadPoolExecutor(max_workers=4)`. اعلان همچنان فقط پس از commit موفق تراکنش و در پس‌زمینه ارسال می‌شود.

### ۳.۷ محدودیت نرخ صفحه تماس شامل GET — متوسط
**محل:** `Contact_Module/views.py`
دکوراتور `@ratelimit` بدون `method` روی کل ویو بود؛ یعنی صرفاً باز کردن صفحه تماس ۵ بار در دقیقه از یک IP (پشت پروکسی مشترک PythonAnywhere) خطای 403 می‌داد. **رفع:** `method='POST'` روی هر دو دکوراتور؛ GET محدود نمی‌شود.

### ۳.۸ موارد کوچک‌تر
- **`api_new_orders`:** مقدار `limit` منفی/نامعتبر باعث برش عجیب یا خطای 500 می‌شد؛ اکنون به بازه ۱ تا ۵۰ محدود و پارس امن می‌شود.
- **`PageCacheMiddleware`:** هدر `Vary: Cookie` فقط روی HIT اضافه می‌شد و روی MISS نبود؛ اکنون روی هر دو یکسان است.
- **پاک‌سازی:** حذف کد مرده (`_InsufficientStockError`، importهای بی‌استفاده) و انتقال منطق ثبت سفارش به `place_order()` با قفل ردیف کد تخفیف و بررسی اتمیک موجودی.

## ۴. فایل‌های تغییریافته

| فایل | تغییر |
|---|---|
| `Core_Module/webhooks.py` | **جدید** — کلاینت مشترک وبهوک با لاگ و مدیریت خطای متمرکز |
| `Cart_Module/services.py` | سرویس‌های `place_order`, `pay_order`, `cancel_order` و استثناهای دامنه؛ بازنویسی `N8nOrderService` با تنظیمات پویا و ThreadPoolExecutor |
| `Cart_Module/views.py` | استفاده از سرویس‌های دامنه در checkout/payment؛ محافظ وضعیت سفارش؛ اصلاح `api_new_orders` |
| `Cart_Module/models.py` | مستثنی‌کردن سفارش‌های لغوشده از سقف هر کاربر |
| `Accounts_Module/services.py` | `N8nAuthService` پویا + `verify_email_code` و `reset_password_with_code` |
| `Accounts_Module/models.py` + `migrations/0004_*` | فیلد `attempts` برای OTP و توکن بازیابی |
| `Accounts_Module/views.py` | استفاده از سرویس‌های OTP؛ رفع بن‌بست ثبت‌نام؛ لغو سفارش از طریق سرویس دامنه |
| `Accounts_Module/forms.py` | نرمال‌سازی و بررسی case-insensitive ایمیل؛ `validate_password` در بازیابی رمز |
| `Accounts_Module/backends.py` | ورود case-insensitive و مقاوم |
| `Contact_Module/views.py` | محدودیت نرخ فقط روی POST |
| `Core_Module/page_cache.py` | `Vary: Cookie` یکسان روی MISS/HIT |
| `Products_Module/apps.py`, `AboutUs_Module/apps.py`, `Contact_Module/apps.py`, `Menu_Module/apps.py` | `default_auto_field` هم‌راستا با مایگریشن‌ها |
| `Products_Module/migrations/0004_*` | اعمال قید یکتایی `ProductColor(product, name)` |
| `Ario_Shop/settings.py`, `env.example` | افزودن `OTP_MAX_ATTEMPTS` |
| تست‌ها | `Cart_Module/tests/test_order_lifecycle.py` (جدید)، `Accounts_Module/tests/test_otp_security.py` (جدید)، `Contact_Module/tests/test_contact_rate_limit.py` (جدید)، به‌روزرسانی `Cart_Module/tests/test_payment_async.py` |

## ۵. نتیجه تست‌ها

```
DB_ENGINE=sqlite3 python manage.py test --parallel=1
Ran 77 tests — OK
DB_ENGINE=sqlite3 python manage.py makemigrations --check --dry-run
No changes detected
```

پوشش تست‌های جدید: idempotency پرداخت (دو POST متوالی → یک بار کاهش موجودی و یک اعلان)، رد پرداخت سفارش لغوشده، برگشت کامل تراکنش هنگام کمبود موجودی، لغو سفارش pending بدون تورم موجودی، لغو سفارش پرداخت‌شده با برگشت موجودی/قید یکتایی/آزادسازی تخفیف، رد سفارش در صورت اتمام ظرفیت کد تخفیف، خواندن پویای تنظیمات وبهوک، قفل‌شدن OTP پس از سقف تلاش، رد رمز ضعیف در بازیابی، ثبت‌نام مجدد با ایمیل حساب تأییدنشده، ورود case-insensitive و محدودیت نرخ POST صفحه تماس.

> **یادآوری استقرار:** روی دیتابیس‌های موجود (از جمله SQLite روی PythonAnywhere) باید یک بار `python manage.py migrate` اجرا شود (دو مایگریشن جدید: `Accounts_Module.0004` و `Products_Module.0004`). مایگریشن دوم قید یکتایی اضافه می‌کند؛ در صورت وجود رنگ تکراری برای یک محصول، ابتدا باید رکوردهای تکراری پاک‌سازی شوند.

## ۶. پیشنهادهای معماری برای فاز بعد (اعمال نشده)

1. **Outbox برای اعلان‌ها:** تحویل فعلی در ThreadPoolExecutor است؛ در صورت خطای n8n یا ری‌استارت پردازه، ایمیل/تلگرام از دست می‌رود. الگوی پیشنهادی: جدول `NotificationOutbox` (payload، وضعیت، تعداد تلاش، `next_retry_at`) که در همان تراکنش پرداخت ساخته شود + دستور مدیریتی `process_outbox` برای cron/پیشکار PythonAnywhere. این کار تحویل at-least-once با retry پایدار می‌دهد.
2. **تقسیم ماژول‌های بزرگ:** `Cart_Module/views.py` (~۷۶۰ خط) و `Products_Module/views.py` (~۵۶۰ خط) به بسته‌های `views/cart.py`, `views/discount.py`, `views/orders.py`, `views/admin_api.py` و `views/catalog.py`, `views/product.py`, `views/search.py` تقسیم شوند.
3. **منقضی‌شدن سفارش‌های pending:** سفارش‌های پرداخت‌نشده هیچ‌وقت بسته نمی‌شوند؛ افزودن دستور مدیریتی دوره‌ای برای لغو سفارش‌های `pending` قدیمی (مثلاً > ۲۴ ساعت) و آزادسازی سهم کد تخفیف.
4. **پیکربندی از کد به محیط:** فهرست `_PYTHONANYWHERE_HOSTS` و برخی پیش‌فرض‌ها در `settings.py` هاردکد شده‌اند؛ انتقال به `ALLOWED_HOSTS`/`CSRF_TRUSTED_ORIGINS` محیطی توصیه می‌شود.
5. **کش توزیع‌شده:** `LocMemCache` فقط درون‌پردازه‌ای است؛ برای چند worker یا مقیاس افقی، Redis (بخش کامنت‌شده در `settings.py`) لازم است.
6. **محدودیت نرخ پشت پروکسی مشترک:** کلید `ip` برای ورود/تماس در PythonAnywhere ممکن است IP مشترک پروکسی باشد؛ ترکیب `post:username`/`post:email` با سقف IP بالاتر امن‌تر و کم‌آزارتر است.
7. **شمارش بازدید محصول:** هر بازدید محصول (یک‌بار در ساعت به ازای هر بازدیدکننده) یک UPDATE دیتابیس می‌زند؛ در ترافیک بالا بهتر است در کش شمارش و دوره‌ای در دیتابیس تجمیع شود.
8. **افشای جزئی وجود ایمیل:** `VerifyEmailView` ایمیل را از query string هم می‌پذیرد و پیام «کاربری با این ایمیل یافت نشد» برمی‌گرداند؛ تکیه صرف به session و پیام عمومی، سطح حمله enumeration را کم می‌کند.
