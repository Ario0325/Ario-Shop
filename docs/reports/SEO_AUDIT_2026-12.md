# گزارش بازبینی سئو — آریو شاپ

> تاریخ: آذر ۱۴۰۵ (دسامبر ۲۰۲۶) · روش: بازبینی کد قالب‌ها/ویوها/سرویس‌های سئو + کرال صفحات واقعی با داده‌های دیتابیس محلی و تنظیمات شبیه‌سازی‌شده production

## ۱. حکم کلی

پایه سئوی پروژه **خوب و حرفه‌ای** است: تگ‌های متا و Open Graph در همه صفحات کلیدی، `canonical` پویا، `noindex` برای جستجو/فیلتر/صفحات خصوصی، JSON-LD برای Organization/WebSite/Product، BreadcrumbList با microdata، `sitemap.xml` و `robots.txt` پویا، تصاویر با `alt`/ابعاد/`lazy` و `fetchpriority` برای LCP، و ۴۰۴ سفارشی با `noindex`.

با این حال سه مشکل واقعی پیدا و رفع شد: **sitemap روی هاست درخواست ساخته می‌شد (نه دامنه کانونیکال)**، **هاست‌های اضافه PythonAnywhere نسخه ۲۰۰ تکراری سرو می‌کردند (بدون ریدایرکت ۳۰۱)** و **تصویر OG صفحات دسته‌بندی از آیکون پیش‌فرض استفاده می‌کرد** (در حالی که هر ۳۰ دسته تصویر اختصاصی دارند). دو بهبود ساخت داده هم اضافه شد.

## ۲. موارد بررسی‌شده و تأییدشده (بدون مشکل)

| مورد | وضعیت |
|---|---|
| `<html lang="fa-IR" dir="rtl">` و `charset` و viewport | ✅ در همه صفحات |
| `<title>` یکتا در خانه/فروشگاه/دسته/محصول/جستجو/درباره/تماس | ✅ (با نام محصول/دسته و شماره صفحه) |
| `meta description` در همه صفحات عمومی (۵۰ تا ۱۰۵ کاراکتر) | ✅ |
| یک `<h1>` در هر صفحه | ✅ (تست خودکار) |
| `canonical` مطلق روی دامنه ثابت (`SITE_BASE_URL`) | ✅ محصول با `?utm_source` / `?review_submitted` هم به آدرس تمیز کانونیکال می‌شود |
| `noindex, follow` برای جستجو، فیلترها، دسته خالی و صفحات حساب/سبد | ✅ |
| canonical صفحه‌بندی: فقط `?page=N` (حذف `sort` و فیلترها) و `?page=1` → آدرس تمیز | ✅ |
| `/shop/?category=slug` → canonical به `/shop/category/slug/` | ✅ |
| Open Graph (`og:type/title/description/image/url/locale/site_name/image:alt`) | ✅ (نوع `product` در صفحه محصول) |
| JSON-LD: `Organization` (لوگو، تلفن، ایمیل، `sameAs`)، `WebSite` (`inLanguage`)، `Product` (قیمت به ریال ×۱۰، `InStock/OutOfStock`، برند، `aggregateRating`، `sku`، `category`) | ✅ |
| امنیت JSON-LD در برابر تزریق `</script>` | ✅ (escape به `\u003C` و تست) |
| BreadcrumbList (microdata، موقعیت‌ها درست) | ✅ در محصول/دسته/فروشگاه/جستجو |
| `robots.txt` پویا: `Disallow` برای `/admin/`، `/accounts/`، `/cart/`، `/shop/suggest/`، `/*?*sort=` + خط `Sitemap` | ✅ |
| ۴۰۴ سفارشی با `noindex` در production | ✅ |
| تصاویر: `alt` معنادار (تصاویر تزئینی `alt=""`)، `width/height`، `loading="lazy"` و `fetchpriority="high"` روی LCP | ✅ |
| پیش‌بارگذاری (preload) تصویر هیرو صفحه اصلی | ✅ |
| `manifest.json` و `sw.js` با هدر درست | ✅ |

## ۳. مشکلات پیدا شده و رفع‌شده

### ۳.۱ آدرس‌های `sitemap.xml` با هاست درخواست ساخته می‌شدند — مهم
**محل:** `Core_Module/sitemaps.py`, `Products_Module/sitemaps.py`
Django به‌صورت پیش‌فرض `get_host()` و `request.scheme` را برای ساخت URLهای sitemap به کار می‌برد؛ چون سایت روی چند هاست PythonAnywhere پاسخ می‌دهد (و پشت پروکسی TLS است)، هر هاست یک نسخه از URLها (و احتمالاً با `http://`) تولید می‌کرد و با `<link rel="canonical">` هم‌خوان نبود.
**رفع:** کلاس پایه `PinnedOriginSitemap` که همیشه `scheme` و `netloc` را از `SITE_BASE_URL` می‌گیرد (و در نبود آن به رفتار پیش‌فرض برمی‌گردد). هر سه sitemap (ثابت، محصولات، دسته‌بندی‌ها) از آن ارث می‌برند. اکنون هر ۷۱ آدرس با `https://n8ncloudflare0325.pythonanywhere.com/...` تولید می‌شوند، حتی اگر درخواست از هاست دیگری بیاید.

### ۳.۲ هاست‌های غیرکانونیکال نسخه ۲۰۰ تکراری سرو می‌کردند — مهم
**محل:** `Core_Module/middleware.py`, `Ario_Shop/settings.py`
هفت دامنه PythonAnywhere در `ALLOWED_HOSTS` بودند و همه با وضعیت ۲۰۰ کل سایت را نشان می‌دادند؛ ادغام نسخه‌های تکراری فقط به عهده تگ canonical بود.
**رفع:** میدل‌ور `CanonicalHostMiddleware`: در production (`CANONICAL_HOST_REDIRECT=True`، پیش‌فرض وقتی `DEBUG=False`) درخواست‌های `GET/HEAD` روی هر هاستی غیر از میزبان `SITE_BASE_URL` با **۳۰۱** به همان مسیر و query string روی دامنه کانونیکال هدایت می‌شوند. متدهای غیرامن (POST و…) دست‌نخورده رد می‌شوند تا فرم‌ها داده از دست ندهند. با `CANONICAL_HOST_REDIRECT=False` قابل خاموش‌کردن است؛ در DEBUG و تست‌ها غیرفعال است.

### ۳.۳ تصویر Open Graph صفحات دسته‌بندی — متوسط
**محل:** `Products_Module/templates/products/product_list.html`
همه صفحات لیست/دسته/جستجو تصویر پیش‌فرض آیکون را در `og:image` می‌گذاشتند، در حالی که هر ۳۰ دسته تصویر شاخص دارند.
**رفع:** در صفحه دسته‌بندی، `og:image` از `selected_category.image` (با پیشوند `SITE_BASE_URL`) و `og:image:alt` از نام دسته پر می‌شود؛ برای سایر حالت‌ها همان پیش‌فرض قبلی (`block.super`) باقی می‌ماند.

### ۳.۴ تکمیل داده‌های ساختاریافته — بهبود
**محل:** `Core_Module/templatetags/seo_tags.py`
- `Organization`: افزودن `address` (`PostalAddress` با `streetAddress` از `office_address` و `addressCountry: IR`) در کنار `contactPoint` و `sameAs`.
- `WebSite`: افزودن `potentialAction` از نوع `SearchAction` با `urlTemplate` روی `/shop/search/?q={search_term_string}`.

## ۴. فایل‌های تغییریافته

| فایل | تغییر |
|---|---|
| `Core_Module/sitemaps.py` | کلاس `PinnedOriginSitemap` و ارث‌بری `StaticSitemap` از آن |
| `Products_Module/sitemaps.py` | ارث‌بری `ProductSitemap` و `CategorySitemap` از `PinnedOriginSitemap` |
| `Core_Module/middleware.py` | افزودن `CanonicalHostMiddleware` (ریدایرکت ۳۰۱ هاست‌های غیرکانونیکال) |
| `Ario_Shop/settings.py` | افزودن `CanonicalHostMiddleware` به `MIDDLEWARE` و تنظیم `CANONICAL_HOST_REDIRECT` |
| `Core_Module/templatetags/seo_tags.py` | `address` در Organization و `SearchAction` در WebSite |
| `Products_Module/templates/products/product_list.html` | `og:image` و `og:image:alt` اختصاصی دسته‌بندی |
| `Core_Module/tests/test_seo.py` | **جدید** — ۱۹ تست سئو (sitemap، robots، ریدایرکت هاست، متا، JSON-LD، noindex، صفحه‌بندی، ۴۰۴) |
| `env.example`, `README.md`, `docs/INDEX.md` | مستندسازی `CANONICAL_HOST_REDIRECT` و گزارش |

## ۵. نتیجه تست‌ها

```
DB_ENGINE=sqlite3 python manage.py test --parallel=1
Ran 96 tests — OK   (۱۹ تست جدید سئو + ۷۷ تست قبلی)
```

تست‌های جدید شامل: ثابت‌بودن دامنه در همه بخش‌های sitemap و fallback در نبود `SITE_BASE_URL`، خط `Sitemap` در robots.txt، ریدایرکت ۳۰۱ با حفظ مسیر و query، عدم ریدایرکت POST، متا و JSON-LD صفحه اصلی و محصول (قیمت ریالی، موجود/ناموجود، امتیاز)، escape محتوای کاربر در JSON-LD، noindex جستجو/فیلتر/دسته خالی/حساب/سبد، canonical صفحه‌بندی، تصویر OG دسته و ۴۰۴ سفارشی.

## ۶. نکات استقرار و پیشنهادهای بعدی

1. **استقرار:** پس از pull، فایل `.env` تولید روی PythonAnywhere باید `SITE_BASE_URL=https://n8ncloudflare0325.pythonanywhere.com` داشته باشد (از قبل دارد). `CANONICAL_HOST_REDIRECT` پیش‌فرض در production روشن است؛ اگر دامنه دیگری (مثل دامنه اختصاصی جدید) اضافه شد، فقط `SITE_BASE_URL` را تغییر دهید. سپس Reload و ثبت مجدد `sitemap.xml` در Google Search Console.
2. **تگ‌های Twitter/X:** فعلاً فقط `twitter:card` هست و کراولر X از `og:*` به‌عنوان fallback استفاده می‌کند؛ در صورت نیاز به کنترل اختصاصی، افزودن `twitter:title/description/image` (نیازمند بلوک‌های جدا در قالب پایه) در فاز بعد.
3. **۲ محصول از ۴۲ محصول فعال برند ندارند:** برای Rich Result محصول، Google وجود `brand` یا `gtin/mpn` را توصیه می‌کند؛ تکمیل برند در پنل ادمین توصیه می‌شود.
4. **`ItemList` برای صفحات لیست/دسته:** افزودن JSON-LD از نوع `ItemList` می‌تواند شانس نمایش کاروسل محصولات را افزایش دهد (اختیاری).
5. **`lastmod` صفحات ثابت در sitemap:** در حال حاضر فقط محصولات و دسته‌ها `lastmod` دارند؛ در صورت نیاز می‌توان تاریخ به‌روزرسانی محتوای درباره/تماس را اضافه کرد.
6. **برش نام محصول در Breadcrumb:** `crumb_last` با `truncatechars:32` کوتاه می‌شود که در microdata نام کامل محصول را نمی‌دهد؛ در صورت حساسیت به Rich Result بردکرامب، نام کامل در `itemprop="name"` قرار گیرد (اختیاری).
