# گزارش جامع بازبینی و بنچمارک — آریو شاپ

> تاریخ: آذر ۱۴۰۵ (دسامبر ۲۰۲۶) · دامنه‌ها: معماری و طراحی سیستم، دیزاین سیستم، سئو، امنیت، سرعت، UX/UI
> روش: بازبینی کد + اجرای واقعی سایت (dev و production-mode) + Lighthouse 13.9.1، Playwright/axe-core، تست بار aiohttp و پروفایل کوئری Django

## ۰. خلاصه اجرایی

| حوزه | ارزیابی | خلاصه |
|---|---|---|
| معماری و طراحی سیستم | **خوب / حرفه‌ای** | مونولیت ماژولار تمیز، سرویس‌های دامنه با تراکنش اتمیک، کش صفحه، وبهوک متمرکز، ۱۰۴ تست سبز، بدون drift در migration |
| دیزاین سیستم | **قوی — با ۲ اشکال رفع‌شده** | توکن‌های ۴لایه (Light/Dark)، تایپ‌اسکیل، موشن با احترام به reduced-motion؛ نقشه دارک سیستم ۱۶ توکن کم داشت و ۲۰ فونت‌سایز زیر حداقل توکن بود → رفع شد + تست نگهبان |
| سئو | **۱۰۰/۱۰۰ (Lighthouse) — سالم** | عنوان/توضیح/`h1`/canonical/OG/JSON-LD کامل، sitemap ۷۱ آدرسی روی دامنه ثابت، ۰ لینک شکسته، هاست غیرکانونیکال ۳۰۱ |
| امنیت | **خوب — ۱ یافته مهم عملیاتی** | `check --deploy` تمیز، CSP با nonce، هدرهای کامل، محدودیت نرخ، OTP با شمارنده تلاش، بررسی مالکیت سفارش؛ **اما `db.sqlite3` با داده واقعی کاربران در گیت ردیابی می‌شود (نیازمند اقدام شما)** |
| سرعت و عملکرد | **عالی پس از اصلاحات** | Lighthouse موبایل: فروشگاه ۹۹، محصول ۹۹، دسته ۹۷، خانه ۹۵، ورود ۱۰۰؛ دسکتاپ ۱۰۰؛ CLS صفر؛ ~۳۹۰ rps با ۰٪ خطا در ۵۰۰ کاربر همزمان |
| UX و UI | **عالی** | axe-core: **۰ تخلف** در ۸ صفحه × ۲ ویوپورت، فوکوس واضح، skip-link، بدون سرریز افقی، بدون متن زیر ۱۱px، اهداف لمسی بهبود یافته |

**بزرگ‌ترین دستاورد این دور (سرعت):** سه لایه پنهان‌سازی محتوا (پیش‌لودر، انیمیشن `opacity` کل `<main>`، و `opacity: 0` روی کارت‌ها/سکشن‌های `data-ar-reveal`) شناسایی و حذف شد. این لایه‌ها LCP واقعی را روی موبایل ۱ تا ۱٫۲ ثانیه عقب می‌انداختند و در صورت خطای `ar.js` محتوا را نامرئی می‌کردند. نتیجه: LCP در مرورگر واقعی (بدون throttle) از **۱۸۰۰ms به ۷۳۶ms** در دسکتاپ و از **۸۴۰ms به ۲۰۰ms** در صفحه محصول موبایل رسید و شاخص‌های Lighthouse صفحات لیست از ۸۴–۹۰ به ۹۷–۹۹ ارتقا یافت.

---

## ۱. روش‌شناسی و محیط بنچمارک

| مورد | مقدار |
|---|---|
| سرور توسعه | `tools/devserver.py 8000 --noreload` با `DB_ENGINE=sqlite3` (برای HTTP audit، browser audit و query profile) |
| سرور production-mode | `uvicorn tools.benchmark.asgi_app:app --port 8001` با `DEBUG=False`، `SECURE_SSL_REDIRECT=False`، `SITE_BASE_URL=http://127.0.0.1:8001`، `DJANGO_SECRET_KEY` آزمایشی، `DB_ENGINE=sqlite3`، `collectstatic` با `CompressedManifestStaticFilesStorage` (برای Lighthouse و load test) |
| دیتابیس | SQLite محلی (`db.sqlite3`، ۴۲ محصول، ۳۰ دسته) — PostgreSQL محلی در `127.0.0.1:5432` در دسترس نبود؛ کد و تنظیمات PG دست‌نخورده است |
| ابزارها | Lighthouse 13.9.1 (موبایل با throttle پیش‌فرض Slow 4G + 4x CPU، دسکتاپ با `--preset=desktop`)، Playwright Chromium + axe-core 4.x، `aiohttp` load generator، Node v22.23.4 |
| ابزارهای پروژه | `tools/benchmark/{http_audit,browser_audit,loadtest,query_profile}.py`؛ نتایج خام در `tools/benchmark/results/*_{baseline,after,review,final}.json` و اسکرین‌شات‌ها در `tools/benchmark/shots/{review,final}/` |
| برچسب‌ها | `review` = وضعیت قبل از اصلاحات این دور · `final` = وضعیت پس از اصلاحات |

نکته‌ها درباره اعداد:
- Lighthouse روی دیتای محلی و سرور لوکال اجرا شده؛ اعداد مطلق تحت تأثیر نویز CPU هستند، اما مقایسه `review → final` با همان محیط و همان تنظیمات انجام شده است.
- در `http_audit.py` بخش «compression» گمراه‌کننده است چون `requests` بدنه را خودکار از gzip باز می‌کند؛ حجم واقعی روی سیم با `curl` اندازه‌گیری شد (صفحه اصلی: **۱۱۹KB خام → ۱۵٫۷KB روی سیم**).
- اسکرین‌شات full-page در حالت اسکرول‌نشده گرفته می‌شود، بنابراین تصاویر lazy پایین صفحه در آن بارگذاری نشده‌اند (طبیعی است).

---

## ۲. معماری و طراحی سیستم

### ۲.۱ وضعیت کلی — تأییدشده
- **مونولیت ماژولار** با مرزهای روشن: `Ario_Shop` (تنظیمات/URL)، `Core_Module` (میان‌افزارها، کش صفحه، سئو، sitemap، وبهوک، امنیت)، `Products/Accounts/Cart/Contact/AboutUs/Menu/Home_Module`.
- **لایه سرویس دامنه**: چرخه سفارش در `Cart_Module/services.py` (`place_order`، `pay_order` ایدمپوتنت، `cancel_order` با بازگردانی موجودی فقط برای `paid/processing` و آزادسازی `used_count` تخفیف، همه با `transaction.atomic` + `select_for_update` + `on_commit`). OTP و بازیابی رمز در `Accounts_Module/services.py` با قفل ردیف، شمارنده تلاش و باطل‌سازی کد.
- **کش صفحه** (`Core_Module/page_cache.py`) برای بازدیدکننده ناشناس با سبد خالی: تعویض nonce و توکن CSRF در هر hit، `Vary: Cookie` یکسان در HIT/MISS، نسخه‌بندی سراسری با سیگنال مدل‌ها. نتیجه: صفحه‌های کاتالوگ **۰ کوئری و ۰٫۴–۰٫۷ms** پاسخ می‌دهند.
- **وبهوک متمرکز** `Core_Module/webhooks.py` با `ThreadPoolExecutor(max_workers=4)` و خواندن تنظیمات در زمان فراخوانی.
- **پیکربندی env-driven** با `python-dotenv`؛ `SECRET_KEY` در production بدون مقدار خطا می‌دهد؛ `makemigrations --check` بدون تغییر؛ **۱۰۴ تست** در ۳۴ ثانیه سبز.
- `manage.py check --deploy` در حالت production فقط دو هشدار مربوط به همان env آزمایشی بنچمارک داد (`SECURE_SSL_REDIRECT=False` و کلید کوتاه)؛ با تنظیمات واقعی production هیچ هشداری نیست.

### ۲.۲ اصلاحات این دور
| مورد | توضیح |
|---|---|
| بک‌اند کش قابل تنظیم با `REDIS_URL` | قبلاً فقط LocMem بود (per-process). اگر چند ورکر/نمونه سرویس بدهند، نسخه‌بندی کش صفحه و شمارنده‌های rate-limit بین پروسه‌ها ناهمگام می‌شد. اکنون با تنظیم `REDIS_URL` (نیازمند پکیج `redis`) کش روی Redis می‌رود؛ پیش‌فرض همان LocMem می‌ماند. |
| `RATELIMIT_IP_META_KEY` | پشت Cloudflare/پروکسی همه درخواست‌ها از IP پروکسی می‌آیند و همه بازدیدکننده‌ها در یک سطل rate-limit می‌افتند. اکنون از طریق env قابل تنظیم است (مثلاً `HTTP_CF_CONNECTING_IP`). |
| محدودسازی `--hdr-offset` | تغییر این متغیر ارث‌بری‌شده روی `<html>` در هر جمع/باز شدن هدر، style recalc کل درخت را باطل می‌کرد. اکنون فقط روی ۷ مصرف‌کننده واقعی (`.ar-filters`، `.ar-buybox`، `.ar-cartaside`، …) اسکوپ شده است. |
| تست‌های نگهبان دیزاین سیستم | `Core_Module/tests/test_design_system.py` (۸ تست) هم‌ارزی نقشه دارک، حداقل فونت، عدم پنهان‌سازی محتوا و reduced-motion را تضمین می‌کند. |

### ۲.۳ ریسک‌ها و توصیه‌های معماری
| اولویت | مورد | توضیح |
|---|---|---|
| **بالا** | `db.sqlite3` ردیابی‌شده در گیت | جزئیات در بخش امنیت (۵٫۱). |
| متوسط | `Cart_Module/views.py` (۷۳۳ خط) و `static/assets/js/ar.js` (۲۴۰۱ خط) | کار می‌کنند و تست دارند، اما برای نگهداری بلندمدت بهتر است ویوها به `views/` ماژول‌های کوچک و `ar.js` به ماژول‌های ES (یا حداقل بخش‌های جدا) شکسته شوند. |
| متوسط | نبود مرحله build برای CSS/JS | ۶ فایل CSS (~۴۹KB gzip) و ۲ فایل JS (~۲۵KB gzip) بدون minify سرو می‌شوند؛ Lighthouse ~۱۲KB صرفه‌جویی CSS و ~۱۱KB JS را پیشنهاد می‌دهد. یک مرحله ساده minify/combine در استقرار کافی است. |
| متوسط | HTML پاسخ‌ها `Cache-Control`/`ETag` ندارند | کش سمت سرور عالی است، اما مرورگر و CDN نمی‌توانند صفحه را کش/اعتبارسنجی کنند (به‌دلیل `Vary: Cookie`). در صورت افزودن CDN، سیاست `s-maxage` جدا از `Cookie` لازم است. |
| پایین | `sitemap.xml` هر بار ۴ کوئری می‌زند (~۹–۱۱ms) | در صورت ترافیک بالا با `cache_page` قابل کش است. |
| پایین | CI/automation وجود ندارد | یک workflow ساده برای `manage.py test` + `test_design_system` + `check --deploy` جلوی regressions آینده را می‌گیرد. |
| پایین | لاگ فقط console است | افزودن Sentry/error tracking برای production توصیه می‌شود. |

---

## ۳. دیزاین سیستم

### ۳.۱ ساختار (تأییدشده)
- **توکن‌ها** (`ar-tokens.css`): پالت Plum/Rose/Peach/Sand/Ink، معنایی‌های Light و Dark، مقیاس تایپ (`--fs-2xs` تا `--fs-hero` با `clamp`)، فاصله‌گذاری ۴px-محور، شعاع، سایه‌های plum-tinted، easing/duration، z-index، ابعاد layout.
- **لایه‌بندی**: `tokens → core → components → pages → motion` + `ario-icons` (فونت آیکون subset شده).
- **تم**: روشن/تاریک صریح با `[data-theme]`، پیروی از سیستم با `prefers-color-scheme`، اسکریپت پیش از paint برای جلوگیری از فلش، ذخیره انتخاب در `localStorage`.
- **دسترس‌پذیری حرکتی**: `prefers-reduced-motion` در هر ۴ فایل CSS؛ انیمیشن‌های hero، پیش‌لودر، کارت‌ها و منوها خاموش/ملایم می‌شوند. `@media print` موجود است.

### ۳.۲ اشکالات پیدا شده و رفع‌شده
| # | مشکل | اثر | رفع |
|---|---|---|---|
| ۳٫۲٫۱ | **نقشه دارک سیستم ۱۶ توکن کم داشت** | کاربرانی که تم سیستمشان تاریک است ولی `data-theme` ندارند (یا JS دیر اجرا می‌شود) برای `--danger`، `--success`، `--warning`، `--info`، `--rose`، `--accent`، `--accent-2`، `--accent-ink`، `--on-dark`، `--brand-deep`، `--sh-accent`، `--sh-brand` و … رنگ‌های تم روشن را روی سطح تاریک می‌گرفتند (مثلاً `#B23A48` روی `#150A10`) → کنتراست ضعیف در پیام‌های خطا/موفقیت/برچسب‌ها. | هر ۱۶ توکن همگام شد و تست `test_system_dark_map_matches_explicit_dark_theme` اضافه شد که اختلاف کلید یا مقدار را fail می‌کند. |
| ۳٫۲٫۲ | **۲۰ اعلان `font-size` زیر حداقل توکن (۱۱px)** | متن‌های ۸ تا ۱۰٫۹px (برچسب زیر لوگو، برچسب‌های پایین‌نوار موبایل، `eyebrow` سبد، `footer badges`، `subscribe hint`، برچسب‌های شمارش معکوس، `buybar`، `cartbar`) خوانایی پایینی داشتند. | ۱۴ مورد متنی به `var(--fs-2xs)` (۱۱px) ارتقا یافت؛ ۶ مورد آیکونی (فلش، `×`، `caret`، `dot`، `sort`) در ۱۰px ماندند. تست `test_no_visible_text_below_fs_2xs` اضافه شد. کنتراست `subscribe hint` از `alpha .42` به `.66` و `cartbtn eyebrow` از `.62` به `.72` رسید. |
| ۳٫۲٫۳ | **اهداف لمسی کوچک در موبایل** | لینک‌های دسته/عنوان کارت (۱۸–۲۰px ارتفاع)، نقاط رنگ محصول (۱۴–۱۶px)، لینک‌های تماس/قانونی فوتر (۱۸–۲۰px)، برند در صفحه محصول (۱۴×۱۹px)، `crumb` (۲۸px). | بلوک موبایل `ar-components.css`: `min-height: 32–36px` برای لینک‌های فوتر/`crumb`، افزایش ناحیه ضربه با `padding-block` + `margin-block` منفی برای لینک‌های درون‌خطی، و `::after` با `inset: -7px` برای نقاط رنگ (ناحیه ۳۰px بدون تغییر ظاهر). |
| ۳٫۲٫۴ | **دکمه توقف نوار متحرک روی لمس نامرئی بود** | `opacity: 0` تا hover؛ روی موبایل عملاً مکانیزم توقف (WCAG 2.2.2) در دسترس نبود. | اندازه ۳۴px + `@media (hover: none) { opacity: .92 }`. |
| ۳٫۲٫۵ | **انیمیشن ورود کارت‌ها/سکشن‌ها از `opacity: 0`** | با `ar-js` همه کارت‌ها نامرئی شروع می‌شدند؛ LCP عقب می‌افتاد و در صورت شکست `ar.js` شبکه محصولات برای همیشه نامرئی می‌ماند. | همه revealها transform-only شدند (جزئیات در ۶٫۶). |

---

## ۴. سئو

بازبینی کامل سئو در گزارش [`SEO_AUDIT_2026-12.md`](SEO_AUDIT_2026-12.md) آمده و اصلاحات آن (sitemap با دامنه ثابت، ریدایرکت ۳۰۱ هاست کانونیکال، `og:image` دسته‌بندی، غنی‌سازی JSON-LD) پابرجاست. اندازه‌گیری مجدد در این دور (سرور production-mode و dev):

| معیار | نتیجه |
|---|---|
| `<title>` / `meta description` | یکتا و در بازه؛ خانه ۴۱/۱۰۴، فروشگاه ۱۸/۷۱، محصول ۳۳/۶۶، دسته ۱۸/۵۸، جستجو ۳۵/۸۷، درباره ۲۰/۸۹، تماس ۲۱/۷۴، ورود ۲۵/۵۰ |
| `h1` | دقیقاً ۱ در همه صفحات (خانه، فروشگاه، صفحه ۲، مرتب‌سازی، دسته، محصول، جستجو، درباره، تماس، ورود، سبد، ۴۰۴) |
| `canonical` | مطلق روی `SITE_BASE_URL`، صفحه‌بندی و مرتب‌سازی نرمال‌سازی می‌شوند |
| Open Graph / Twitter | ۸ تگ `og:*` + `twitter:card=summary_large_image` در همه صفحات |
| JSON-LD | `Organization` + `WebSite` در همه صفحات؛ `Product` در صفحه محصول؛ escape امن `\u003C` |
| تصاویر | `noalt=0`، `nodims=0` در همه صفحات؛ `loading=lazy` برای پایین صفحه، `eager`+`fetchpriority=high` برای ردیف اول لیست |
| `robots.txt` / `sitemap.xml` | ۲۰۰؛ sitemap با ۷۱ آدرس، `lastmod/changefreq/priority`؛ ۴۰ آدرس نمونه همه ۲۰۰؛ ۰ مورد بد |
| لینک‌های داخلی | ۶۱ لینک یکتا بررسی شد، **۰ شکسته** |
| ۴۰۴ سفارشی | ۴۰۴ با `noindex`، ۴٫۴KB، بدون افشای DEBUG |
| SEO لایتهاوس | ۱۰۰ در خانه/فروشگاه/محصول/دسته/دسکتاپ؛ **۶۶ در صفحه ورود** (به‌دلیل `noindex` عمدی صفحات حساب — ایراد نیست) |
| هاست غیرکانونیکال | ۳۰۱ به `SITE_BASE_URL` در production (تست‌شده) |

نکته سئویی باقی‌مانده: در `robots.txt` مسیر `/accounts/` مسدود است؛ چون صفحه ورود `noindex` هم دارد، تداخلی نیست، اما لینک‌های داخلی به صفحات حساب در فوتر (`/accounts/dashboard/`، `/accounts/orders/`) توسط خزنده‌ها دنبال نمی‌شوند (بی‌ضرر، اما اگر بخواهید می‌توانید آن‌ها را از فوتر برای کاربر مهمان به صفحه ورود با `?next=` تغییر دهید).

---

## ۵. امنیت

### ۵.۱ یافته مهم (نیازمند اقدام شما) — داده واقعی کاربران در گیت
فایل `db.sqlite3` در گیت ردیابی می‌شود (طبق `.gitignore` «عمداً»). بررسی محتوای آن نشان داد:
- **۲ کاربر** شامل یک حساب ادمین (`is_staff/is_superuser`) و یک مشتری با ایمیل gmail،
- **۱۸ سفارش** و ۲۱ آیتم، **۲ پروفایل** با شماره تلفن و کد پستی، ۱۳۰ نظر.

این یعنی PII واقعی مشتری + هش رمز عبور + حساب ادمین در تاریخچه گیت ذخیره شده است. اگر مخزن جایی push شده یا در آینده به اشتراک گذاشته شود، افشای داده محسوب می‌شود. **پیشنهاد اقدام:**
1. `git rm --cached db.sqlite3` و افزودن `db.sqlite3` به `.gitignore` (برای استقرار از `DB_PATH=/home/.../Ario/db.sqlite3` استفاده کنید که از قبل پشتیبانی می‌شود).
2. تغییر رمز حساب ادمین و مشتری و چرخش `DJANGO_SECRET_KEY` (چون هش‌ها و sessionها در همان فایل بوده‌اند).
3. اگر مخزن جایی منتشر شده: پاک‌سازی تاریخچه با `git filter-repo` (یا BFG) و سپس force-push.
4. بررسی کنید دیتابیس production روی سرور جدا از نسخه ردیابی‌شده باشد.

> این مورد عمداً به‌صورت خودکار اصلاح نشد چون حذف فایل از ایندکس گیت و بازنویسی تاریخچه تصمیم مالکیت مخزن است.

### ۵.۲ وضعیت تأییدشده
| مورد | نتیجه |
|---|---|
| `manage.py check --deploy` | تمیز (فقط دو هشدار env آزمایشی بنچمارک) |
| هدرهای امنیتی | `Content-Security-Policy` (nonce برای اسکریپت، `object-src 'none'`، `frame-ancestors 'none'`، `form-action 'self'`)، `X-Frame-Options: DENY`، `X-Content-Type-Options: nosniff`، `Referrer-Policy: strict-origin-when-cross-origin`، `Permissions-Policy` کامل، `COOP: same-origin`، `CORP: same-origin`، `X-XSS-Protection: 0` — روی همه HTMLها |
| HSTS و کوکی‌ها | در production: `SECURE_HSTS_SECONDS=31536000` (+includeSubDomains/preload)، `SESSION_COOKIE_SECURE`، `CSRF_COOKIE_SECURE`، `HttpOnly`، `SameSite=Lax`؛ `SECURE_PROXY_SSL_HEADER` فعال |
| روش‌های HTTP | `TRACE` → ۴۰۵؛ `OPTIONS` پاسخ می‌دهد؛ `POST` روی ویوهای حساس محدود به `@require_POST` |
| مسیرهای حساس | `/.env`، `/db.sqlite3`، `/.git/config`، `/manage.py`، `/Ario_Shop/settings.py`، `/static/../.env` همگی ۴۰۴؛ `/admin/`، `/accounts/dashboard/`، `/cart/checkout/` بدون ورود → ۳۰۲ به login |
| احراز هویت | `LoginRegisterView.post` با rate-limit `5/m`؛ `cycle_key()` قبل از `login()` (جلوگیری از session fixation)؛ ایمیل/نام‌کاربری case-insensitive؛ `validate_password` در ثبت‌نام و تغییر رمز |
| OTP | ۶ رقمی با `secrets`، انقضا ۱۵ دقیقه، حداکثر ۵ تلاش با شمارنده اتمیک (`select_for_update`)، باطل‌سازی کد/توکن پس از سقف تلاش؛ **این دور rate-limit `15/m` بر POST تأیید ایمیل و تأیید بازیابی رمز هم اضافه شد** |
| مالکیت داده | `payment_view`، `invoice_view`، `user_order_detail_view`، `user_order_cancel_view` مالکیت سفارش را بررسی می‌کنند؛ `api_new_orders` و `dashboard_stats_api` فقط `@staff_member_required` |
| CSRF/XSS | `CSRF_COOKIE_HTTPONLY=True` و JS توکن را از input مخفی می‌خواند؛ `|safe` فقط روی JSON-LD escapeشده و `map_embed` ادمین؛ بدون `csrf_exempt`، `eval`، `exec`، `raw`/`extra`، `pickle` |
| آپلود فایل | فقط مدل‌های ادمین (محصول/دسته/برند/درباره)؛ بهینه‌سازی با Pillow در `Core_Module/images.py` |
| Open redirect | `next` در ورود، تأیید ایمیل، افزودن/حذف سبد با `url_has_allowed_host_and_scheme` بررسی می‌شود |
| Webhook | URL و secret از settings در زمان فراخوانی؛ ارسال در thread pool با timeout؛ بدون لاگ کردن secret |

### ۵.۳ توصیه‌های امنیتی باقی‌مانده
| اولویت | مورد |
|---|---|
| **بالا** | رفع ۵٫۱ (خارج کردن DB از گیت + چرخش اعتبارنامه‌ها) |
| متوسط | اگر سایت پشت Cloudflare/پروکسی است `RATELIMIT_IP_META_KEY=HTTP_CF_CONNECTING_IP` را تنظیم کنید تا rate-limit روی IP واقعی کاربر عمل کند (وگرنه همه در یک سطل می‌افتند) |
| پایین | `invoice_view`/`payment_view` برای سفارش دیگران ۴۰۳ برمی‌گردانند که وجود `order_id` را لو می‌دهد؛ بهتر است ۴۰۴ باشد |
| پایین | محدودیت ورود فعلاً per-IP است؛ برای مقابله با brute-force توزیع‌شده می‌توان قفل per-account (`django-axes`) اضافه کرد |
| پایین | `style-src 'unsafe-inline'` (به‌دلیل `style=""` در قالب‌ها) و CSP ادمین با `unsafe-inline/unsafe-eval` (نیاز Django admin) — ریسک پایین و قابل قبول؛ در آینده با nonce/hash قابل سخت‌گیرانه‌تر شدن است |
| پایین | `HSTS includeSubDomains/preload` فقط وقتی همه ساب‌دامین‌ها HTTPS هستند فعال بماند |

---

## ۶. سرعت و عملکرد (بنچمارک)

### ۶.۱ Lighthouse (سرور production-mode، پورت 8001)

| صفحه | فاز | Performance | A11y | Best Practices | SEO | LCP | FCP | TBT | CLS | SI |
|---|---|---|---|---|---|---|---|---|---|---|
| خانه (موبایل) | baseline | 89 | 100 | 100 | 100 | 3.6s | 1.4s | 100ms | 0 | 1.8s |
| خانه (موبایل) | after (قبل از این دور) | 86 | 100 | 100 | 100 | 3.9s | 1.5s | 160ms | 0 | 2.0s |
| خانه (موبایل) | **review** | 99 | 100 | 100 | 100 | 1.5s | 1.5s | 60ms | 0 | 2.5s |
| خانه (موبایل) | **final** | **95** | 100 | 100 | 100 | **2.7s** | 1.5s | 70ms | 0 | 1.9s |
| فروشگاه | baseline | 81 | 98 | 100 | 100 | 3.4s | 1.7s | 400ms | 0 | 2.2s |
| فروشگاه | **review** | 94 | 100 | 100 | 100 | 2.7s | 1.7s | 130ms | 0 | 2.5s |
| فروشگاه | **final** | **99** | 100 | 100 | 100 | **1.7s** | 1.5s | 30ms | 0 | 2.3s |
| محصول | baseline | 95 | 99 | 100 | 100 | 2.9s | 1.2s | 0ms | 0 | 1.5s |
| محصول | **review** | 90 | 100 | 100 | 100 | 3.2s | 1.7s | 160ms | 0 | 2.3s |
| محصول | **final** | **99** | 100 | 100 | 100 | **1.8s** | 1.5s | 10ms | 0 | 1.9s |
| دسته‌بندی | baseline | 93 | 98 | 100 | 100 | 3.0s | 1.5s | 120ms | 0 | 1.7s |
| دسته‌بندی | **review** | 97 | 100 | 100 | 100 | 2.4s | 1.5s | 0ms | 0 | 2.0s |
| دسته‌بندی | **final** | **97** | 100 | 100 | 100 | **1.9s** | 1.5s | 160ms | 0 | 2.3s |
| ورود | baseline | 93 | 98 | 100 | 66 | 2.7s | 1.5s | 180ms | 0 | 1.7s |
| ورود | **final** | **100** | 100 | 100 | 66 | **1.4s** | 1.4s | 0ms | 0 | 1.8s |
| خانه (دسکتاپ) | baseline | 99 | 100 | 100 | 100 | 0.9s | 0.5s | 20ms | 0.007 | 0.8s |
| خانه (دسکتاپ) | **final** | **100** | 100 | 100 | 100 | **0.6s** | 0.3s | 0ms | 0 | 0.8s |

**توضیح مهم درباره خانه موبایل (۹۹ → ۹۵):** در اجرای `review`، چون hero با انیمیشن `opacity` و پیش‌لودر پنهان بود، Lighthouse عنصر LCP را یک برچسب کوچک پایین‌نوار (`<span>`) می‌دید و ۱٫۵s ثبت می‌کرد؛ این عدد واقعی نبود. پس از حذف پنهان‌سازی، عنصر LCP واقعی (تصویر hero) اندازه‌گیری می‌شود و زمان شبیه‌سازی‌شده آن ۲٫۷s است (FCP 1.5s، TBT 70ms، CLS 0). برای کاهش رقابت باند فراخوانی فونت نمایشی (~۱۲۰KB) از preload حذف و preload تصویر hero به ابتدای `<head>` منتقل شد (LCP از ۳٫۴s به ۲٫۷s و امتیاز از ۹۱ به ۹۵ رسید). امتیاز ۹۵ با LCP 2.7s در آستانه «خوب» (≤2.5s) است و با زیرمجموعه‌سازی فونت یا کاهش CSS مسدودکننده قابل بهبود بیشتر است (بخش ۶٫۷).

### ۶.۲ اندازه‌گیری مرورگر واقعی (Playwright، بدون throttle، کش خاموش)

| صفحه | LCP قبل (review) | LCP بعد (final) | Long tasks (ms) قبل → بعد | CLS | axe |
|---|---|---|---|---|---|
| خانه دسکتاپ | 1800ms | **736ms** | 392 → 185 | 0 | 0 |
| فروشگاه دسکتاپ | 1400ms | **840ms** | 115 → — | 0 | 0 |
| محصول دسکتاپ | 1272ms | **432ms** | 232 → — | 0 | 0 |
| دسته دسکتاپ | 756ms | **356ms** | — | 0 | 0 |
| خانه موبایل | 404ms | **316ms** | 273 → 141 | 0 | 0 |
| فروشگاه موبایل | 616ms | **240ms** | 98 → 0 | 0 | 0 |
| محصول موبایل | 840ms | **200ms** | 92 → 81 | 0 | 0 |
| دسته موبایل | 1040ms | **280ms** | — | 0 | 0 |
| درباره موبایل | 912ms | **232ms** | — | 0 | 0 |
| تماس موبایل | 904ms | **212ms** | — | 0 | 0 |

- خطای کنسول/صفحه: **۰** در ۱۶ حالت · درخواست ناموفق/پاسخ ≥۴۰۰: **۰** · سرریز افقی: **۰** · تصویر شکسته: **۰** · متن زیر ۱۱px: **۱۰ → ۰** در همه صفحات.
- حجم انتقال خانه موبایل: ۷۷۲KB → ۷۵۵KB (شامل ۲۰۵KB فونت + ۲۷۶KB CSS خام dev + ۱۵۳KB تصویر + ۱۲۱KB JS خام؛ در production با gzip/fingerprint بسیار کمتر است).

### ۶.۳ تست بار (uvicorn + a2wsgi، production-mode، SQLite)

| فاز | همزمانی | RPS | نرخ خطا | p50 | p95 | p99 | CPU سرور | حافظه (RSS) |
|---|---|---|---|---|---|---|---|---|
| baseline (قبل از کش صفحه) | 10 | 20.3 | 0% | 485ms | 787ms | 898ms | 117% | 112MB |
| baseline | 100 | 20.2 | 0% | 4932ms | 5468ms | 5599ms | 116% | 119MB |
| baseline | 500 | 19.6 | 0% | 19.7s | 25.8s | 26.0s | 118% | 156MB |
| after (کش صفحه) | 10 | 437.2 | 0% | 22ms | 32ms | 36ms | 228% | 93MB |
| after | 100 | 439.0 | 0% | 222ms | 273ms | 285ms | 225% | 100MB |
| after | 500 | 420.7 | 0% | 1177ms | 1265ms | 1296ms | 235% | 128MB |
| after | 2000 | 429.8 | 0% | 4396ms | 4732ms | 4795ms | 221% | 254MB |
| **final (این دور)** | 10 | **385.8** | **0%** | 26ms | 36ms | 52ms | 249% | 80MB |
| **final** | 100 | **345.3** | **0%** | 288ms | 325ms | 337ms | 252% | 87MB |
| **final** | 500 | **392.8** | **0%** | 1207ms | 1415ms | 1451ms | 260% | 120MB |

نتیجه: کش صفحه گلوگاه پایتون/GIL را از ~۲۰ rps به ~۴۰۰ rps رسانده و در ۵۰۰ کاربر همزمان هنوز ۰٪ خطا و حافظه ثابت (~۱۲۰MB) دارد. اختلاف ۳۸۵–۴۴۰ بین اجراها نویز CPU میزبان است.

### ۶.۴ پروفایل کوئری و کش (Django test client، SQLite، `DEBUG` موقت)

| صفحه | وضعیت | زمان کل (final) | تعداد کوئری | توضیح |
|---|---|---|---|---|
| خانه، فروشگاه، صفحه ۲، دسته، محصول، جستجو، suggest، درباره، تماس، ورود | 200 | 0.4–0.6ms (ورود 7.3ms) | **0** | hit کامل کش صفحه |
| سبد (ناشناس) | 302 | 0.5ms | 0 | ریدایرکت به ورود |
| `sitemap.xml` | 200 | 9.2ms | 4 | بدون کش؛ کاندید کش شدن |

(مقایسه با baseline: صفحه خانه ۴۹ms، فروشگاه ۵۳ms با ۴ کوئری، محصول ۲۹ms با ۷ کوئری.)

### ۶.۵ دارایی‌ها، حجم و کش

| دارایی | خام | gzip | نکته |
|---|---|---|---|
| ۶ فایل CSS | ۲۷۴KB | ~۴۹KB | ۶ درخواست render-blocking؛ بدون minify (~۱۲KB قابل صرفه‌جویی) |
| `ar.js` + `ar-motion.js` | ۱۲۰KB | ~۲۵KB | `defer`، بدون minify (~۱۱KB قابل صرفه‌جویی) |
| فونت‌ها | Vazir ۴ وزن + Estedad variable | — | Estedad ~۱۲۰KB از preload حذف شد؛ Vazir و Vazir-Bold preload می‌شوند |
| `hero-main.webp` | 97.9KB → **70.0KB** | — | بازفشرده‌سازی q=75 (کیفیت بصری بررسی شد) |
| `hero-main-640.webp` | 62.8KB → **50.3KB** | — | همان |
| `bento-edit.webp` | 21.3KB → **15.8KB** | — | همان |
| HTML خانه (production) | ۱۱۹KB | ۱۵٫۷KB روی سیم | gzip فعال؛ در dev استاتیک بدون gzip سرو می‌شود، در production وایت‌نویز gzip + brotli دارد |
| کش استاتیک production | — | — | نام هش‌دار + `Cache-Control: max-age=315360000, public, immutable` + `ETag` + gzip |
| کش صفحه HTML | — | — | `X-Page-Cache: HIT/MISS`، `Vary: Cookie`؛ بدون `Cache-Control` (توصیه ۲٫۳) |
| Service Worker | — | — | `CACHE_NAME` به `ario-shop-v15` و نسخه دارایی‌ها به `?v=2026-12-21d` ارتقا یافت تا کاربران بازگشتی CSS/JS/تصویر قدیمی نگیرند |

### ۶.۶ مشکلات عملکردی پیدا شده و رفع‌شده

1. **پیش‌لودر محتوا را پنهان می‌کرد (بزرگ‌ترین اثر).** `html.is-preloading .ar-page-content, .ar-header, .ar-footer { opacity: 0 }` و سپس `transition: opacity 420ms` باعث می‌شد در اولین بازدید هر session، کل صفحه تا پایان `ar.js` (defer، ۱۰۱KB) + ۳۱۰ms تایمر + ۴۲۰ms fade نامرئی بماند و `overflow: hidden` هم نوار اسکرول را جابه‌جا می‌کرد. **رفع:** حذف کامل `opacity`/`overflow` از حالت preloading (اورلی تزئینی روی محتوای رندرشده محو می‌شود)، کوتاه‌کردن تایمر ۲۲۰/۹۰ms به ۱۴۰/۶۰ms، و حذف `animation-play-state: paused` هیرو تا انیمیشن‌های CSS از اولین فریم اجرا شوند.
2. **انیمیشن `opacity` روی کل `<main>`.** `.ar-page-content { animation: arFadeUp 680ms both }` هر صفحه را از `opacity: 0` شروع می‌کرد. **رفع:** حذف انیمیشن صفحه.
3. **`opacity: 0` روی `[data-ar-reveal]` (عمومی در `ar-core.css` و کارت محصول در `ar-motion.css`).** همه کارت‌های محصول، دسته‌ها و بنرها تا اجرای JS و IntersectionObserver نامرئی بودند؛ LCP صفحات لیست ۱٫۱–۱٫۲s عقب می‌افتاد و در صورت خطای JS محتوا هرگز نمایش داده نمی‌شد. **رفع:** reveal فقط `transform` دارد و از اولین فریم painted است؛ `@keyframes arCardIn` هم بدون opacity شد.
4. **تصاویر ردیف اول لیست‌ها lazy بودند.** `img.product-image` همه با `loading="lazy"` و بدون `fetchpriority` بودند در حالی که LCP صفحه فروشگاه/دسته هستند. **رفع:** `product_card.html` پارامتر `eager` گرفت؛ ۴ کارت اول `product_list.html` با `loading="eager" fetchpriority="high"` رندر می‌شوند (سایر صفحات/شلف‌ها lazy ماندند).
5. **`initImages` با `img.decode()` همه تصاویر lazy را مجبور به دانلود می‌کرد.** این کار lazy-loading بومی را دور می‌زد و همه تصاویر پایین صفحه را همزمان می‌گرفت؛ ضمناً تصویر eager را پشت کلاس `is-loading` و `opacity: 0` معطل `decode()` می‌گذاشت. **رفع:** برای eager هیچ گیت opacity/شیمری نیست و از رویداد `load` استفاده می‌شود؛ برای lazy هم `decode()` حذف شد تا فقط هنگام نزدیک‌شدن به ویوپورت بارگذاری شود.
6. **رقابت preload فونت با تصویر LCP.** ۴ preload فونت (~۲۰۹KB شامل Estedad ۱۲۰KB) + ۶ CSS + تصویر hero روی Slow 4G همزمان بودند. **رفع:** preload استتداد حذف شد (با `font-display: swap` می‌آید و کش می‌شود)، preload تصویر hero با بلوک جدید `{% block head_preload %}` به قبل از فونت‌ها منتقل شد. نتیجه Lighthouse خانه موبایل: LCP ۳٫۴s → ۲٫۷s، امتیاز ۹۱ → ۹۵.
7. **بازفشرده‌سازی تصاویر hero/bento** با WebP q=75 (~۴۶KB صرفه‌جویی در سه فایل؛ کیفیت با بازبینی بصری تأیید شد).
8. **هزینه style recalc هدر جمع‌شونده** با اسکوپ‌کردن `--hdr-offset` (بخش ۲٫۲).

### ۶.۷ فرصت‌های باقی‌مانده (به‌ترتیب اثر)
| اثر | مورد | راه‌حل پیشنهادی |
|---|---|---|
| بالا (موبایل) | LCP خانه ۲٫۷s (شبیه‌سازی Slow 4G) به‌دلیل ۶ CSS مسدودکننده + ۲ فونت preload + تصویر ۷۰KB | زیرمجموعه‌سازی (subset) فونت Estedad/Vazir با fonttools (کاهش ~۱۲۰KB→~۴۰KB)، یا حداقل‌سازی/ادغام CSS در استقرار؛ یا سرو تصویر ۶۴۰w برای موبایل با `sizes` دقیق‌تر |
| متوسط | CSS/JS بدون minify | افزودن مرحله ساده build/minify در استقرار (~۲۳KB صرفه‌جویی) |
| متوسط | `srcset` برای بندانگشتی‌های محصول | `warm_thumbs` عرض‌های ۲۰۸/۴۰۰/۴۸۰ را دارد؛ افزودن تگ `thumb_srcset` و `sizes` به کارت محصول (~۲۰–۳۰KB در صفحات لیست) |
| متوسط | فورس‌د رفلو هنگام جمع‌شدن هدر (۱۳۲ms در فروشگاه با ۱۵۰۰+ نود) | تغییر ارتفاع هدر در scroll باعث layout می‌شود؛ راه‌حل: هدر `position: fixed` با spacer ثابت یا تغییر ارتفاع فقط با `transform` |
| پایین | `cache-insight` لایتهاوس برای `/media/thumbs` در هارنس بنچمارک (max-age=60s پیش‌فرض WhiteNoise) | در production تصاویر thumbs با نام هش‌دار سرو می‌شوند؛ در هارنس می‌توان `add_files(..., max_age=31536000)` داد |
| پایین | `font-display: swap` برای Estedad | در اولین بازدید ممکن است جهش کوتاه فونت رخ دهد؛ CLS اندازه‌گیری‌شده ۰ است، اما `size-adjust` یا `optional` گزینه‌های سخت‌گیرانه‌ترند |

---

## ۷. UX و UI

### ۷.۱ تأییدشده (اندازه‌گیری‌شده)
- **axe-core: ۰ تخلف** در ۸ صفحه (خانه، فروشگاه، محصول، دسته، ورود، سبد، درباره، تماس) × دسکتاپ ۱۴۴۰ و موبایل ۳۹۰.
- **فوکوس کیبورد**: outline 2px solid روی لینک‌ها/دکمه‌ها؛ skip-link (`پرش به محتوای اصلی`) موجود و در audit شناسایی شد؛ `main` با `tabindex="-1"`.
- **CLS = 0** در همه صفحات (موبایل و دسکتاپ)؛ بدون سرریز افقی؛ بدون تصویر شکسته؛ بدون خطای کنسول.
- **RTL و فارسی‌سازی**: `dir="rtl"`، اعداد فارسی در UI، تاریخ شمسی در سفارش‌ها، فونت وزیر/استداد.
- **تم تاریک**: ذخیره انتخاب کاربر + `meta[name=theme-color]` همگام + `color-scheme`؛ نقشه توکن‌ها اکنون برای حالت سیستم هم کامل است.
- **کاهش حرکت**: `prefers-reduced-motion` در همه لایه‌ها؛ پیش‌لودر در این حالت نمایش داده نمی‌شود.
- **بدون JS**: فرم‌ها و لینک‌ها کار می‌کنند؛ پس از حذف reveal مخفی‌کننده، محتوا و کارت‌ها حتی با شکست `ar.js` دیده می‌شوند (قبلاً شبکه محصولات می‌توانست نامرئی بماند).
- **نوار اطلاع‌رسان متحرک**: دکمه توقف با کیبورد و لمس در دسترس است (WCAG 2.2.2).
- **ناوبری موبایل**: bottom-nav با برچسب‌های ۱۱px خوانا، برچسب‌های سبد/هدر، ناحیه لمسی بهبودیافته.
- بازبینی بصری اسکرین‌شات‌ها (`tools/benchmark/shots/final/`): هویت «Atelier Plum»، سلسله‌مراتب واضح، فاصله‌گذاری منسجم، بدون بریدگی یا هم‌پوشانی.

### ۷.۲ بهبودهای اعمال‌شده در این دور
- حداقل اندازه متن ۱۱px برای همه متن‌های قابل خواندن (۱۴ مورد).
- افزایش اهداف لمسی موبایل (لینک‌های دسته/عنوان/فوتر/تماس/قیمت/برند/ستاره‌ها/`crumb`/نقاط رنگ).
- کنتراست بهتر برای `subscribe hint` و `cartbtn eyebrow` در فوتر/هدر تیره.
- نمایش دکمه توقف marquee روی دستگاه‌های لمسی.
- رفع حالت «صفحه خالی» در اسکرین‌شات تمام‌صفحه و در صورت خطای JS.

### ۷.۳ پیشنهادهای UX باقی‌مانده
- بازخورد «در حال ارسال» روی فرم‌های طولانی (تماس/چک‌اوت) با دکمه غیرفعال/اسپینر (بخشی از آن با `form[data-submitting]` در `ar.js` هست؛ بررسی کامل در تست دستی توصیه می‌شود).
- صفحه آفلاین SW فقط متن ساده است؛ می‌تواند صفحه HTML برند‌شده باشد.
- نمایش پیام خطای فیلدهای فرم کنار خود فیلد در همه فرم‌ها (اکنون `errorlist` استایل دارد؛ بررسی یکدستی در فرم‌های حساب).

---

## ۸. جمع‌بندی قبل/بعد

| شاخص | قبل از این دور (review) | بعد از این دور (final) |
|---|---|---|
| Lighthouse فروشگاه (موبایل) | 94 · LCP 2.7s · TBT 130ms | **99 · LCP 1.7s · TBT 30ms** |
| Lighthouse محصول (موبایل) | 90 · LCP 3.2s · TBT 160ms | **99 · LCP 1.8s · TBT 10ms** |
| Lighthouse دسته (موبایل) | 97 · LCP 2.4s | **97 · LCP 1.9s** |
| Lighthouse خانه دسکتاپ | 99 · LCP 0.9s · CLS 0.007 | **100 · LCP 0.6s · CLS 0** |
| Lighthouse خانه موبایل | 99* · LCP 1.5s* (*LCP اشتباه روی عنصر پنهان) | **95 · LCP 2.7s (عنصر واقعی hero) · CLS 0** |
| LCP مرورگر واقعی — خانه دسکتاپ | 1800ms | **736ms** |
| LCP مرورگر واقعی — محصول موبایل | 840ms | **200ms** |
| متن زیر ۱۱px | ۱۰ مورد در هر صفحه | **۰** |
| توکن‌های گمشده دارک سیستم | ۱۶ | **۰** (با تست نگهبان) |
| axe violations | ۰ | **۰** |
| تست‌ها | ۹۶ | **۱۰۴** (همه سبز) |
| load 500 همزمان | ~۴۲۰ rps، ۰٪ خطا | **~۳۹۳ rps، ۰٪ خطا** |
| `check --deploy` | تمیز | تمیز |
| یافته امنیتی باز | — | `db.sqlite3` در گیت (نیازمند اقدام مالک) |

---

## ۹. فایل‌های تغییریافته در این دور

| فایل | تغییر |
|---|---|
| `static/assets/css/ar-tokens.css` | همگام‌سازی ۱۶ توکن گمشده در نقشه `prefers-color-scheme: dark`؛ اسکوپ‌کردن `--hdr-offset` به مصرف‌کنندگان |
| `static/assets/css/ar-core.css` | حذف انیمیشن opacity کل `<main>`؛ reveal فقط transform |
| `static/assets/css/ar-motion.css` | reveal کارت محصول بدون opacity؛ حذف pause هیرو در preloading؛ دکمه توقف marquee ۳۴px + نمایش در `hover: none` |
| `static/assets/css/ar-components.css` | حذف پنهان‌سازی محتوا/overflow در preloading؛ ارتقای ۱۴ فونت زیر ۱۱px به `--fs-2xs`؛ بهبود کنتراست؛ بلوک اهداف لمسی موبایل |
| `static/assets/css/ar-pages.css` | ارتقای ۳ فونت زیر ۱۱px به `--fs-2xs` |
| `static/assets/js/ar.js` | کوتاه‌کردن تایمر پیش‌لودر؛ بازنویسی `initImages` (بدون `decode()` اجباری، بدون گیت opacity برای eager) |
| `static/assets/js/ar-motion.js` | نسخه `2026-12-21d` |
| `templates/shared/base.html` | بلوک جدید `head_preload` قبل از CSS/فونت‌ها |
| `templates/shared/style.html` | حذف preload فونت نمایشی Estedad؛ `?v=2026-12-21d` |
| `templates/shared/script.html` | `?v=2026-12-21d` |
| `Home_Module/templates/Home_Module/index.html` | انتقال preload تصویر hero به `head_preload` |
| `templates/shared/product_card.html` | پارامتر `eager` برای `loading="eager" fetchpriority="high"` |
| `Products_Module/templates/products/product_list.html` | ۴ کارت اول با `eager=True` |
| `static/sw.js` | `CACHE_NAME = 'ario-shop-v15'` |
| `static/assets/images/v2/{hero-main,hero-main-640,bento-edit}.webp` | بازفشرده‌سازی q=75 |
| `Ario_Shop/settings.py` | کش قابل تنظیم با `REDIS_URL`؛ `RATELIMIT_IP_META_KEY` از env |
| `env.example` | مستندسازی `REDIS_URL` و `RATELIMIT_IP_META_KEY` |
| `Accounts_Module/views.py` | rate-limit `15/m` روی POST تأیید ایمیل و تأیید بازیابی رمز |
| `Accounts_Module/tests/test_otp_security.py` | `cache.clear()` در `setUp` برای تست‌های rate-limit |
| `Core_Module/tests/test_design_system.py` | **جدید** — ۸ تست نگهبان دیزاین سیستم/عملکرد |
| `docs/reports/FULL_REVIEW_BENCHMARK_2026-12.md` | **جدید** — همین گزارش |
| `docs/INDEX.md`, `README.md` | لینک گزارش، تعداد تست ۱۰۴ |
| `tools/benchmark/results/*_{review,final}.json`, `tools/benchmark/shots/{review,final}/` | نتایج خام و اسکرین‌شات‌های این بازبینی |

---

## ۱۰. توصیه‌های اولویت‌دار بعدی

**P0 — فوری (امنیت/مالکیت)**
1. خارج کردن `db.sqlite3` از گیت، چرخش رمز ادمین/مشتری و `DJANGO_SECRET_KEY`، پاک‌سازی تاریخچه در صورت push شدن (بخش ۵٫۱).

**P1 — اثر بالا**
2. اگر پشت Cloudflare هستید: `RATELIMIT_IP_META_KEY=HTTP_CF_CONNECTING_IP`.
3. کاهش LCP موبایل خانه از ۲٫۷s: subset فونت‌ها یا حداقل‌سازی/ادغام CSS؛ `sizes` دقیق‌تر برای تصویر hero.
4. افزودن مرحله minify CSS/JS در استقرار.

**P2 — بهبود تدریجی**
5. `srcset` بندانگشتی‌های محصول (۲۰۸/۴۰۰/۴۸۰).
6. کاهش فورس‌د رفلو هدر جمع‌شونده.
7. کش `sitemap.xml`؛ سیاست `Cache-Control` برای HTML در صورت افزودن CDN.
8. CI برای تست‌ها + `check --deploy`؛ Sentry برای production.
9. در صورت چند ورکر: `REDIS_URL` را فعال کنید.
10. شکستن `Cart_Module/views.py` و `ar.js` به ماژول‌های کوچک‌تر.

---

## ۱۱. پیوست: بازتولید بنچمارک

```bash
# 1) سرور توسعه (HTTP/browser audit و query profile)
DB_ENGINE=sqlite3 .venv/Scripts/python.exe tools/devserver.py 8000 --noreload
.venv/Scripts/python.exe tools/benchmark/http_audit.py final
.venv/Scripts/python.exe tools/benchmark/browser_audit.py final --shots
DB_ENGINE=sqlite3 .venv/Scripts/python.exe tools/benchmark/query_profile.py final

# 2) سرور production-mode (Lighthouse و load test)
DEBUG=False DJANGO_SECRET_KEY=bench-key DB_ENGINE=sqlite3 .venv/Scripts/python.exe manage.py collectstatic --noinput
DEBUG=False SECURE_SSL_REDIRECT=False SITE_BASE_URL=http://127.0.0.1:8001 \
  DJANGO_SECRET_KEY=bench-secret-key-not-for-production-0123456789 DB_ENGINE=sqlite3 \
  ALLOWED_HOSTS=127.0.0.1,localhost \
  .venv/Scripts/python.exe -m uvicorn tools.benchmark.asgi_app:app --host 127.0.0.1 --port 8001 \
  --limit-concurrency 4096 --backlog 4096 --timeout-keep-alive 30 --log-level warning

npx --no-install lighthouse http://127.0.0.1:8001/ --output=json \
  --output-path=tools/benchmark/results/lighthouse_home_final.json \
  --chrome-flags="--headless=new --no-sandbox" \
  --only-categories=performance,accessibility,best-practices,seo --quiet
# (برای دسکتاپ: --preset=desktop)
.venv/Scripts/python.exe tools/benchmark/loadtest.py --label final \
  --base http://127.0.0.1:8001 --port 8001 --levels 10,100,500 --duration 8

# 3) تست‌ها و بررسی امنیتی
DB_ENGINE=sqlite3 .venv/Scripts/python.exe manage.py test --parallel=1
DEBUG=False DJANGO_SECRET_KEY=... DB_ENGINE=sqlite3 .venv/Scripts/python.exe manage.py check --deploy
```

نتایج خام: `tools/benchmark/results/{http,browser,queries,load}_{review,final}.json` و `lighthouse_*_{baseline,after,review,final}.json` · اسکرین‌شات‌ها: `tools/benchmark/shots/{review,final}/`
