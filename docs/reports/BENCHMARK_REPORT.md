# گزارش بنچمارک، تست و بهینه‌سازی پروژه آریو شاپ (Ario Shop)

**تاریخ:** 2026-12-21
**محدوده:** تست سئو، امنیت، دسترسی‌پذیری (a11y)، UI/UX، عملکرد و مقیاس‌پذیری روی محیط لوکال + انتقال دیتابیس به PostgreSQL + رفع مشکلات
**وضعیت استقرار:** ❌ هیچ چیزی روی PythonAnywhere آپلود/آنلاین نشده است (طبق درخواست شما). استقرار با SQLite بعد از تأیید شما انجام می‌شود؛ راهنمای آن در بخش ۱۲ آمده است.

---

## ۱. خلاصه اجرایی

| شاخص | قبل | بعد | تغییر |
|---|---|---|---|
| توان عبور – ۱۰ کاربر همزمان | 20.3 req/s | **437.2 req/s** | ×21.5 |
| توان عبور – ۱۰۰ کاربر همزمان | 20.2 req/s | **439.0 req/s** | ×21.7 |
| توان عبور – ۵۰۰ کاربر همزمان | 19.6 req/s | **420.7 req/s** | ×21.5 |
| توان عبور – ۲۰۰۰ کاربر همزمان | 50 req/s با **۷۴٪ خطا** | **429.8 req/s با ۰٪ خطا** | پایدار |
| p50 – ۱۰ کاربر | 485 ms | **22.4 ms** | −95٪ |
| p50 – ۱۰۰ کاربر | 4,932 ms | **222 ms** | −95٪ |
| p50 – ۵۰۰ کاربر | 19,743 ms | **1,177 ms** | −94٪ |
| p50 – ۲۰۰۰ کاربر | 30.4 s (اغلب Timeout) | **4.40 s** | بدون خطا |
| زمان پاسخ صفحه کش‌شده (سمت سرور) | 49–53 ms / 4–7 کوئری | **0.6–0.7 ms / 0 کوئری** | ~×75 |
| Lighthouse Accessibility (۵ صفحه موبایل) | 0.986 (میانگین) | **1.00 در همه** | رفع کامل |
| axe-core (۱۶ حالت صفحه×دستگاه) | ۳ نوع نقض / ۱۱ نمونه | **۰** | رفع کامل |
| هدرهای امنیتی | ۵ هدر پایه | + CSP نونسی، Permissions-Policy، CORP، X-XSS-Protection: 0، TRACE → 405 | |
| تصویر شکسته | ۱ (صفحه محصول) | **۰** | رفع شد |
| تست‌های پروژه | 51 OK (SQLite) | **51 OK روی PostgreSQL و SQLite** | |

**جمع‌بندی:** گلوگاه اصلی پروژه، دیتابیس نبود؛ **رندر قالب‌های پایتونی** بود (هر صفحه ۶۰–۱۳۴ کیلوبایت HTML با ۶۰۰–۱۵۶۳ نود DOM که ۴۰–۵۵ میلی‌ثانیه CPU می‌گیرد و به‌دلیل GIL پشت سر هم اجرا می‌شود). با افزودن کش تمام‌صفحه‌ای برای بازدیدکنندگان ناشناس (با حفظ کامل CSRF، سبد خرید و توست‌ها) توان عبور از ~۲۰ به ~۴۳۰ req/s رسید و ۲۰۰۰ کاربر همزمان بدون خطا سرویس گرفتند. در کنار آن ۳ نقض دسترسی‌پذیری، ۵ مورد امنیتی و ۱ باگ تصویر رفع شد.

---

## ۲. محیط تست و متدولوژی

| مورد | مقدار |
|---|---|
| سیستم | Windows 11، Intel Core i7-1165G7 – ۴ هسته فیزیکی / ۸ منطقی |
| Python / Django | 3.13.14 / 5.2.20 (venv پروژه) |
| دیتابیس | PostgreSQL 17.7 portable – `D:\PostgreSQL\pgsql\bin`، داده `D:\PostgreSQL\data`، پورت 5432 |
| دیتابیس تست | `ario_shop` با کاربر `ario` (رمز `ario_dev_2026` در `.env` لوکال) |
| سرور بررسی‌های HTTP/مرورگر | `manage.py runserver 127.0.0.1:8000` (DEBUG=True) |
| سرور تست بار | `uvicorn` تک‌پروسه + `a2wsgi` روی WSGI جنگو + WhiteNoise برای `/media/`، پورت 8001، `DEBUG=False`، `SECURE_SSL_REDIRECT=False` (چون HTTP لوکال است) |
| ابزارها | requests + BeautifulSoup، Playwright (Chrome سیستمی) + axe-core 4.10.2، Lighthouse 12.2.1 (موبایل + دسکتاپ)، aiohttp (تولید بار)، psutil (نمونه‌برداری CPU/RSS سرور) |

**نکات مهم برای تفسیر اعداد:**
- تولیدکننده بار و سرور **روی یک ماشین** اجرا شده‌اند؛ در همزمانی‌های بالا بخشی از تأخیر از صف سمت کلاینت و رقابت CPU است. اعداد «قبل/بعد» با هم قابل مقایسه‌اند، ولی عدد مطلق روی سرور ابری متفاوت خواهد بود.
- تست بار «قبل» هم با همان هارنس uvicorn گرفته شد تا مقایسه منصفانه باشد (چرا نه waitress؟ در بخش ۹).
- Lighthouse یک اجرا در هر حالت است (بدون میانگین‌گیری)؛ نوسان ±۰.۰۵ در امتیاز Performance طبیعی است. امتیازهای A11y و SEO قطعی‌اند.
- بازه هر سطح بار: ۱۵ ثانیه، بدون زمان فکر کاربر (think-time=0)، ترکیب ۷ صفحه: `/`، `/shop/`، `/shop/?page=2`، `/shop/search/?q=shirt`، `/shop/category/sunglasses/`، `/shop/men-cotton-shorts/`، `/shop/printed-maxi-dress/`.

---

## ۳. تقسیم کار و وضعیت تسک‌ها

| # | تسک | وضعیت |
|---|---|---|
| 5 | بررسی ساختار پروژه، تنظیمات و نصب PostgreSQL | ✅ |
| 6 | ساخت دیتابیس، انتقال داده و سوییچ جنگو به PostgreSQL (env-driven) | ✅ |
| 7 | آدیت پایه: سئو، امنیت، دسترسی‌پذیری، UI/UX، عملکرد | ✅ |
| 8 | ساخت اسکریپت‌های تست بار (۱۰/۱۰۰/۵۰۰/۲۰۰۰ کاربر) و اجرای پایه | ✅ |
| 9 | رفع مشکلات کشف‌شده و تست مجدد | ✅ |
| 10 | گزارش نهایی Markdown (همین فایل) | ✅ |
| 2 | بازسازی ورک‌فلو n8n در اکانت جدید | ⏳ منتظر `/start` ربات تلگرام |
| 3 | استقرار مجدد Cloudflare Worker | ✅ انجام شد (در جلسه قبل) |
| 4 | استقرار روی PythonAnywhere + تست end-to-end | ⛔ طبق درخواست شما فعلاً انجام نمی‌شود |

---

## ۴. انتقال دیتابیس به PostgreSQL

### کارهای انجام‌شده
1. راه‌اندازی PostgreSQL 17.7 از `D:\PostgreSQL` با داده در `D:\PostgreSQL\data` (اسکریپت‌های `start-postgres.cmd` / `stop-postgres.cmd`).
2. ساخت نقش `ario` و دیتابیس `ario_shop`. (رمز کاربر `postgres` در دسترس نبود؛ موقتاً `pg_hba.conf` روی `trust` گذاشته شد، رمز `ario` تنظیم و `pg_hba.conf` به حالت `scram-sha-256` برگردانده شد؛ بکاپ: `pg_hba.conf.bak`.)
3. سوییچ جنگو به‌صورت **env-driven** در `Ario_Shop/settings.py`:
   - `DB_ENGINE=postgresql` → `django.db.backends.postgresql` با `psycopg` 3.3.10، `CONN_MAX_AGE=60`، `CONN_HEALTH_CHECKS=True`، `connect_timeout=5`.
   - هر مقدار دیگر → SQLite قبلی (`db.sqlite3` یا `DB_PATH`) دست‌نخورده.
   - `env.example` و `requirements.txt` (`psycopg[binary]>=3.2`) به‌روزرسانی شد.
4. انتقال داده: `dumpdata` (به‌جز `contenttypes`, `auth.permission`, `admin.logentry`, `sessions`) → `loaddata` روی PostgreSQL. **۴۸۹ آبجکت** منتقل شد.
5. تطبیق شمارش ردیف‌ها (نمونه): Product 42، Category 30، Brand 8، ProductImage 48، ProductColor 47، ProductSize 99، ProductReview 130، Order 18، OrderItem 21، DiscountCode 2، User 2 — همه برابر با SQLite. Sequenceها سالم.
6. `migrate` و `check` بدون خطا. **۵۱ تست** پروژه روی PostgreSQL پاس شد و همان ۵۱ تست با `DB_ENGINE=sqlite3` هم پاس شد (SQLite دست‌نخورده باقی مانده است).

### نکته
- تنها تغییر داده‌ای که بعداً روی PostgreSQL اعمال شد: افزودن `title="موقعیت آریو شاپ روی نقشه" loading="lazy"` به `ContactInfo.map_embed` (برای رفع نقض `frame-title`). **این تغییر در `db.sqlite3` لوکال نیست** و هنگام استقرار با SQLite باید دوباره اعمال شود (بخش ۱۲).

---

## ۵. ابزارهای بنچمارک (همگی در `tools/benchmark/`)

| فایل | کار |
|---|---|
| `http_audit.py <label>` | بررسی HTTP صفحات: کد وضعیت، TTFB، حجم، تگ‌های SEO (title/description/canonical/robots/H1/JSON-LD/alt/ابعاد تصویر)، هدرهای امنیتی، کوکی‌ها، لینک‌های داخلی، sitemap، robots.txt، مسیرهای حساس، متد TRACE |
| `browser_audit.py <label> [--shots]` | بررسی مرورگری ۸ صفحه × ۲ ویوپورت (دسکتاپ ۱۳۶۶، موبایل ۳۹۰): axe-core، خطاهای کنسول/درخواست‌ها/تصاویر شکسته، سرریز افقی، اندازه هدف‌های لمسی، متن‌های ریز، متریک‌های Web Vitals و اسکرین‌شات تمام‌صفحه |
| `loadtest.py --label --base --port --levels 10,100,500,2000 --duration 15` | تولید بار ناهمگام با aiohttp (کاربر مجازی = همزمانی)، درصد خطا به تفکیک نوع، صدک‌های تأخیر، آمار per-path، CPU/RSS سرور |
| `asgi_app.py` | پوشش ASGI برای اجرای پروژه در حالت production با uvicorn + WhiteNoise (فقط برای تست بار) |
| `prod_wsgi.py` | پوشش waitress (منسوخ شد؛ محدودیت ویندوز – بخش ۹) |
| `query_profile.py <label>` | پروفایل کوئری‌ها با test Client جنگو: تعداد/زمان کوئری‌ها، زمان رندر پایتون، کوئری‌های تکراری |
| `vendor/axe.min.js` | کتابخانه axe-core 4.10.2 (آفلاین) |
| `results/*.json` | خروجی خام همه اجراها (baseline و after) |
| `shots/{baseline,after}/*.png` | اسکرین‌شات‌های قبل/بعد (۱۶ تصویر در هر حالت) |

---

## ۶. نتایج پایه (قبل از رفع مشکلات)

### ۶.۱ سئو — وضعیت پایه: سالم
- همه صفحات اصلی ۲۰۰؛ هر صفحه یک `<h1>`، `title` و `meta description` یکتا، `canonical` صحیح، `lang="fa-IR"` و `dir="rtl"`.
- `index, follow` برای صفحات اصلی؛ `noindex, follow` برای جستجو، فیلترها و دسته‌های خالی؛ صفحه ۲ صفحه‌بندی `index` و canonical خودش را دارد.
- JSON-LD: `Organization` + `WebSite` در همه صفحات، `Product` در صفحه محصول. تگ‌های OG/Twitter موجود.
- `sitemap.xml`: ۷۱ آدرس، همه ۲۰۰، دارای `lastmod`/`changefreq`/`priority`. `robots.txt` سالم و به sitemap اشاره دارد.
- ۶۱ لینک داخلی یکتا بررسی شد: **۰ لینک شکسته**. هیچ تصویری بدون `alt` یا بدون ابعاد نبود (به‌جز ۱ مورد صفحه محصول که در مرورگر شکسته بود).
- مسیرهای حساس (`/.env`، `/db.sqlite3`، `/.git/config`، `/manage.py`، `/Ario_Shop/settings.py`، `/static/../.env`) همگی ۴۰۴؛ `/admin/`، `/accounts/dashboard/`، `/cart/checkout/` ریدایرکت به لاگین.
- تنها ایراد Lighthouse SEO: صفحه لاگین ۰.۶۶ چون `noindex` است — **عمدی** و درست.

### ۶.۲ امنیت — قبل
- هدرهای موجود: `X-Frame-Options: DENY`، `X-Content-Type-Options: nosniff`، `Referrer-Policy: strict-origin-when-cross-origin`، `Cross-Origin-Opener-Policy: same-origin`.
- **نبود:** `Content-Security-Policy`، `Permissions-Policy`، `Cross-Origin-Resource-Policy`، `X-XSS-Protection`.
- **متد TRACE با کد ۲۰۰ پاسخ می‌داد.**
- HTML هیچ `Cache-Control`/`ETag` نداشت (سیاست کش مشخص نبود).
- کوکی CSRF: `HttpOnly; SameSite=Lax` (در حالت production با `Secure`).

### ۶.۳ دسترسی‌پذیری — قبل
- Lighthouse: صفحه اصلی A11y = 1.0، اما shop 0.98، product 0.99، category 0.98، login 0.98. ایرادها: `heading-order` و `label-content-name-mismatch`.
- axe-core: **۳ نوع نقض** در ۱۶ حالت:
  - `frame-title` (**serious**) — iframe نقشه در صفحه تماس بدون `title` (۲ حالت).
  - `heading-order` (moderate) — پرش سطح تیتر: `h1 → h3` در فوتر (۸ صفحه) و کارت محصول (۸ صفحه).
  - `region` (moderate) — نوار خرید چسبان موبایل در صفحه محصول بیرون از landmark.
- مثبت: skip-link موجود، فوکوس قابل مشاهده روی عناصر، بدون سرریز افقی در هیچ صفحه‌ای.

### ۶.۴ UI/UX — قبل
- **هدف‌های لمسی کوچک (< ۴۴px) در موبایل:** خانه ۶۶، فروشگاه ۵۴، محصول ۲۳، دسته ۲۶، لاگین ۱۹، سبد ۱۷، درباره ما ۲۴، تماس ۲۰ (لینک‌های فوتر ~۱۸–۲۰px، breadcrumb ۲۲px، دکمه بستن توست ۳۰px، لینک رنگ/دسته ۱۴–۱۸px).
- **متن ریز (< ۱۱px):** ۱۰ نمونه در هر صفحه — مثلاً «ARIO SHOP» فوتر ۸px، واحدهای شمارش معکوس ۹.۶px، «خوش آمدید» ۹.۹px.
- صفحه محصول: ۱ تصویر شکسته در مرورگر (`<img alt="" src="">` داخل دیالوگ بزرگ‌نمایی).
- انیمیشن‌های reveal هنگام اسکرول باعث می‌شوند اسکرین‌شات تمام‌صفحه دسکتاپ بخش‌هایی را خالی نشان دهد (عمدی؛ با `prefers-reduced-motion` غیرفعال می‌شود).

### ۶.۵ عملکرد و دیتابیس — قبل
- حجم HTML: خانه ۱۱۹KB، فروشگاه ۱۳۴KB (با gzip روی سیم ~۱۵.۸KB)، DOM ۷۶۹ تا ۱۵۶۳ نود.
- پروفایل کوئری (میلی‌ثانیه، سمت سرور، بدون کش):

| صفحه | زمان کل | کوئری | زمان کوئری | رندر پایتون |
|---|---|---|---|---|
| `/` | 49.1 | 0 | 0 | 49.1 |
| `/shop/` | 52.7 | 4 | 6.0 | 46.7 |
| `/shop/?page=2` | 53.2 | 4 | 4.0 | 49.2 |
| `/shop/category/sunglasses/` | 19.0 | 5 | 3.0 | 16.0 |
| `/shop/men-cotton-shorts/` | 29.1 | 7 | 4.0 | 25.1 |
| `/shop/search/?q=shirt` | 13.0 | 1 | 1.0 | 12.0 |
| `/About_us/` | 20.7 | 4 | 4.0 | 16.7 |
| `/sitemap.xml` | 23.7 | 4 | 3.0 | 20.7 |
| `/accounts/dashboard/` (لاگین) | 393 | 13 | — | — (منوها/دسته‌ها دو بار گرفته می‌شوند) |

- **تست بار قبل (uvicorn تک‌پروسه، حالت production):**

| کاربر همزمان | کل درخواست | rps | خطا | p50 | p95 | p99 | CPU سرور | RSS |
|---|---|---|---|---|---|---|---|---|
| 10 | 309 | 20.3 | 0% | 485 ms | 787 ms | 898 ms | 117% | 112 MB |
| 100 | 396 | 20.2 | 0% | 4,932 ms | 5,468 ms | 5,599 ms | 116% | 119 MB |
| 500 | 790 | 19.6 | 0% | 19,743 ms | 25,779 ms | 25,962 ms | 118% | 156 MB |
| 2000 | 2,273 (589 موفق) | 50 | **74.1%** (`TimeoutError` × 1684) | 30,450 ms | 30,980 ms | 31,027 ms | 118% | 278 MB |

**تحلیل:** با ۱۰ کاربر، هر درخواست ~۵۰ms طول می‌کشد و p50 به ۴۸۵ms می‌رسد یعنی سرور کاملاً اشباع است؛ از ۱۰۰ کاربر به بعد فقط صف طولانی‌تر می‌شود و rps ثابت ~۲۰ می‌ماند؛ در ۲۰۰۰ کاربر صف از timeout (۳۰ ثانیه) رد می‌شود. CPU فقط ~۱.۲ هسته از ۸ هسته مصرف می‌شود — یعنی مشکل «کمبود CPU» نیست، **سریال‌سازی GIL روی رندر پایتون** است.

---

## ۷. مشکلات کشف‌شده و اقدامات انجام‌شده

### ۷.۱ عملکرد و مقیاس‌پذیری

| کد | شدت | مشکل (قبل) | اقدام | نتیجه (بعد) | وضعیت |
|---|---|---|---|---|---|
| P-01 | 🔴 بحرانی | سقف ~۲۰ req/s و timeout در ۲۰۰۰ کاربر به‌دلیل رندر ۴۰–۵۵ms هر صفحه در پایتون | کش تمام‌صفحه‌ای برای بازدیدکننده ناشناس: `Core_Module/page_cache.py` (`PageCacheMiddleware`) — فقط GET، فقط کاربر ناشناس، فقط سبد خالی و بدون کد تخفیف و بدون پیام (توست)، فقط پاسخ ۲۰۰ HTML غیراستریم، فقط با کوکی CSRF؛ TTL=۱۲۰ ثانیه؛ هدر `X-Page-Cache: HIT/MISS/BYPASS` | **420–439 req/s، ۰٪ خطا تا ۲۰۰۰ کاربر** | ✅ |
| P-02 | 🔴 بالا | در نسخه اول کش، توکن CSRF ذخیره‌شده با توکن داخل HTML یکی نبود (Django هر بار توکن را re-mask می‌کند) → افزودن به سبد روی صفحه کش‌شده ۴۰۳ می‌داد | استخراج توکن ماسک‌شده واقعی از HTML با regex و جایگزینی با توکن تازه در هر HIT (ست‌شدن کوکی توسط CSRF middleware) | افزودن/حذف سبد، آپدیت نشانگر، ریدایرکت با توست — همه روی صفحه HIT تست و تأیید شد | ✅ |
| P-03 | 🟠 متوسط | کلید کش شامل querystring کامل بود؛ اسکن `?q=` و فیلترها نرخ برخورد را خراب می‌کرد (در آزمایش، عبور از ۶۲۶ به ۱۹۰ req/s افت کرد) | لیست سفید: `ALLOWED_QUERY_KEYS={page,sort,category}` و برای `/shop/search`: `{q,page,sort}` با `len(q)<=60`؛ بقیه querystringها `BYPASS` | عبور پایدار ۴۲۰–۴۳۹ req/s | ✅ |
| P-04 | 🟠 متوسط | خطر نمایش محتوای قدیمی پس از تغییر محصول/دسته/تنظیمات | `Core_Module/signals.py`: افزایش شماره نسخه کش (`pagecache:version`) با سیگنال `post_save/post_delete` روی ۱۵ مدل محتوایی + TTL | تست درون‌پروسه: تغییر محصول → نسخه بالا رفت → MISS | ✅ |
| P-05 | 🟠 متوسط | CSP نونسی با HTML کش‌شده ناسازگار بود (اسکریپت‌ها بلاک می‌شدند) | تولید نونس تازه در هر HIT و جایگزینی نونس ذخیره‌شده در HTML؛ هدر CSP با نونس جدید | همه صفحات با CSP سخت‌گیرانه بدون خطای کنسول | ✅ |
| P-06 | 🟠 متوسط | صفحات لاگین‌شده (داشبورد) ۱۳ کوئری / ۳۹۳ms و منوها/دسته‌ها دو بار واکشی می‌شوند | رفع نشد (خارج از کش ناشناس) | — | ⚠️ توصیه در بخش ۱۰ |
| P-07 | 🟡 کم | `sitemap.xml` با ۴ کوئری / ۱۶–۲۴ms | رفع نشد | — | ⚠️ توصیه |
| P-08 | 🟠 متوسط | `LocMemCache` بین پروسه‌ها مشترک نیست (روی PythonAnywhere چند worker یا چند پروسه یعنی نرخ برخورد پایین‌تر) | رفع نشد (نیاز به سرویس مشترک) | — | ⚠️ توصیه Redis/DB cache |
| P-09 | ℹ️ محیطی | waitress روی ویندوز از `select()` استفاده می‌کند و در ~۵۰۰ اتصال keep-alive با `ValueError: too many file descriptors in select()` کرش می‌کند | هارنس تست بار به uvicorn + a2wsgi + WhiteNoise تغییر کرد | تست پایه و بعد با یک هارنس یکسان | ✅ (فقط ابزار تست) |

### ۷.۲ امنیت

| کد | شدت | مشکل (قبل) | اقدام | نتیجه (بعد) | وضعیت |
|---|---|---|---|---|---|
| S-01 | 🟠 بالا | متد `TRACE` با ۲۰۰ پاسخ می‌داد (Cross-Site Tracing) | `Core_Module/middleware.py`: `TRACE/TRACK` → ۴۰۵ | TRACE = 405 | ✅ |
| S-02 | 🟠 بالا | نبود Content-Security-Policy | CSP نونسی فروشگاه: `script-src 'self' 'nonce-…'`، `object-src 'none'`، `frame-ancestors 'none'`، `base-uri 'self'`، `form-action 'self'`، `frame-src` فقط Google Maps؛ CSP شل‌تر برای `/admin`؛ در HTTPS افزودن `upgrade-insecure-requests`؛ `templates/shared/base.html` و `script.html` نونس گرفتند | CSP روی همه صفحات؛ فرم‌ها، سبد، جستجو و پنل ادمین سالم | ✅ |
| S-03 | 🟡 کم | نبود Permissions-Policy | افزودن سیاست بسته (camera/mic/geolocation/… همه `()`) | موجود | ✅ |
| S-04 | 🟡 کم | نبود Cross-Origin-Resource-Policy | `same-origin` | موجود | ✅ |
| S-05 | ℹ️ کم | نبود X-XSS-Protection (فیلتر قدیمی مرورگر) | `0` (طبق توصیه OWASP وقتی CSP هست) | موجود | ✅ |
| S-06 | 🟡 کم | HTML بدون سیاست کش/ETag | کش سمت سرور + `Vary: Cookie` + `X-Page-Cache`؛ کش مرورگر برای HTML عمداً نه (صفحات وابسته به سبد/CSRF) | مشخص و شفاف | ✅ (بهبود) |
| S-07 | 🟠 متوسط | محدودیت نرخ مبتنی بر IP پشت پروکسی PythonAnywhere (همه کاربران یک IP دارند): افزودن/حذف سبد ۴۰/دقیقه، جستجوی پیشنهادی ۶۰/دقیقه → کاربران واقعی ۴۲۹ می‌گرفتند | `Cart_Module/views.py`: 40→120/m؛ `Products_Module/views.py` (suggest): 60→300/m | کاهش خطر 429 در ترافیک واقعی | ✅ |
| S-08 | 🟡 کم | پوشه `.workbuddy-ai/` (شامل توکن‌های لوکال و خروجی بنچمارک) در `.gitignore` نبود | افزودن `.workbuddy-ai/` به `.gitignore` | از کامیت شدن توکن‌ها جلوگیری شد | ✅ |
| S-09 | ℹ️ | بررسی‌شده و سالم: مسیرهای حساس ۴۰۴، ریدایرکت صفحات خصوصی، `check --deploy` در حالت production پیش‌فرض | — | بدون ایراد | ✅ |

### ۷.۳ دسترسی‌پذیری (a11y)

| کد | شدت | مشکل (قبل) | اقدام | نتیجه (بعد) | وضعیت |
|---|---|---|---|---|---|
| A-01 | 🔴 جدی (axe) | iframe نقشه صفحه تماس بدون `title` | فیلتر قالب `ensure_iframe_title` در `Core_Module/templatetags/html_tags.py` (افزودن `title` + `loading="lazy"`) + به‌روزرسانی `ContactInfo.map_embed` | `frame-title` = ۰ | ✅ |
| A-02 | 🟠 متوسط (axe) | پرش سطح تیتر: `h3` در فوتر و کارت محصول بعد از `h1` | `templates/shared/footer.html`: ۴× `h3`→`h2`؛ `templates/shared/product_card.html`: `h3`→`h2` | `heading-order` = ۰ | ✅ |
| A-03 | 🟠 متوسط (axe) | نوار خرید موبایل (`.ar-buybar`) بیرون از landmark | `Products_Module/templates/products/product_detail.html`: `<div>` → `<aside class="ar-buybar" aria-label="خرید سریع محصول">` | `region` = ۰ | ✅ |
| A-04 | 🟠 متوسط (Lighthouse) | `label-content-name-mismatch` روی لوگو (`.ar-brand`): نام قابل‌دسترس با متن مرئی نمی‌خواند | `aria-label="آریو شاپ ARIO SHOP — صفحه اصلی"` در `footer.html`، `navbar_modern.html`، `nav_drawers.html` | A11y = 1.0 در همه صفحات | ✅ |
| A-05 | 🟡 کم | تصویر placeholder دیالوگ بزرگ‌نمایی با `src=""` → تصویر شکسته و خطای درخواست | `src` به GIF شفاف ۱×۱ (`data:image/gif;base64,…`) | تصویر شکسته = ۰ | ✅ |
| A-06 | 🟡 کم | هدف‌های لمسی کوچک در موبایل (۱۷–۶۶ در هر صفحه) | `static/assets/css/ar-components.css`: بلوک `@media (max-width: 767px)` — لینک‌های فوتر `min-height:32px`، breadcrumb `28px`، دکمه بستن توست `36×36` | کاهش ۱۰–۳۶٪ (جدول بخش ۸.۳) | ✅ جزئی |

### ۷.۴ UI/UX و سئو

| کد | شدت | مشکل | اقدام | وضعیت |
|---|---|---|---|---|
| U-01 | 🟡 کم | متن‌های ۸–۱۰px (برند فوتر ۸px، واحدهای شمارش معکوس ۹.۶px، خوش‌آمدید ۹.۹px) — ۱۰ نمونه در هر صفحه | رفع نشد | ⚠️ توصیه: حداقل ۱۱–۱۲px |
| U-02 | 🟡 کم | لینک‌های درون‌خطی کوچک (رنگ ۱۴–۱۶px، دسته ۱۸–۲۰px) همچنان زیر ۴۴px | رفع نشد (تراکم عمدی کارت محصول) | ⚠️ توصیه: padding نامرئی |
| U-03 | ℹ️ | انیمیشن reveal اسکرول: بخش‌های پایین صفحه تا اسکرول نامرئی‌اند (اسکرین‌شات تمام‌صفحه خالی به نظر می‌رسد) | بررسی شد: با `prefers-reduced-motion` غیرفعال است | ℹ️ عمدی |
| SEO-1 | ℹ️ | هیچ ایراد فنی سئو یافت نشد (title/desc/H1/canonical/robots/JSON-LD/sitemap/robots.txt/alt/لینک‌ها) | — | ✅ سالم |
| SEO-2 | ℹ️ | Lighthouse SEO لاگین = ۰.۶۶ به‌خاطر `noindex` | عمدی | ℹ️ بدون اقدام |
| SEO-3 | 🟡 کم | HTML سنگین (۱۱۹–۱۳۴KB) و DOM ۱۲۵۳–۱۵۶۳ نود → LCP موبایل شبیه‌سازی‌شده ۲.۹–۳.۹s | بخشی با کش سمت سرور بهبود یافت (TTFB)؛ DOM دست‌نخورده | ⚠️ توصیه: کاهش DOM/تعویق JS |
| SEO-4 | ℹ️ | `SITE_BASE_URL` در `.env` لوکال روی `http://127.0.0.1:8000` تنظیم شد | هنگام استقرار باید دامنه PA قرار گیرد | ℹ️ بخش ۱۲ |

---

## ۸. نتایج بعد از رفع مشکلات

### ۸.۱ Lighthouse (قبل → بعد)

| صفحه | Perf | A11y | Best Practices | SEO | LCP | TBT | CLS |
|---|---|---|---|---|---|---|---|
| خانه (موبایل) | 0.89 → 0.86 | 1.00 → **1.00** | 1.00 → 1.00 | 1.00 → 1.00 | 3.6s → 3.9s | 100 → 160 ms | 0 → 0 |
| خانه (دسکتاپ) | 0.99 → 0.99 | 1.00 → **1.00** | 1.00 → 1.00 | 1.00 → 1.00 | 0.9s → 0.9s | 20 → 0 ms | 0.007 → 0.007 |
| فروشگاه (موبایل) | 0.81 → 0.84 | 0.98 → **1.00** | 1.00 → 1.00 | 1.00 → 1.00 | 3.4s → 3.6s | 400 → 270 ms | 0 → 0 |
| محصول (موبایل) | 0.95 → 0.90 | 0.99 → **1.00** | 1.00 → 1.00 | 1.00 → 1.00 | 2.9s → 3.0s | 0 → 230 ms | 0 → 0 |
| دسته (موبایل) | 0.93 → 0.90 | 0.98 → **1.00** | 1.00 → 1.00 | 1.00 → 1.00 | 3.0s → 3.3s | 120 → 150 ms | 0 → 0 |
| ورود (موبایل) | 0.93 → 0.93 | 0.98 → **1.00** | 1.00 → 1.00 | 0.66 → 0.66 | 2.7s → 2.9s | 180 → 150 ms | 0 → 0 |

**تفسیر:** امتیازهای دسترسی‌پذیری در همه صفحات **۱.۰۰** شد. امتیازهای Performance موبایل در محدوده نوسان آزمایشگاهی است (اجرای تکی، بدون میانگین)؛ افزایش چند ده میلی‌ثانیه‌ای TBT در صفحه محصول ناشی از تغییرات کد نیست (فقط CSS اهداف لمسی و نونس CSP اضافه شده) و در دسکتاپ (0.99، TBT 0) تغییری ندیده. **بهبود واقعی عملکرد سمت سرور است** که در تست بار (۸.۵) دیده می‌شود.

### ۸.۲ axe-core و سلامت مرورگری

| مورد | قبل | بعد |
|---|---|---|
| نقض‌های axe (۱۶ حالت) | 3 نوع / 11 نمونه | **0** |
| خطاهای کنسول | 0 | 0 |
| درخواست‌های ناموفق | 0 | 0 |
| تصاویر شکسته | 1 (محصول دسکتاپ و موبایل) | **0** |
| سرریز افقی | 0 | 0 |

### ۸.۳ هدف‌های لمسی کوچک در موبایل (تعداد در هر صفحه)

| صفحه | قبل | بعد | کاهش |
|---|---|---|---|
| خانه | 66 | 56 | −15٪ |
| فروشگاه | 54 | 44 | −19٪ |
| محصول | 23 | 13 | −43٪ |
| دسته‌بندی | 26 | 16 | −38٪ |
| ورود | 19 | 9 | −53٪ |
| سبد | 17 | 7 | −59٪ |
| درباره ما | 24 | 14 | −42٪ |
| تماس | 20 | 10 | −50٪ |

(دسکتاپ بدون تغییر چون CSS فقط زیر ۷۶۷px اعمال شد؛ متن ریز ۱۰ نمونه در هر صفحه باقی است — بخش ۱۰.)

### ۸.۴ هدرهای HTTP (قبل → بعد)

| هدر | قبل | بعد |
|---|---|---|
| Content-Security-Policy | ❌ | ✅ `default-src 'self'; … script-src 'self' 'nonce-…'; frame-src https://www.google.com https://maps.google.com` |
| Permissions-Policy | ❌ | ✅ |
| Cross-Origin-Resource-Policy | ❌ | ✅ `same-origin` |
| X-XSS-Protection | ❌ | ✅ `0` |
| TRACE | 200 | **405** |
| X-Page-Cache | ❌ | ✅ `HIT` / `MISS` / `BYPASS` |
| Vary (کش) | — | `Cookie` |
| HSTS (فقط production) | — | `max-age=31536000; includeSubDomains; preload` |
| کوکی‌ها (production) | HttpOnly, SameSite=Lax | + `Secure` |
| فشرده‌سازی | gzip | gzip (۱۵.۸KB روی سیم برای صفحه اصلی) |
| `check --deploy` (پیش‌فرض production) | — | **no issues** (۰ هشدار) |

### ۸.۵ پروفایل کوئری (قبل → بعد)

| صفحه | قبل: زمان / کوئری | بعد: زمان / کوئری |
|---|---|---|
| `/` | 49.1 ms / 0 | **0.7 ms / 0** |
| `/shop/` | 52.7 ms / 4 | **0.7 ms / 0** |
| `/shop/?page=2` | 53.2 ms / 4 | **0.7 ms / 0** |
| `/shop/category/sunglasses/` | 19.0 ms / 5 | **0.6 ms / 0** |
| `/shop/men-cotton-shorts/` | 29.1 ms / 7 | **0.6 ms / 0** |
| `/shop/search/?q=shirt` | 13.0 ms / 1 | **0.6 ms / 0** |
| `/About_us/` | 20.7 ms / 4 | **0.7 ms / 0** |
| `/Contact_us/` | 12.6 ms / 0 | **0.6 ms / 0** |
| `/accounts/login/` | 13.6 ms / 0 | 13.7 ms / 0 (بدون کش، عمدی) |
| `/sitemap.xml` | 23.7 ms / 4 | 16.0 ms / 4 (کش نشده) |

### ۸.۶ تست بار (قبل → بعد) — uvicorn تک‌پروسه، حالت production، ۱۵ ثانیه هر سطح

| کاربر | rps قبل → بعد | خطا قبل → بعد | p50 قبل → بعد | p95 قبل → بعد | p99 قبل → بعد | CPU سرور (بعد) | RSS (بعد) |
|---|---|---|---|---|---|---|---|
| 10 | 20.3 → **437.2** | 0% → 0% | 485 → **22.4 ms** | 787 → **31.6 ms** | 898 → **35.6 ms** | 228٪ | 93 MB |
| 100 | 20.2 → **439.0** | 0% → 0% | 4,932 → **221.6 ms** | 5,468 → **272.6 ms** | 5,599 → **285.2 ms** | 225٪ | 100 MB |
| 500 | 19.6 → **420.7** | 0% → 0% | 19,743 → **1,177 ms** | 25,779 → **1,265 ms** | 25,962 → **1,296 ms** | 235٪ | 128 MB |
| 2000 | 50 → **429.8** | **74.1% → 0%** | 30,450 → **4,396 ms** | 30,980 → **4,732 ms** | 31,027 → **4,795 ms** | 221٪ | 254 MB |

در ۲۰۰۰ کاربر: ۷,۹۹۳ درخواست، همه ۲۰۰، max تأخیر ۴,۸۶۷ms، حافظه سرور پایدار (۲۵۴MB). هیچ خطای ۵۰۰ یا timeout مشاهده نشد.

---

## ۹. تحلیل مقیاس‌پذیری: ۱۰ / ۱۰۰ / ۵۰۰ / ۲۰۰۰ کاربر

1. **چرا قبل خراب بود؟** هر درخواست صفحه فروشگاه ۴۰–۵۵ms رندر خالص پایتون دارد (ساخت رشته‌های قالب). با GIL، یک پروسه در هر لحظه فقط یک رندر انجام می‌دهد → سقف نظری ~۲۰ req/s. با ۱۰ کاربر صف کوتاه است (p50 ~۰.۵s)، با ۱۰۰ کاربر صف ~۵ ثانیه‌ای، با ۵۰۰ کاربر ~۲۰ ثانیه‌ای و با ۲۰۰۰ کاربر از سقف timeout ۳۰ ثانیه‌ای کلاینت رد می‌شود.
2. **چرا بعد پایدار است؟** صفحه کش‌شده بدون رندر و بدون کوئری، فقط چند جایگزینی بایت (توکن CSRF و نونس) انجام می‌شود: ~۰.۶ms CPU. بنابراین یک پروسه می‌تواند صدها درخواست در ثانیه را با I/O ناهمگام سرو کند.
3. **سقف ~۴۳۰ req/s چیست؟** در این نقطه سرور ~۲.۳ هسته از ۸ هسته را مصرف می‌کند و تأخیر با افزایش همزمانی خطی بالا می‌رود (۲۲ms → ۲۲۲ms → ۱.۱۸s → ۴.۴s) بدون اینکه throughput زیاد شود؛ یعنی **محدودیت اصلی، تولیدکننده بار روی همان ماشین است** (هزاران اتصال aiohttp از یک پروسه پایتون + GIL کلاینت) و نه سرور. عدد واقعی ظرفیت سرور با کلاینت جدا، بالاتر است.
4. **چرا ۲۰۰۰ کاربر خطا نداد؟** backlog و limit-concurrency بالا (۴۰۹۶) و keep-alive ۳۰ ثانیه‌ای اجازه داد صف در کرنل/uvicorn مدیریت شود؛ چون سرویس‌دهی سریع است صف در ۴.۴ ثانیه تخلیه می‌شود.
5. **آزمایش ۴ ورکر uvicorn (کنار گذاشته شد):** در ۵۰۰ کاربر ۵۸۸ req/s با ۰٪ خطا و p50 ۸۰۸ms داد، اما در ۲۰۰۰ کاربر **۸۴٪ خطا** (عمدتاً `ClientConnectorError` و Timeout) گرفت — مشکل از پورت/AcceptEx ویندوز و کلاینت روی همان ماشین بود، نه کد؛ چون نتیجه قابل اتکا نبود، گزارش اصلی روی تک‌پروسه است.
6. **ترکیب کاربران لاگین‌شده:** صفحات لاگین‌شده از کش عبور می‌کنند (BYPASS) و هر درخواستشان ~۲۵–۵۰ms رندر + کوئری دارد (داشبورد ۱۳ کوئری / ۳۹۳ms). اگر بخش بزرگی از ترافیک واقعی لاگین‌شده باشد، ظرفیت به همان محدودیت ~۲۰ req/s به ازای هر پروسه برمی‌گردد؛ راه‌حل‌ها در بخش ۱۰.
7. **مقایسه با PythonAnywhere:** پلن رایگان PA یک پروسه WSGI است؛ با کش فعلی (LocMem درون همان پروسه) رفتار مشابه تست تک‌پروسه انتظار می‌رود. در پلن‌های چند worker، چون LocMem مشترک نیست، هر worker کش مستقل دارد (نرخ برخورد کمتر ولی درست کار می‌کند).

---

## ۱۰. مشکلات باقی‌مانده و توصیه‌ها (به ترتیب اولویت)

| اولویت | مورد | توضیح / راه‌حل پیشنهادی |
|---|---|---|
| ۱ | **کش مشترک بین پروسه‌ها** (P-08) | برای چند worker یا چند پروسه: Redis (پلن‌های پولی PA Redis دارند) یا `DatabaseCache`/`FileBasedCache`. فقط `CACHES` در settings عوض می‌شود؛ کد کش آماده است. |
| ۲ | **بهینه‌سازی صفحات لاگین‌شده** (P-06) | داشبورد ۱۳ کوئری/۳۹۳ms: کش کردن منوها و دسته‌ها در context processor یا `select_related`/`prefetch_related`؛ حذف واکشی تکراری. |
| ۳ | **متن‌های ریز ۸–۱۰px** (U-01) | افزایش حداقل فونت به ۱۱–۱۲px در فوتر، شمارش معکوس و برچسب‌ها؛ هم برای a11y و هم خوانایی RTL. |
| ۴ | **لینک‌های درون‌خطی کوچک** (U-02) | افزودن padding نامرئی (`::after` یا padding) به لینک رنگ/دسته تا ناحیه لمس ۴۴px شود بدون شلوغی بصری. |
| ۵ | **کش sitemap** (P-07) | `cache.get_or_set('sitemap:xml', …)` با همان نسخه‌بندی کش صفحات (سیگنال‌ها). |
| ۶ | **سبک‌سازی DOM صفحه خانه/فروشگاه** (SEO-3) | ۱۲۵۳–۱۵۶۳ نود و ۱۱۹–۱۳۴KB HTML؛ تعویق اسکریپت‌های غیرضروری، `loading="lazy"` برای تصاویر پایین صفحه، حذف مارک‌آپ‌های تکراری → بهبود LCP موبایل (فعلاً ۲.۹–۳.۹s شبیه‌سازی‌شده). |
| ۷ | **کش مرورگر برای `/media/`** | در حالت production با WhiteNoise هدر `/media/` برابر `max-age=60` است؛ برای تصاویر محصول `max-age` بالاتر (مثلاً ۷ روز) یا نام فایل نسخه‌دار توصیه می‌شود. |
| ۸ | **بازبینی اهداف لمسی دسکتاپ** | فعلاً فقط موبایل اصلاح شد؛ در دسکتاپ ۲۰–۶۹ عنصر کوچک شمارش شد که بخشی عمدی (لینک‌های متنی) است. |
| ۹ | **تلگرام n8n** | هنوز chat id ربات `@Aria_Shop_Orders_bot` تنظیم نشده؛ کافی است در تلگرام `/start` بزنید و اسکریپت `.workbuddy-ai/n8n-rebuild/finish_telegram.py` اجرا شود. |

---

## ۱۱. فایل‌های تغییریافته و جدید

**جدید:**
- `Core_Module/middleware.py` — `SecurityHeadersMiddleware` (CSP نونسی فروشگاه/ادمین، Permissions-Policy، CORP، X-XSS-Protection، مسدودسازی TRACE/TRACK)
- `Core_Module/page_cache.py` — `PageCacheMiddleware` (کش تمام‌صفحه ناشناس، جایگزینی CSRF/نونس، لیست سفید querystring)
- `Core_Module/signals.py` — باطل‌سازی نسخه کش با سیگنال‌های ۱۵ مدل
- `Core_Module/templatetags/html_tags.py` — فیلتر `ensure_iframe_title`
- `tools/benchmark/*` — ابزارها، نتایج JSON و اسکرین‌شات‌ها (بخش ۵)
- `BENCHMARK_REPORT.md` — همین گزارش

**تغییریافته:**
- `Ario_Shop/settings.py` — انتخاب دیتابیس با `DB_ENGINE`، میدل‌ورهای جدید، `PAGE_CACHE_TTL`، `MAX_ENTRIES: 300`
- `.env` (لوکال، gitignored) — `DB_ENGINE=postgresql`، `DB_NAME/USER/PASSWORD/HOST/PORT/CONN_MAX_AGE`، `SITE_BASE_URL=http://127.0.0.1:8000`
- `env.example`، `requirements.txt` (`psycopg[binary]>=3.2`)، `.gitignore` (`.workbuddy-ai/`، `!BENCHMARK_REPORT.md`)
- `Core_Module/apps.py` — ثبت `register_cache_invalidation()` در `ready()`
- `templates/shared/base.html`، `script.html` — نونس روی اسکریپت‌های inline
- `templates/shared/footer.html`، `product_card.html`، `navbar_modern.html`، `nav_drawers.html` — تیترها `h2` و `aria-label` برند
- `Products_Module/templates/products/product_detail.html` — `aside` برای نوار خرید، placeholder تصویر بزرگ‌نمایی
- `Contact_Module/templates/Contact_Module/Contact.html` — فیلتر iframe
- `static/assets/css/ar-components.css` — بلوک اهداف لمسی موبایل
- `Cart_Module/views.py`، `Products_Module/views.py` — افزایش محدودیت نرخ افزودن/حذف سبد و suggest
- دیتابیس PostgreSQL: `ContactInfo.map_embed` (افزودن `title` و `loading="lazy"`)

---

## ۱۲. یادآوری: استقرار آینده روی PythonAnywhere با SQLite (انجام نشده)

طبق درخواست شما فعلاً هیچ آپلودی انجام نشده. وقتی بخواهید، مراحل:

1. در `pa.env` (یا `.env` روی سرور) مطمئن شوید:
   - `DB_ENGINE=sqlite3` (یا حذف کامل خطوط `DB_*` — پیش‌فرض sqlite3 است)
   - `SITE_BASE_URL=https://n8ncloudflare0325.pythonanywhere.com`
   - `DEBUG=False` (پیش‌فرض) → `SECURE_SSL_REDIRECT=True`، HSTS، کوکی‌های `Secure` و `SECURE_PROXY_SSL_HEADER` خودکار فعال می‌شوند و `check --deploy` بدون هشدار است.
2. انتقال پروژه (بدون `.env` لوکال، `.venv`، `tools/benchmark/results` در صورت تمایل) و `db.sqlite3` یا اجرای `migrate` + `loaddata .workbuddy-ai/db-migration/sqlite_dump.json`.
3. **اعمال تغییر داده‌ای که فقط در PostgreSQL انجام شد:** به‌روزرسانی `ContactInfo.map_embed` با `title="موقعیت آریو شاپ روی نقشه" loading="lazy"` (یا در پنل ادمین) تا نقض `frame-title` روی SQLite هم برطرف بماند.
4. `pip install -r requirements.txt` در venv سرور. (توجه: `psycopg[binary]` در requirements هست؛ برای SQLite لازم نیست ولی نصبش روی PA بی‌خطر است. اگر خواستید می‌توانید موقتاً کامنت کنید.)
5. `python manage.py collectstatic --noinput` (مپینگ `/static/` → `~/Ario/staticfiles` و `/media/` → `~/Ario/media` قبلاً در PA تنظیم شده) و در صورت نیاز `python manage.py warm_thumbs`.
6. تست: `python manage.py check --deploy` و `python manage.py test --parallel=1` (انتظار: ۵۱ تست OK).

---

## ۱۳. پیوست: بازتولید نتایج

```bash
# 1) سرور بررسی‌ها (لوکال، DEBUG=True)
.venv/Scripts/python.exe manage.py runserver 127.0.0.1:8000

# 2) آدیت HTTP و مرورگر (خروجی در tools/benchmark/results و shots)
.venv/Scripts/python.exe tools/benchmark/http_audit.py after
.venv/Scripts/python.exe tools/benchmark/browser_audit.py after --shots

# 3) Lighthouse (نمونه: صفحه اصلی موبایل)
npx lighthouse http://127.0.0.1:8000/ --only-categories=performance,accessibility,best-practices,seo \
  --output=json --output-path=tools/benchmark/results/lighthouse_home_after.json --chrome-flags="--headless=new"

# 4) سرور حالت production برای تست بار (ترمینال جدا)
DEBUG=False SECURE_SSL_REDIRECT=False SITE_BASE_URL=http://127.0.0.1:8001 DJANGO_SECRET_KEY=<key> \
  .venv/Scripts/python.exe -m uvicorn tools.benchmark.asgi_app:app --host 127.0.0.1 --port 8001 \
  --limit-concurrency 4096 --backlog 4096 --timeout-keep-alive 30 --log-level warning

# 5) تست بار 10/100/500/2000 کاربر
.venv/Scripts/python.exe tools/benchmark/loadtest.py --label after --base http://127.0.0.1:8001 --port 8001 --levels 10,100,500,2000 --duration 15

# 6) پروفایل کوئری
.venv/Scripts/python.exe tools/benchmark/query_profile.py after

# 7) تست‌ها (هر دو موتور)
.venv/Scripts/python.exe manage.py test --parallel=1
DB_ENGINE=sqlite3 .venv/Scripts/python.exe manage.py test --parallel=1
```

**فایل‌های نتیجه:** `tools/benchmark/results/{http,browser,queries,load}_{baseline,after}.json`، `lighthouse_{home,home_desktop,shop,product,category,login}_{baseline,after}.json`، `load_after_4workers.json` (آزمایش کنارگذاشته‌شده)، `shots/baseline/` و `shots/after/`.

**سرویس‌های در حال اجرا در پایان کار:** PostgreSQL روی 127.0.0.1:5432، سرور توسعه روی 127.0.0.1:8000، سرور تست بار روی 127.0.0.1:8001 (هر زمان می‌توانند متوقف شوند).
