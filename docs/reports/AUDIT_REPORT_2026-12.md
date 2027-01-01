# گزارش جامع ارتقای ظاهری، ممیزی معماری، امنیت، سئو، سرعت و بهینه‌سازی پروژه آریو شاپ

**تاریخ ممیزی:** ۲۶ دسامبر ۲۰۲۶ (`2026-12-26`)
**نسخهٔ پایه:** `254693d` (شاخهٔ محلی `deploy-snapshot`، هم‌تراز با `ario-shop/main`)
**مقصد نهایی:** GitHub — مخزن `Ario0325/Ario-Shop` (شاخهٔ `main`)
**دستور کار:** بررسی به چشم مهندس نرم‌افزار و فول‌استک/بک‌اند، متخصص امنیت، متخصص سئو و متخصص سرعت؛ حذف صرفاً کدهای اثبات‌شدهٔ بلااستفاده بدون شکستن منطق یا حذف قابلیت؛ و انتشار تمیز و حرفه‌ای در گیت‌هاب.

---

## ۱. خلاصهٔ مدیریتی و نتایج کلیدی

در این دوره دو بستهٔ تغییرات یکپارچه اعمال شد:

1. **ارتقای ظاهری ویترین به Luminous Liquid Glass** (همسو با Apple Glass و Glassmorphism، mobile-first، انیمیشن‌های روان، جایگزینی اسپینر با Skeleton، رفع پرش‌ها و لگ‌های اسکرول) همراه با حذف فایل کانسپت ۵ لایه (`index.html`).
2. **ممیزی عمیق پنج‌گانه** (معماری، امنیت، سئو، سرعت و پاک‌سازی کد بلااستفاده) همراه با تست‌های رگرسیون جدید و ارسال نهایی به گیت‌هاب.

### شاخص‌های نهایی صحت‌سنجی

| بررسی | نتیجه |
|---|---|
| مجموعهٔ کامل تست‌های جنگو (`manage.py test`) | **۱۴۳ از ۱۴۳ موفق** (۱۱۹ تست قبلی + ۲۴ تست جدید ممیزی در `test_hardening.py`) |
| کنترل مهاجرت‌های دیتابیس (`makemigrations --check --dry-run`) | **بدون تغییر معوقه**؛ هر دو مهاجرت جدید روی کپی موقت `db.sqlite3` با `PRAGMA integrity_check = ok` تست شدند |
| ممیزی استقرار جنگو (`manage.py check --deploy` با `DEBUG=False`) | **۰ هشدار و ۰ خطا** |
| بررسی نحو و ایمپورت‌های بلااستفاده (`ruff` با قوانین `F401,F811,F821,F841`) | **۰ خطا** (All checks passed) |
| سلامت وابستگی‌ها (`pip check`) | **بدون وابستگی شکسته** |
| ممیزی آسیب‌پذیری وابستگی‌ها (`pip-audit 2.10.1`) | فقط `Pillow 13.0.0` با `CVE-2026-137940` که **در این پروژه قابل بهره‌برداری نیست** (جزئیات در بخش ۳.۹) |
| تست مرورگر واقعی Playwright (موبایل ۳۹۰ و دسکتاپ ۱۴۴۰) | **۰ خطای جاوااسکریپت/CSP**، **۰ لینک خراب** در مسیرهای اصلی، **۰ اسکرول افقی ناخواسته** در ویترین و ادمین |
| ممیزی CSP پنل مدیریت بعد از حذف `unsafe-eval` | ۸ صفحهٔ ادمین شامل فرم افزودن و ویرایش محصول بدون حتی یک خطای اسکریپت یا CSP بارگذاری و کار کردند |

---

## ۲. ارتقای رابط و تجربهٔ کاربری (Liquid Glass / Mobile-First)

- لایهٔ نوری شیشه‌ای جدید در `static/assets/css/ar-glass.css` (سطوح L1 تا L20) و هماهنگی توکن‌ها در `ar-tokens.css` و اجزا در `ar-components.css`، بدون کاهش خوانایی متن (کنتراست متن‌ها در هر دو تم روشن و تیره حفظ شد).
- **جایگزینی کامل اسپینرها با اسکلتون:** اسکلتون اختصاصی برای پیشنهادهای زندهٔ جستجو (با تأخیر ۱۶۰ میلی‌ثانیه برای جلوگیری از چشمک زدن روی پاسخ‌های سریع و کنترل مسابقه با `AbortController`)، اسکلتون کارت‌های محصول هنگام فیلتر/مرتب‌سازی کاتالوگ، اسکلتون دکمهٔ افزودن به سبد و نوار خرید موبایل، و اسکلتون تصاویر lazy با IntersectionObserver (حاشیهٔ `300px` و تایمر ایمنی ۸ ثانیه تا هیچ تصویری روی حالت لودینگ گیر نکند).
- **حذف اسپینر قدیمی و صفحهٔ لودینگ اولیه:** حذف کامل `templates/shared/preloader.html` و رفرنس‌های آن.
- **رفع باگ‌های UX در لمس و اسکرول موبایل:**
  - جلوگیری از باقی‌ماندن hover روی کارت‌ها هنگام اسکرول لمس (`html.ar-scrolling`).
  - تبدیل تغییر هیستوگرام/شمارندهٔ معکوس از `void el.offsetWidth` (reflow اجباری در هر تیک) به Web Animations API.
  - نوار ابزار چسبان یک‌ردیفهٔ مات در موبایل و buybar لبه‌به‌لبه که هنگام نمایش آن، نوار ناوبری پایین مخفی می‌شود تا روی هم نیفتند.
  - دکمهٔ Pause/Play برای اسلایدر هیرو (سازگاری با WCAG 2.2.2 برای توقف محتوای متحرک).
  - دکمهٔ «افزودن به سبد» تمام‌عرض و با ارتفاع لمس استاندارد زیر قیمت در کارت محصولات.
  - اصلاح کنتراست دکمه‌های اصلی در حالت hover (تم روشن و تیره).
- حذف فایل `index.html` مربوط به طراحی ۵ لایه (`_shots/.../design-concepts/index.html`) مطابق خواستهٔ صریح کاربر.

---

## ۳. ممیزی امنیت (Security Specialist)

### ۳.۱. نقاط قوت موجود که حفظ شدند
- هش رمز عبور با **Argon2**، `SESSION_COOKIE_HTTPONLY=True`، `CSRF_COOKIE_HTTPONLY=True`، کوکی‌های `Secure` و `SameSite=Lax` در محیط غیردیباگ.
- **CSP مبتنی بر Nonce در ویترین:** `script-src 'self' 'nonce-...'` بدون `unsafe-inline` برای اسکریپت و بدون `unsafe-eval`، همراه با `frame-ancestors 'none'`، `object-src 'none'`، `base-uri 'self'` و `form-action 'self'`. برای درخواست‌های HTTPS، `upgrade-insecure-requests` نیز افزوده می‌شود.
- HSTS یک‌ساله با `includeSubDomains` و `preload`، `X-Content-Type-Options: nosniff`، `SECURE_PROXY_SSL_HEADER` و ریدایرکت ۳۰۱ به دامنهٔ اصلی (`CanonicalHostMiddleware`).
- منطق سفارش و پرداخت در لایهٔ Service (`Cart_Module/services.py`) با `transaction.atomic`، قفل ردیف `select_for_update` و پرداخت ایدمپوتنت (`idempotent`).
- OTP با مقایسهٔ زمان‌ثابت `hmac.compare_digest` و سقف تلاش (`attempts`).

### ۳.۲. رفع آسیب‌پذیری Stored XSS در منوها و لینک‌ها
- **مشکل:** URL منوها بدون اعتبارسنجی اسکیما ذخیره و در قالب رندر می‌شد؛ یک منوی `javascript:...` یا `data:text/html,...` می‌توانست کد مخرب اجرا کند (اسکیماهای `javascript:` و `data:` زیر CSP با nonce نیز در برخی مرورگرها/کلیک‌ها ریسک جدی دارند). همچنین امکان ارجاع پدر به خودش وجود داشت.
- **اصلاح در `Menu_Module/models.py`:**
  - تابع `is_safe_menu_url` فقط مسیر داخلی `/...`، لنگر `#...` یا URL کامل `http://` / `https://` با هاست معتبر را قبول می‌کند.
  - رد کامل `javascript:`، `data:`، `vbscript:`، آدرس‌های پروتکل‌نسبی `//host`، **همهٔ بک‌اسلش‌ها (`\` حتی در `/\evil.example.com`)** و کاراکترهای کنترلی پنهان (`ord < 32` یا `127`).
  - پیاده‌سازی `MenuItem.clean()` برای رد URL ناامن و جلوگیری از `parent_id == pk` در اعتبارسنجی فرم‌ها و ادمین.
  - دفاع لایهٔ دوم در `resolved_url`: حتی اگر ردیفی مستقیماً از دیتابیس خوانده شود، URL ناامن به `#` تبدیل می‌شود.

### ۳.۳. رفع خطر XSS و محتوای مخرب در کد نقشهٔ تماس (`map_embed`)
- **مشکل:** HTML نقشه با فیلتر `|safe` در `Contact.html` رندر می‌شد. هر محتوای جاسوسی مانند `<script>`، `onload=`، `srcdoc=` یا iframe سایت دیگر می‌توانست در صفحه اجرا شود.
- **اصلاح:** بازنویسی کامل `ensure_iframe_title` در `Core_Module/templatetags/html_tags.py` به‌صورت **Sanitizer مبتنی بر `HTMLParser` با لیست سفید (Allowlist)**:
  - تنها **یک** تگ `<iframe>` بازسازی می‌شود و تمام تگ‌ها و رویدادهای دیگر نادیده گرفته می‌شوند.
  - فقط `https` روی هاست‌های `www.google.com` و `maps.google.com` مجاز است (منطبق با `frame-src` در CSP).
  - مقدار `title` escape می‌شود و عنوان پیش‌فرض فارسی قرار می‌گیرد؛ `width` و `height` فقط عدد یا درصد معتبر (`^\d{1,4}%?$`) می‌گیرند؛ `style` فقط `border:0;` می‌تواند باشد؛ `loading="lazy"`، `allowfullscreen` و `referrerpolicy="no-referrer-when-downgrade"` تحمیل می‌شوند.
  - خروجی همیشه `SafeString` ساخته‌شده توسط خود کد (نه ورودی کاربر) یا رشتهٔ خالی است (**Fail-Closed**).
  - حذف `|safe` از `Contact_Module/templates/Contact_Module/Contact.html`.

### ۳.۴. امنیت آپلود تصویر و محافظت در برابر Decompression Bomb
- **مشکل:** تنظیم `DATA_UPLOAD_MAX_MEMORY_SIZE` در جنگو فقط روی فیلدهای متنی POST اعمال می‌شود، **نه روی حجم فایل‌های آپلودی**! فایل تصویری بسیار بزرگ یا تصویر چندصد مگاپیکسلی می‌توانست حافظهٔ سرور را هنگام رمزگشایی تخلیه کند.
- **اصلاح در `Core_Module/images.py`:**
  - افزودن `validate_image_file` با سقف **۱۵ مگابایت** پیش از باز کردن فایل و سقف **۴۰ مگاپیکسل** با خواندن **فقط هدر تصویر** (`Image.open` بدون `load()` کامل پیکسل‌ها) و مدیریت `Image.MAX_IMAGE_PIXELS = MAX_INPUT_PIXELS`.
  - بازگرداندن همیشگی اشاره‌گر فایل به موقعیت `0` در بلوک `finally` تا ذخیره‌سازی استاندارد جنگو آسیب نبیند.
  - اعمال این validator روی **هر ۹ فیلد تصویری** در `Products_Module` (`Category.image`، `Brand.logo`، `ProductImage.image`) و `AboutUs_Module` (۵ فیلد صفحهٔ درباره ما، لوگوی برند، عکس اعضای تیم و نظرات مشتریان).
  - افزودن گارد مجدد تعداد پیکسل در `optimize_image` پیش از پردازش سنگین.

### ۳.۵. اصلاح باگ بحرانی Rate Limit مهمان‌ها و محدودیت HTTP Method
- **مشکل (یافتهٔ کلیدی):** در پکیج `django-ratelimit` نسخهٔ ۴.۱، کلید `'user'` برای کاربران لاگین‌نشده مقدار رشته‌ای `"None"` برمی‌گرداند. نتیجه این بود که **همهٔ کاربران مهمان سایت یک سطل مشترک** داشتند و رفتار محدودیت نرخ نادرست و غیرقابل پیش‌بینی بود.
- **اصلاح در `Cart_Module/views.py` و `Products_Module/views.py`:**
  - استفاده از `key='user_or_ip'` (کاربر لاگین‌شده بر اساس ID و مهمان بر اساس IP) در:
    - `cart_update` (۶۰ در دقیقه)
    - `discount_apply` و `discount_remove` (۱۰ و ۶۰ در دقیقه)
    - `checkout_view` (۵ در دقیقه) و `payment_view` (۱۰ در دقیقه)
  - تضمین `@require_POST` تمیز و بدون تداخل دکوراتور روی `discount_apply` (جلوگیری از اعمال/حذف کد تخفیف با GET و CSRF).
  - افزودن `@ratelimit(key='ip', rate='60/m', block=True)` به `search_products` و محدود کردن طول کوئری جستجو به **۸۰ کاراکتر** با نرمال‌سازی فاصله‌ها (کاهش هزینهٔ کوئری‌های `icontains` سنگین و جلوگیری از اسکن/DoS روی دیتابیس).
  - هش SHA-256 برای کلید کش پیشنهادهای جستجو (`suggest_v1_<sha256>`): کلیدهای کش قبلاً شامل فاصله، کوتیشن و حروف فارسی خام بودند که در Memcached خطا و در جنگو هشدار `CacheKeyWarning` ایجاد می‌کرد. اکنون کلیدها ASCII خالص و با طول ثابت هستند (تست‌شده بدون هیچ `CacheKeyWarning`).

### ۳.۶. سخت‌سازی هدرهای امنیتی و CSP پنل مدیریت
- حذف `'unsafe-eval'` از `script-src` در `ADMIN_CSP` (پنل مدیریت دیگر نیازی به اجرای رشته‌های کد ندارد). با Playwright روی صفحات زیر تأیید شد که **هیچ خطای جاوااسکریپت یا نقض CSP رخ نمی‌دهد**:
  - `/admin/`، لیست محصولات، افزودن محصول، ویرایش محصول (شامل اسکریپت‌های داخلی ادمین)، سفارش‌ها، تنظیمات سایت و اطلاعات تماس.
- حذف هدرهای `Content-Security-Policy` و `Permissions-Policy` از پاسخ‌های `/static/` و `/media/` (فایل‌های استاتیک اسکریپتی اجرا نمی‌کنند و حجم هدرهای غیرضروری روی هزاران درخواست استاتیک کاهش یافت)، در حالی که `Cross-Origin-Resource-Policy: same-origin` و `nosniff` روی آن‌ها حفظ شده است.
- حفظ کامل تمام هدرهای امنیتی (`X-Frame-Options`, `Referrer-Policy`, `nosniff`, HSTS و CSP با nonce) روی صفحات HTML ویترین و ادمین.

### ۳.۷. سخت‌سازی پراکسی Cloudflare Worker برای وب‌هوک‌های n8n
فایل `n8n/proxy-setup/worker.js` بازنویسی شد:
- حذف هدرهای CORS باز (`Access-Control-Allow-Origin: *`) — این پراکسی server-to-server است و نیازی به فراخوانی از مرورگر ندارد.
- **Allowlist دقیق مسیرها** فقط برای سه وب‌هوک روی مقصد ثابت `https://aliabdi.app.n8n.cloud` (جلوگیری از SSRF و استفاده به‌عنوان پراکسی باز).
- `redirect: "manual"` تا در صورت ریدایرکت ۳۰۷/۳۰۸ مقصد، هدر `X-Webhook-Secret` به سرور دیگری لو نرود.
- فوروارد کردن **فقط** `Content-Type` و `X-Webhook-Secret` به سمت n8n؛ پاس داده نشدن کوکی‌ها یا هدرهای حساس کلاینت.
- سقف حجم بدنهٔ درخواست **۱۲۸ کیلوبایت** (بررسی هم `Content-Length` و هم حجم واقعی `arrayBuffer()` برای درخواست‌های chunked) با پاسخ `413`.
- حذف `Set-Cookie` و جزئیات داخلی سرور مقصد از پاسخ‌ها، افزودن `Cache-Control: no-store` و `nosniff`، و پیام خطای عمومی `502` بدون لو دادن استک یا URL داخلی.
- **سازگاری تأییدشده با جنگو:** کد جنگو (`Core_Module/webhooks.py` و `Accounts_Module/services.py` و `Cart_Module/services.py`) هم هدر `X-Webhook-Secret` و هم `secret_token` داخل JSON ارسال می‌کند؛ هر دو در این نسخه دست‌نخورده عبور داده می‌شوند، پس منطق IFهای موجود در n8n نمی‌شکند.

> ⚠️ **نکتهٔ استقرار Worker:** کد داخل گیت‌هاب به تنهایی Cloudflare را به‌روز نمی‌کند. برای اعمال این نسخهٔ سخت‌سازی‌شده باید دستور `npx wrangler deploy` (در پوشهٔ `n8n/proxy-setup` یا مسیر پروژهٔ Worker) را یک‌بار اجرا کنید.

### ۳.۸. رفع ریسکهای یکپارچگی داده با پیامدهای امنیتی و عملیاتی
- `Category.parent` و `Product.category`: تغییر `on_delete` از `CASCADE` به **`PROTECT`** — قبلاً حذف یک دسته می‌توانست بدون هشدار ده‌ها محصول و زیردسته را پاک کند؛ اکنون جنگو `ProtectedError` می‌دهد.
- محدودیت مقادیر منفی: `MinValueValidator(0)` روی `price`، `old_price` و `stock` و همچنین قید سطح دیتابیس `CheckConstraint(condition=Q(stock__gte=0), name='product_stock_gte_0')` (جلوگیری از موجودی منفی در سطح SQL نیز).
- این تغییرات در دو فایل مهاجرت جدید آمده‌اند:
  - `Products_Module/migrations/0005_alter_brand_logo_alter_category_image_and_more.py`
  - `AboutUs_Module/migrations/0004_alter_aboutpage_who_we_are_image_back_and_more.py`
- هر دو مهاجرت روی **کپی موقت** دیتابیس اجرا و با `PRAGMA integrity_check` و تعداد رکوردهای محصولات/دسته‌ها (۴۲ محصول و ۳۰ دسته) تأیید شدند. فایل اصلی `db.sqlite3` دست‌نخورده و خارج از کامیت باقی ماند.

### ۳.۹. وابستگی‌های شخص ثالث و توضیح شفاف `CVE-2026-137940` (Pillow)
- با `pip-audit` ممیزی شد. آسیب‌پذیری `pip` (`PYSEC-2026-3721`) با ارتقای `pip` محیط مجازی به `26.3.1` برطرف شد.
- تنها مورد باقی‌مانده `CVE-2026-137940` در `Pillow 13.0.0` است:
  - این باگ فقط زمانی رخ می‌دهد که توسعه‌دهنده تصویر `TIFF` با مود `I` و مقدار `INT32_MIN` بسازد و تابع **`PIL.ImageMath`** را با عملگر تقسیم/باقیمانده بر `-1` روی آن فراخوانی کند تا سرریز سخت‌افزاری (division overflow) رخ دهد.
  - در کل کد پروژه، **`ImageMath` و `eval` اصلاً استفاده نشده‌اند** (بررسی با جستجوی سراسری تأیید شد). پردازش تصاویر فقط شامل `Image.open`، چرخش EXIF (`ImageOps.exif_transpose`)، تغییر ابعاد (`thumbnail`/`resize`) و `save` است.
  - فعلاً هیچ نسخهٔ اصلاح‌شدهٔ رسمی برای این CVE منتشر نشده است (`fix_versions: []`). چون بهره‌برداری نیازمند فراخوانی `ImageMath` است، ریسک عملی برای این پروژه **صفر** است و لازم نیست نسخهٔ پایدار Pillow پایین آورده شود (Downgrade خودش آسیب‌پذیری‌های قدیمی‌تر را بازمی‌گرداند).
- افزودن `redis>=5.0` به `requirements.txt` (برای استفادهٔ امن و تعریف‌شده از کش Redis در محیط‌های چند worker).

---

## ۴. ممیزی معماری و مهندسی نرم‌افزار (Software Architect)

### ۴.۱. ارزیابی معماری کلی
ساختار فعلی یک **Modular Monolith جنگو ۵.۲ LTS** با تفکیک خوب حوزه‌ها (`Core`, `Products`, `Cart`, `Accounts`, `Menu`, `Home`, `Contact`, `AboutUs`) است:
- **نقاط قوت:** تفکیک منطق تراکنشی سفارش و پرداخت به لایهٔ Service (`Cart_Module/services.py`)، تفکیک سرویس‌های احراز هویت و وب‌هوک در `Accounts_Module` و `Core_Module`، استفاده از Manager/QuerySet اختصاصی (`for_cards()` برای انتخاب ستون‌ها و prefetch تصاویر)، و استراتژی کش چندلایه (کش صفحه برای مهمان‌ها با چرخش CSRF و nonce در `PageCacheMiddleware` + کش کوئری و Fragment).
- **تصمیم معماری آگاهانه دربارهٔ `Brand`:** در پروژه دو مدل با نام `Brand` وجود دارد (`Products_Module.Brand` برای برند کالا و `AboutUs_Module.Brand` برای بخش معرفی برندها در صفحهٔ درباره ما). ادغام یا حذف یکی از آن‌ها می‌توانست ساختار محتوایی و داده‌های موجود در دیتابیس تولید را تغییر دهد و بخشی از قابلیت سایت را حذف کند؛ بنابراین **عمداً ادغام نشدند** و هر دو با `validate_image_file` ایمن شدند.

### ۴.۲. مشکلات معماری یافت‌شده و اصلاح‌شده

1. **تداخل Context Processorهای ویترین با پنل مدیریت `/admin/`:**
   - در جنگو context processorها روی **تمام** فراخوانی‌های `render()` — از جمله صفحات `/admin/` — اجرا می‌شوند.
   - قبلاً کوئری‌های منوی اصلی، زیرمجموعه‌ها و دسته‌های ناوبری، سبد خرید و تنظیمات سایت در پس‌زمینهٔ تمام صفحات ادمین هم اجرا می‌شدند.
   - **اصلاح:** گارد `request.path.startswith('/admin')` در `site_settings` و `seo` (`Core_Module/context_processors.py`)، `menu_items` (`Menu_Module/context_processors.py`)، `navbar_categories` (`Products_Module/context_processors.py`) و `cart_context` (`Cart_Module/views.py`) قرار گرفت (بازگرداندن `{}` یا مقادیر خالی استاندارد؛ چون قالب‌های ادمین این متغیرها را استفاده نمی‌کنند).
   - ری‌اکسپورت `cart_context` در `Cart_Module/context_processors.py` حفظ شد چون `settings.py` آن را با مسیر رشته‌ای لود می‌کند و همچنین `__all__` صریح تعریف شد.

2. **رندر شدن دسته‌های غیرفعال و آیتم‌های غیرفعال منو در ناوبری (لینک‌های ۴۰۴):**
   - **مشکل:** در قالب مگامنو و دراور کشو `category.children.all` و `item.children.all` صدا زده می‌شد. چون Prefetch استاندارد فیلتر فعال نداشت، زیرمجموعه‌هایی که `is_active=False` داشتند هم نمایش داده می‌شدند و کاربر را به صفحهٔ ۴۰۴ می‌بردند.
   - **اصلاح:** استفاده از `Prefetch('children', queryset=...filter(is_active=True).order_by(...))` در هر دو context processor. این کار بدون افزودن کوئری اضافه (همان تعداد کوئری prefetch، فقط با شرط صحیح SQL)، خروجی قالب را اصلاح می‌کند.

3. **نقص اعتبارسنجی هوک‌های اعتبارسنجی کش و لایهٔ داده:**
   - اصلاح منطق نظرات مهمان در `product_detail` (`Products_Module/views.py`): `review.user` برای مهمان `None` تنظیم می‌شود، کلید cooldown برای هر کاربر/مهمان و هر محصول محاسبه می‌شود، و در حالت cooldown فرم با پیام خطا و کد ۲۰۰ نمایش داده می‌شود (به‌جای خطای دیتابیس یا رفتار ناسازگار) و در موفقیت ریدایرکت ۳۰۲ به `?review_submitted=1#product-tabs` انجام می‌شود (الگوی Post/Redirect/Get استاندارد).
   - بهینه‌سازی کوئری `prev_product` و `next_product` با `.only('id', 'name', 'slug')` (عدم خواندن فیلدهای سنگین متنی از دیتابیس برای یک لینک ساده).
   - اصلاح `search_url` در `suggest_products` با `urlencode({'q': query})` تا فاصله‌ها و کاراکترهای خاص در URL درست encode شوند.

4. **پاک‌سازی تنظیمات و مسیرها:**
   - حذف بلوک خالی `if not DEBUG: pass` از `settings.py`، اصلاح آدرس مستندات جنگو از `6.0` به `5.2` در `settings.py` و `Ario_Shop/urls.py`.
   - پشتیبانی از متغیر محیطی اختیاری `CSRF_TRUSTED_ORIGINS` (جدا با کاما) برای دامنه‌های سفارشی آینده بدون دست‌کاری کد.
   - اصلاح `env.example` تا با واقعیت سرور هماهنگ باشد: مسیر `~/pa.env`، پیش‌فرض `SECURE_SSL_REDIRECT=True` در تولید (قبلاً در `env.example` مقدار `False` نوشته شده بود که اگر کپی می‌شد ریدایرکت HTTPS را خاموش می‌کرد و هشدار امنیتی `W008` می‌داد!) و توضیح قدرت لازم `DJANGO_SECRET_KEY`.
   - بهینه‌سازی خواندن `sw.js` و `manifest.json` با `lru_cache(maxsize=2)` و بررسی containment مسیر داخل پوشهٔ `static` (جلوگیری از Path Traversal و جلوگیری از خواندن دیسک در هر ریکوئست).

---

## ۵. ممیزی سئو (SEO Specialist)

### ۵.۱. نقاط قوت موجود که حفظ و تأیید شدند
- پین کردن دامنهٔ اصلی در URLهای canonical، Open Graph، JSON-LD و sitemap با استفاده از `SITE_BASE_URL` و تگ `absolute_url` (جلوگیری از ایندکس شدن دامنه‌های فرعی `pythonanywhere.com` به‌عنوان سایت تکراری).
- ریدایرکت ۳۰۱ دامنه‌های غیراصلی به دامنهٔ اصلی.
- ساختار JSON-LD کامل `Organization`، `WebSite` (همراه با `SearchAction`) و `Product` شامل `offers` با تبدیل درست تومان به ریال (`×10`) و `priceCurrency: "IRR"` و `availability` و `aggregateRating` (تأیید شد: قیمت ۴۵۰٬۰۰۰ تومان دقیقاً به `4500000` ریال تبدیل شده است).
- sitemap واحد مبتنی بر `PinnedOriginSitemap` که بخش‌های static و products و categories را در یک `<urlset>` ترکیب می‌کند (تست‌شده با پاسخ ۲۰۰ و `Content-Type: application/xml`).
- متا تگ `noindex, follow` روی صفحات خصوصی (`cart` و `accounts`) و نتایج جستجو و صفحات فیلترشده؛ canonical تمیز (بدون پارامترهای اضافی و هضم `?page=abc` و `?page=1`) روی صفحات کاتالوگ.
- قالب‌های ۴۰۴ و ۵۰۰ دارای `noindex` و ادمین دارای `NONE,NOARCHIVE`.

### ۵.۲. بهبودهای سئویی اعمال‌شده

1. **افزودن دادهٔ ساختاریافتهٔ `ItemList` برای لیست محصولات (Product Carousel در گوگل):**
   - تگ جدید `{% item_list_jsonld %}` در `Core_Module/templatetags/seo_tags.py` و اتصال آن به `templates/shared/base.html`.
   - فقط در صفحات فهرست محصولات (`/shop/` و دسته‌ها) و **فقط زمانی که صفحه `index` است و جستجو نیست و محصول دارد** خروجی می‌دهد (تا صفحات `noindex` دیتای بیهوده تولید نکنند).
   - شامل تا ۲۴ آیتم `ListItem` با `position` و شیء `item` (نام، تصویر، URL و پیشنهاد قیمت به ریال) است.
   - تأیید در مرورگر: صفحهٔ فروشگاه حاوی سه JSON-LD معتبر (`Organization`، `WebSite`، `ItemList` با ۱۲ آیتم) بود و هیچ خطای JSON نداشت.

2. **رفع تضاد بین `robots.txt` و canonical در صفحات مرتب‌سازی (یافتهٔ مهم سئو):**
   - **مشکل:** در `Home_Module/views.py` خط `Disallow: /*?*sort=` وجود داشت، در حالی که صفحات `?sort=...` دارای `rel="canonical"` به آدرس تمیز `/shop/` هستند. وقتی گوگل در `robots.txt` اجازهٔ کراول نداشته باشد، **نمی‌تواند صفحه را بخزد و تگ `canonical` را ببیند** و ممکن است خود URLهای `?sort=...` را بدون canonical ایندکس کند.
   - **اصلاح:** حذف `Disallow: /*?*sort=` از `robots.txt` (تا خزنده بتواند canonical را بخواند و اعتبار لینک‌ها را به URL اصلی منتقل کند). صفحات جستجو نیز عمداً Disallow نشدند تا گوگل بتواند `noindex, follow` آن‌ها را ببیند و آن‌ها را از ایندکس خارج کند.
   - افزودن `@cache_control(max_age=3600, public=True)` به ویوی `robots_txt` برای کش بهتر در مرورگر و CDN.

3. **سرو شدن مستقیم `/favicon.ico` با کد ۲۰۰:**
   - تست مرورگر نشان داد درخواست خودکار `/favicon.ico` با `404` پاسخ می‌دهد.
   - افزودن مسیر `favicon.ico` در `Ario_Shop/urls.py` برای سرو فایل `static/assets/images/icons/favicon.ico` با `Content-Type: image/x-icon` و کش یک‌روزه. اکنون هم طبق انتظار الگوریتم انتخاب آیکون گوگل در دسترس است و هم خطای کنسول مرورگر حذف شده است.

4. **بهبود تصویر Open Graph صفحهٔ اصلی:**
   - تصویر `og:image` صفحهٔ خانه از عکس مدل با کادربندی عمودی به تصویر ادیتوریال افقی `glass/promo-editorial.webp` تغییر کرد تا هنگام اشتراک‌گذاری در تلگرام، واتساپ و شبکه‌های اجتماعی با نسبت تصویر استاندارد کارت لینک نمایش داده شود (همراه با `og:image:alt` هماهنگ).

5. **جلوگیری از لینک داخلی به ۴۰۴:** فیلتر کردن دسته‌ها و آیتم‌های منوی غیرفعال در ناوبری (توضیح در بخش ۴.۲.۲) هم از نظر سئوی داخلی (`Crawl budget` و کیفیت لینک‌های داخلی) و هم UX اهمیت زیادی داشت.

---

## ۶. ممیزی سرعت و کارایی (Speed Specialist)

### ۶.۱. اقدامات انجام‌شده برای افزایش سرعت بک‌اند و کاهش بار دیتابیس
- **حذف بار context processorهای ویترین از ادمین** (دسترسی به صفحات ادمین دیگر شامل کوئری‌های سبد خرید، منو و دسته‌های ویترین نمی‌شود).
- **Memoization در سطح `request` برای محاسبات سنگین ادمین** (`Core_Module/templatetags/admin_dashboard.py`):
  - تگ‌های `admin_navigation`، `admin_alerts` و `dashboard_stats` در `templates/admin/base.html` و `templates/admin/index.html` **هم در صفحهٔ اصلی و هم دوباره در سایدبار/بخش‌های مختلف** صدا زده می‌شوند. قبلاً هر فراخوانی مجدد، کوئری‌های آماری را تکرار می‌کرد؛ اکنون نتیجه روی آبجکت `request` کش می‌شود.
- **حذف کوئری‌های تکراری `EXISTS` در singletonهای ادمین** (`SiteSettingAdmin.has_add_permission` در `Core_Module/admin.py` و `ContactInfoAdmin.has_add_permission` در `Contact_Module/admin.py`): قبلاً برای هر بخش از قالب این متد صدا زده می‌شد و کوئری `SELECT ... EXISTS` تکراری می‌ساخت؛ اکنون روی همان `request` به‌خاطره سپرده می‌شود.
- **کاهش خواندن ستون‌های غیرضروری** برای `prev_product`/`next_product` با `.only(...)` و حفظ `prefetch_related` در `product_detail` و `for_cards()` در لیست محصولات.
- **حذف فشار روی دیتابیس از جستجوی بی‌رویه:** محدودیت طول کوئری به ۸۰ کاراکتر، نرمال‌سازی فاصله‌ها، و Rate Limit برای `search_products` و استفادهٔ صحیح از کلیدهای کش معتبر.
- **کاهش هدرهای HTTP روی فایل‌های استاتیک** و کش درون‌حافظه‌ای بایت‌های `sw.js` و `manifest.json`.

### ۶.۲. اقدامات سرعت در فرانت‌اند و رندر مرورگر
- حذف `preloader` (سایت بلافاصله قابل استفاده است).
- حذف reflow اجباری در انیمیشن شمارش معکوس و استفاده از Web Animations API.
- غیرفعال‌سازی موقت افکت‌های hover هنگام اسکرول در موبایل (`ar-scrolling`) تا GPU/CPU روی ترکیب مجدد (`recomposite`) لایه‌های شیشه‌ای هنگام حرکت انگشت تمرکز کند.
- بهینه‌سازی انیمیشن حلقهٔ پیشرفت اسکرول در `ar-motion.js` (throttled و فقط زمانی که قابل مشاهده است) و توقف تب‌های انیمیشنی خارج از دید.
- Lazy load اصولی تصاویر پایین‌تر از دید با Skeleton به جای چرخش بی‌پایان اسپینر، و حذف اسکریپت‌ها/تگ‌های بلااستفاده.
- در تست‌های مرحلهٔ طراحی، اسکرول یکنواخت صفحهٔ خانه در موبایل با **۶۰.۱ تا ۶۰.۲ فریم بر ثانیه** و **بدون هیچ فریم بالای ۳۳ms** اندازه‌گیری شد.

### ۶.۳. اندازه‌گیری علمی Before / After (تعداد کوئری‌های SQL)

اندازه‌گیری با `CaptureQueriesContext` در جنگو، روی **یک کپی یکسان و مهاجرت‌شده از دیتابیس واقعی** انجام شد:
- «قبل»: کد دقیق کامیت پایهٔ `254693d` (استخراج‌شده با `git archive` در پوشهٔ موقت).
- «بعد»: کد نهایی پروژه با همان دیتابیس موقت و همان کاربر ادمین.
- صفحات ادمین هرگز در `PageCacheMiddleware` کش نمی‌شوند؛ بنابراین اعداد تعداد کوئری واقعی و مستقل از کش هستند.

| صفحه | کوئری SQL قبل | کوئری SQL بعد | کاهش |
|---|---:|---:|---:|
| صفحهٔ اصلی ادمین `/admin/` | ۲۴ | ۱۸ | **۲۵٪ کمتر** |
| لیست محصولات ادمین | ۱۲ | ۱۰ | **۱۷٪ کمتر** |
| لیست سفارش‌ها ادمین | ۹ | ۷ | **۲۲٪ کمتر** |
| لیست تنظیمات سایت (`SiteSetting`) | ۱۰ | ۷ | **۳۰٪ کمتر** |
| پیام‌های تماس ادمین | ۹ | ۷ | **۲۲٪ کمتر** |
| اطلاعات تماس ادمین (`ContactInfo`) | ۱۰ | ۷ | **۳۰٪ کمتر** |

صفحات ویترین نیز در حالت سرد (کش خالی) روی همین دیتابیس بسیار کم‌کوئری باقی ماندند: صفحهٔ خانه ۱۳ کوئری، فروشگاه و دسته‌ها ۱۴ کوئری، صفحهٔ محصول ۱۵ کوئری و صفحهٔ تماس ۶ کوئری؛ و در اصابت کش صفحه (Page Cache Hit) زمان پردازش سمت سرور حدود **۰.۵ تا ۰.۷ میلی‌ثانیه** با صفر کوئری اجرایی اندازه‌گیری شد.

---

## ۷. پاک‌سازی کد و فایل‌های بلااستفاده (Dead-Code Cleanup)

برای حذف کد بلااستفاده بدون ریسک، رویکرد **تحلیل ایستا + جستجوی متقابل داینامیک جنگو + تست تگ‌ها و قالب‌ها** به کار رفت:
1. بررسی تمام فایل‌های تحت پیگیری گیت (`git ls-files`)، تگ‌های قالب (`{% load ... %}` و `{% tag_name %}`)، مسیرهای رشته‌ای در `settings.py` (`INSTALLED_APPS` و `TEMPLATES` و `context_processors`)، لود شدن ماژول‌های `admin.py`، `apps.py`، `signals`، و حتی رفرنس‌های متنی در دیتابیس (برای آیتم‌های منو و سایت‌ستینگ‌های واردشده در DB).
2. استفاده از `ruff` برای یافتن ایمپورت‌ها و متغیرهای محلی بلااستفاده و غیرفعال نکردن هیچ ویژگی از پروژه.

### ۷.۱. فایل‌های حذف‌شده (با اثبات صفر رفرنس در کل پروژه)
- `Core_Module/templatetags/query_tags.py` — هیچ قالب یا پایتونی `{% load query_tags %}` را فراخوانی نمی‌کرد.
- `static/assets/images/v2/bento-wide.webp` — تصویر بلااستفاده؛ هیچ ارجاعی در قالب‌ها، CSS، JS یا دیتابیس نداشت.
- `static/assets/images/v2/promo-story.webp` — تصویر بلااستفاده؛ هیچ ارجاعی نداشت.
- `templates/shared/preloader.html` — پری‌لودر قدیمی که در ارتقای UI حذف شد و هیچ `include` برای آن باقی نمانده است.
- فایل `index.html` کانسپت ۵ لایه (مطابق درخواست صریح قبلی).

> پس از حذف فایل‌های بالا، **هر ۴۵ قالب HTML پروژه** به‌صورت یکجا کامپایل شدند (`0 failures`) تا مطمئن شویم هیچ `{% load %}` یا ارجاع قالبی شکسته نشده است.

### ۷.۲. ایمپورت‌ها و کدهای محلی بلااستفادهٔ پاک‌شده
- `Accounts_Module/models.py`: حذف `hashlib` و `hmac` بلااستفاده.
- `Cart_Module/admin.py`: حذف `jdatetime` بلااستفاده.
- `Contact_Module/views.py`: حذف `require_POST` ایمپورت‌شدهٔ استفاده‌نشده (دکوراتورهای لازم حفظ شدند).
- `Cart_Module/views.py`: مرتب‌سازی ایمپورت‌های `login_required` اضافی و جایگذاری `HttpResponseForbidden` و `reverse` در سطح بالای فایل به‌جای ایمپورت‌های درون‌خطی غیرضروری.
- `Products_Module/admin.py`: حذف `gregorian_to_jalali` بلااستفاده.
- `Products_Module/management/commands/populate_db.py`: حذف `timezone` بلااستفاده.
- ابزارهای بنچمارک (`tools/benchmark/browser_audit.py`, `http_audit.py`, `loadtest.py`): حذف `time`، `urlparse`، `sys` و متغیرهای محلی بی‌استفاده (حفظ کامل منطق خواندن پاسخ‌های HTTP برای پایداری تست بارگذاری).
- پاک‌سازی منطق‌های خالی مانند `if not DEBUG: pass` در تنظیمات.

### ۷.۳. چیزهایی که عمداً حذف نشدند (با دلیل مستند)
- **`db.sqlite3` و پوشهٔ `media/`:** در `.gitignore` پروژه به‌صورت صریح مستند شده که برای استقرار روی PythonAnywhere عمداً در گیت نگهداری می‌شوند. حذف آن‌ها از گیت باعث شکستن استقرار فعلی سرور می‌شد.
  - **نکتهٔ مهم حفاظت از داده:** تغییر محلی پیش‌ازموجود `db.sqlite3` (که مربوط به سشن‌ها/تست‌های قبلی بود) **عمداً در کامیت قرار داده نشد** تا `git pull --ff-only` روی PythonAnywhere هرگز دیتابیس زندهٔ تولید را بازنویسی یا دچار تداخل (Conflict) نکند. تمام تست‌ها و بنچمارک‌های ما روی دیتابیس‌های تست حافظه‌ای و کپی‌های موقت خارج از ریپو اجرا شدند.
- **کانکشن‌ها و ماژول‌های بارگذاری‌شده به‌صورت رشته‌ای:** مانند `Cart_Module.context_processors.cart_context` که در `settings.py` به‌صورت رشته معرفی شده؛ حفظ شد و `__all__` دقیق گرفت.
- **آیتم‌های منویی در دیتابیس:** حتی اگر در قالب فعلی فقط بخشی از منوها دیده شوند، مدل‌ها و context processorهای آن‌ها حفظ شدند چون محتوای قابل مدیریت در ادمین هستند.

---

## ۸. فهرست فایل‌های تغییر کرده و جدید (خلاصهٔ کامیت)

### فایل‌های جدید (New)
- `docs/reports/AUDIT_REPORT_2026-12.md` (همین فایل گزارش)
- `Core_Module/tests/test_hardening.py` (۲۴ تست رگرسیون برای معماری، امنیت، سئو و سرعت)
- `Products_Module/migrations/0005_alter_brand_logo_alter_category_image_and_more.py`
- `AboutUs_Module/migrations/0004_alter_aboutpage_who_we_are_image_back_and_more.py`

### فایل‌های حذف‌شده (Deleted)
- `Core_Module/templatetags/query_tags.py`
- `templates/shared/preloader.html`
- `static/assets/images/v2/bento-wide.webp`
- `static/assets/images/v2/promo-story.webp`

### فایل‌های ویرایش‌شده (Modified — دسته‌بندی موضوعی)
- **امنیت و یکپارچگی داده:** `Core_Module/images.py`، `Core_Module/middleware.py`، `Core_Module/templatetags/html_tags.py`، `Menu_Module/models.py`، `Products_Module/models.py`، `AboutUs_Module/models.py`، `Contact_Module/models.py`، `Contact_Module/templates/Contact_Module/Contact.html`، `n8n/proxy-setup/worker.js`.
- **معماری و سرعت بک‌اند:** `Core_Module/context_processors.py`، `Products_Module/context_processors.py`، `Menu_Module/context_processors.py`، `Cart_Module/context_processors.py`، `Cart_Module/views.py`، `Products_Module/views.py`، `Core_Module/admin.py`، `Contact_Module/admin.py`، `Core_Module/templatetags/admin_dashboard.py`، `Cart_Module/admin.py`، `Products_Module/admin.py`، `Accounts_Module/models.py`، `Products_Module/management/commands/populate_db.py`، `Home_Module/views.py`، `Ario_Shop/settings.py`، `Ario_Shop/urls.py`، `requirements.txt`، `env.example`.
- **سئو:** `Core_Module/templatetags/seo_tags.py`، `templates/shared/base.html`، `Home_Module/templates/Home_Module/index.html` (به‌علاوهٔ تغییرات `robots.txt` و `favicon.ico` و `views.py` بالا).
- **رابط کاربری، شیشهٔ مایع و اسکلتون‌ها:** `static/assets/css/ar-tokens.css`، `ar-glass.css`، `ar-components.css`، `static/assets/js/ar.js`، `ar-motion.js`، `static/sw.js` (`CACHE_NAME = 'ario-shop-v26'`)، `static/assets/images/icons/site.webmanifest`، `templates/shared/navbar_modern.html`، `nav_drawers.html`، `product_card.html`، `style.html` و `script.html` (با نسخهٔ `?v=2026-12-26g` برای کش‌شکن مرورگر).
- **ابزارهای تست:** `tools/benchmark/browser_audit.py`، `http_audit.py`، `loadtest.py`.

---

## ۹. وضعیت استقرار واقعی انجام‌شده و راهنمای استقرار روی PythonAnywhere

### ✅ گزارش استقرار انجام‌شده در تاریخ ۲۶ دسامبر ۲۰۲۶ (از طریق مرورگر کاربر)

استقرار هر دو سرویس روی محیط زنده با موفقیت انجام و سرتاسری تست شد:

1. **PythonAnywhere (`n8ncloudflare0325.pythonanywhere.com`):**
   - پیش از هر تغییر، بکاپ دیتابیس زنده در `~/db_backup_2026-12-26_pre_e3a38f0.sqlite3` و بکاپ `~/pa_env_backup_2026-12-26` تهیه شد.
   - `git pull --ff-only` بدون هیچ تداخلی کد را به کامیت `e3a38f0` ارتقا داد (فایل `db.sqlite3` در این کامیت تغییری نداشت و دیتابیس زندهٔ سرور دست‌نخورده باقی ماند).
   - بستهٔ `redis 8.2.1` از طریق `pip install -r requirements.txt` نصب شد (چون `REDIS_URL` در `pa.env` خالی است، کش همچنان LocMem باقی ماند و هیچ تغییر رفتاری در کش ایجاد نشد).
   - هر دو مهاجرت جدید (`Products_Module.0005` و `AboutUs_Module.0004`) با `OK` اجرا شدند؛ پیش از اجرا بررسی شد هیچ موجودی منفی (`stock < 0`) در دیتابیس زنده وجود ندارد (`NEG_STOCK: 0`) و پس از اجرا `PRAGMA integrity_check` برابر `ok` و تعداد محصولات `42` تأیید شد.
   - `collectstatic --noinput` اجرا شد (`7 static files copied, 174 unmodified, 412 post-processed`).
   - دکمهٔ سبز **Reload n8ncloudflare0325.pythonanywhere.com** در تب Web فشرده و اپلیکیشن ری‌لود شد.
   - بررسی تولید: همهٔ مسیرهای `/`، `/shop/`، `/Contact_us/`، `/favicon.ico`، `/robots.txt`، `/sitemap.xml`، `/sw.js` و `/manifest.json` کد `200` برمی‌گردانند؛ نسخهٔ استاتیک `?v=2026-12-26g` و `sw.js` با `ario-shop-v26` سرو می‌شوند؛ `ItemList` JSON-LD روی فروشگاه (۱۲ آیتم) و iframe نقشهٔ گوگل امن و lazy روی صفحهٔ تماس به‌صورت زنده تأیید شدند؛ در تست Playwright روی سایت زنده در موبایل و دسکتاپ **۰ خطای کنسول** ثبت شد.
   - هشدار تنها `check --deploy` روی سرور `security.W008` بود که ناشی از `SECURE_SSL_REDIRECT=False` ست‌شده در `~/pa.env` (از قبل تنظیم‌شده) است؛ این فایل عمداً تغییر داده نشد تا ریسک ریدایرکت حلقه‌ای روی سایت زنده ایجاد نشود. `DJANGO_SECRET_KEY` در `pa.env` نیز ۵۰ کاراکتر تصادفی و قوی است و `SITE_BASE_URL` دقیقاً دامنهٔ اصلی HTTPS تنظیم شده است.

2. **Cloudflare Worker (`ario-shop-proxy.n8ncloudflare0325.workers.dev`):**
   - کد کامل `n8n/proxy-setup/worker.js` از طریق داشبورد Cloudflare (ویرایشگر کد) جایگزین شد؛ خروجی Preview داخل داشبورد بدون خطا بود و دکمهٔ Deploy اجرا گشت.
   - نسخهٔ جدید با شناسهٔ **`2cfd34f1` (Active)** روی production فعال شد (حفظ دامنهٔ `workers.dev` و بدون تغییر در bindings).
   - تست‌های سرتاسری بدون ارسال وب‌هوک ساختگی به n8n:
     - `GET /` و `GET /health` → `200` با هدرهای جدید `Cache-Control: no-store` و `X-Content-Type-Options: nosniff` و بدون هدر CORS `*`.
     - `GET /webhook/order-paid` (متد اشتباه) → `405` با JSON تمیز.
     - `POST` به مسیر غیرمجاز → `404` با JSON تمیز.
     - ارسال ۱۳۵ کیلوبایت داده با `requests` (دقیقاً همان کلاینت HTTP جنگو) → `413 Payload too large` پیش از ارسال به n8n؛ و عبور `User-Agent` مربوط به `python-requests` از لبهٔ Cloudflare تأیید شد.
     - از داخل کنسول Bash خود PythonAnywhere ارسال درخواست به `https://ario-shop-proxy.n8ncloudflare0325.workers.dev/health` با کد **`200`** پاسخ داد (`PA_WORKER_HTTP=200`) — ارتباط سرتاسری PythonAnywhere ← Worker ← اینترنت تأیید شد.

---

### مراحل مرجع برای استقرارهای بعدی (راهنمای تکرارپذیر)

برای اعمال تغییرات آینده روی سرور تولید بدون هیچ مشکلی، این مراحل مرجع به ترتیب قابل اجرا هستند:

1. **بکاپ از دیتابیس سرور** پیش از هر مهاجرت (مخصوصاً چون مهاجرت‌های جدید قید `CheckConstraint` و `PROTECT` اضافه می‌کنند؛ اگرچه روی داده‌های سالم تأثری نمی‌گذارند):
   ```bash
   cp ~/Ario/db.sqlite3 ~/db_backup_before_2026_12_26.sqlite3
   ```
2. **دریافت کدها از گیت‌هاب:**
   ```bash
   cd ~/Ario
   git pull --ff-only origin main
   # یا در صورتی که ریموت اصلی روی این مخزن نام دیگری دارد: git pull --ff-only ario-shop main
   ```
   > چون کامیت ما `db.sqlite3` را تغییر نداده است، `git pull` با دیتابیس سرور تداخل نخواهد کرد.
3. **نصب وابستگی‌های جدید (عمداً `redis>=5.0` اضافه شده) و ارتقای pip:**
   ```bash
   ~/Ario/venv/bin/python -m pip install --upgrade pip
   ~/Ario/venv/bin/python -m pip install -r requirements.txt
   ```
4. **بررسی متغیرهای محیطی در `~/pa.env`:**
   - مطمئن شوید `SITE_BASE_URL=https://n8ncloudflare0325.pythonanywhere.com` (یا دامنهٔ سفارشی اصلی شما) ست شده باشد — نه `127.0.0.1`! در غیر این صورت آدرس canonical و sitemap به آدرس اشتباهی ساخته می‌شوند.
   - مطمئن شوید `DJANGO_SECRET_KEY` طولش حداقل ۵۰ کاراکتر تصادفی است (برای تأیید، دستور `python manage.py check --deploy` با بارگذاری `pa.env` باید **۰ هشدار** بدهد؛ کلید محلی ۴۱ کاراکتری `.env` قبلی با نسخهٔ ۵۰ کاراکتری جایگزین شد).
5. **اجرای مهاجرت و جمع‌آوری فایل‌های استاتیک** (با بارگذاری `pa.env` همان‌طور که WSGI انجام می‌دهد؛ مقادیر دارای فاصله در `pa.env` را مستقیماً `source` نکنید):
   ```bash
   cd /home/n8ncloudflare0325/Ario
   /home/n8ncloudflare0325/Ario/venv/bin/python -c "from dotenv import load_dotenv as l; l('/home/n8ncloudflare0325/pa.env'); import os; os.system('/home/n8ncloudflare0325/Ario/venv/bin/python manage.py migrate')"
   /home/n8ncloudflare0325/Ario/venv/bin/python -c "from dotenv import load_dotenv as l; l('/home/n8ncloudflare0325/pa.env'); import os; os.system('/home/n8ncloudflare0325/Ario/venv/bin/python manage.py collectstatic --noinput')"
   /home/n8ncloudflare0325/Ario/venv/bin/python -c "from dotenv import load_dotenv as l; l('/home/n8ncloudflare0325/pa.env'); import os; os.system('/home/n8ncloudflare0325/Ario/venv/bin/python manage.py check --deploy')"
   ```
   (همچنین می‌توانید بعد از فعال‌سازی venv و با اجرای `python manage.py migrate` و `collectstatic --noinput` در کنسول پایتون پس از `from dotenv import load_dotenv; load_dotenv('/home/n8ncloudflare0325/pa.env')` همین کار را انجام دهید.)
   > اگر پیش از این روی سرور محصولاتی در یک دستهٔ مشترک یا برچسب‌های رنگی تکراری داشته‌اید که قبلاً قید `ProductColor` اعمال شده، مشکلی نیست؛ مهاجرت‌های جدید این دور فقط روی `ImageField` (validators)، `on_delete` (تغییر `PROTECT` که تغییر ستون دیتابیس نیست و در SQLite بازسازی ایمن جدول است) و `CheckConstraint` هستند که در صورت موجودی منفیِ دستی در دیتابیس تولید باید پیش از آن اصلاح شوند (با داده‌های عادی سایت که موجودی ≥ ۰ دارند به‌سادگی apply می‌شود).
6. **Reload سایت:** از تب **Web** در پنل PythonAnywhere دکمهٔ سبز **Reload ...** را بزنید (پس از تغییر کد یا `collectstatic` الزامی است).
7. **استقرار جداگانهٔ Cloudflare Worker** (اختیاری برای سخت‌سازی پراکسی): در محیطی که `wrangler` و لاگین Cloudflare دارید:
   ```bash
   npx wrangler deploy n8n/proxy-setup/worker.js
   ```

---

## ۱۰. جمع‌بندی تست‌های اجراشده در این نشست

- **تست خودکار جنگو:** ۱۴۳ تست با موفقیت پاس شدند (شامل تست‌های کامل چرخهٔ سفارش، پرداخت، OTP، طراحی سیستم شیشه‌ای، تصاویر و ۲۴ تست جدید `test_hardening.py` برای موارد زیر):
  - امنیت URL منوها (`javascript:`, `data:`, `//`, `/\`, backslash، کاراکترهای کنترلی، self-parent و `resolved_url` امن).
  - Sanitizer کد نقشه (قبول Google Maps، رد `javascript:` و هاست متفرقه، حذف `onload`/`srcdoc` و تگ‌های تزریقی، Fail-closed در HTML خراب).
  - Rate limit و `@require_POST` روی کد تخفیف و اقدامات سبد خرید.
  - حفاظت `PROTECT` روی حذف دسته (`ProtectedError`)، قید `stock >= 0` در دیتابیس (`IntegrityError`) و تست validator تصویر (فایل سالم، بیش از حد حجم، بیش از حد پیکسل، فایل غیرتصویری و بازگشت به ابتدای استریم).
  - یکپارچگی کش دسته‌ها/برندها/رنگ‌ها و `ContactInfo` پس از ذخیره/حذف.
  - ثبت نظر کاربر مهمان و نمایش `ItemList` JSON-LD و canonical/noindex صحیح.
  - خروجی صحیح `favicon.ico` و `robots.txt` بدون مسدودسازی `sort`، امنیت کلید کش `suggest` بدون `CacheKeyWarning`، و هدرهای امنیتی HTML/ادمین/استاتیک.
- **تست مرورگر (Playwright Chromium):** صفحهٔ خانه، فروشگاه، دسته، صفحهٔ محصول، ثبت نظر مهمان از طریق فرم واقعی مرورگر (ریدایرکت موفق و فعال شدن تب نظرات)، صفحهٔ تماس (رندر iframe امن و lazy با عنوان استاندارد)، endpointهای `sitemap.xml`، `robots.txt`، `manifest.json`، `sw.js` و `/favicon.ico`، پیشنهاد زندهٔ جستجو، و ۸ صفحهٔ ادمین در موبایل و دسکتاپ — همگی با کد ۲۰۰ و بدون اسکرول افقی و **۰ خطای کنسول و جاوااسکریپت**.
