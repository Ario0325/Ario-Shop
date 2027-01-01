# Changelog

همهٔ تغییرات مهم این پروژه در این فایل ثبت می‌شود.

قالب این فایل بر اساس [Keep a Changelog](https://keepachangelog.com/fa/1.1.0/) است و نسخه‌گذاری از [Semantic Versioning](https://semver.org/lang/fa/) پیروی می‌کند.

## [Unreleased]

### Added

- استانداردهای مخزن حرفه‌ای: گردش‌کار CI (لینتر Ruff، بررسی‌های Django، مهاجرت‌ها، ۱۵۸ تست و `check --deploy`)، قالب‌های Issue و Pull Request، Dependabot، `CODEOWNERS`، `SECURITY.md`، `CONTRIBUTING.md`، `CODE_OF_CONDUCT.md`، `LICENSE` (MIT)، `.editorconfig`، `.gitattributes` و `pyproject.toml`.
- اسکرین‌شات‌های بهینه‌شدهٔ ویترین، صفحهٔ محصول، تم تاریک و پنل مدیریت در `docs/screenshots/` و نمایش آن‌ها در README.
- بخش‌های نشان‌ها (Badges)، فهرست مطالب و راهنمای مشارکت/امنیت/مجوز در `README.md`.

### Changed

- گزارش جامع ممیزی از ریشهٔ مخزن به [`docs/reports/AUDIT_REPORT_2026-12.md`](docs/reports/AUDIT_REPORT_2026-12.md) منتقل شد.
- README با واقعیت فعلی استقرار هم‌تراز شد: نگاشت `/static/` روی PythonAnywhere حذف شده و WhiteNoise فایل‌های استاتیک را سرو می‌کند؛ `db.sqlite3` و `media/` به‌صورت آگاهانه در مخزن نگهداری می‌شوند؛ تعداد تست‌ها به ۱۵۸ به‌روز شد.
- راهنمای اکسپرت‌های WorkBuddy و گزارش ارتقای آن‌ها به `docs/` اضافه و در `docs/INDEX.md` فهرست شد.

### Fixed

- رفع خطاهای لینتر: `except`های بدون نوع در `Core_Module/admin_widgets.py` و متغیر بلااستفاده در `tools/build_assets.py`.

## [1.0.0] - 2026-12-29

نخستین انتشار عمومی و Snapshot استقرار روی PythonAnywhere.

### Added

- فروشگاه اینترنتی فارسی و راست‌به‌چپ با معماری ماژولار Django 5.2: `Home_Module`، `Products_Module`، `Cart_Module`، `Accounts_Module`، `Menu_Module`، `Contact_Module`، `AboutUs_Module` و هستهٔ مشترک `Core_Module`.
- کاتالوگ محصولات با فیلتر دسته‌بندی، برند، سایز، رنگ، قیمت و موجودی؛ جستجو و پیشنهاد زنده؛ صفحهٔ محصول با گالری، رنگ‌ها، سایزها، محصولات مرتبط و نظرات.
- سبد خرید مبتنی بر Session/دیتابیس با دراور AJAX، نوار پیشرفت ارسال رایگان، کد تخفیف (درصدی/مبلغ ثابت، بازهٔ زمانی، سقف تخفیف، محدودیت استفاده) و Checkout با پرداخت آزمایشی، کاهش اتمیک موجودی، فاکتور آنلاین و لغو سفارش با بازگشت موجودی.
- حساب کاربری با ورود ایمیل/نام کاربری، ثبت‌نام و بازیابی رمز با کد یک‌بارمصرف (OTP) ایمیلی، داشبورد کاربر، سفارش‌ها و نظرات.
- پنل مدیریت سفارشی Django با تاریخ شمسی، داشبورد آماری و نمودارهای SVG، اعلان لحظه‌ای سفارش‌های جدید و فشرده‌سازی خودکار تصاویر آپلودی.
- طراحی Liquid Glass برای ویترین و ادمین، تم روشن/تیره، انیمیشن‌های کاهش‌پذیر (`prefers-reduced-motion`)، PWA (`manifest.json` و `sw.js`).
- سئو: `robots.txt`، `sitemap.xml`، Canonical، هدایت ۳۰۱ هاست کانونیکال، متاتگ‌های Open Graph/Twitter، دادهٔ ساختاریافتهٔ JSON-LD (Organization، WebSite، Product) و Breadcrumb.
- اعلان‌ها و ایمیل از طریق n8n Cloud با پروکسی Cloudflare Worker، SMTP جیمیل و ربات تلگرام.
- ابزارهای QA و بهینه‌سازی در `tools/`: `build_assets.py`، `devserver.py`، `motion_qa.py`، `admin_qa.py`، `admin_perf.py`، `interaction_check.py`، `render_check.py`، `notify_diag.py`، `subset_fonts.py`، `subset_icons.py` و `benchmark/`.
- مستندات فنی در `docs/`: معماری، API، مدل‌های داده، قوانین کدنویسی، ساختار فرانت‌اند، نقشهٔ راه و گزارش‌های ممیزی/بنچمارک/سئو/امنیت.

### Changed

- پایپ‌لاین دارایی‌ها: CSS بحرانی درون‌خطی برای صفحات عمومی و احراز هویت (هر دو تم و سه Viewport)، بارگذاری غیرهمگام باندل CSS، مینیفای JS و زیرمجموعه‌سازی فونت‌ها.
- تصاویر ریسپانسیو WebP برای بنرهای صفحهٔ اصلی و بندانگشتی‌های محصولات.
- پیکربندی استقرار روی PythonAnywhere: WSGI آماده در `deploy/pythonanywhere/wsgi.py`، خواندن محیط از `~/pa.env` و سرو استاتیک با WhiteNoise.

### Fixed

- جلوگیری از پرش تم تاریک در ناوبری موبایل با تثبیت `data-theme` و `color-scheme` در ابتدای صفحه.
- رفع کنتراست کارت‌ها در تم تاریک و هم‌ترازی عنوان‌ها در موبایل RTL.
- رندر یک‌بارهٔ CSS بحرانی (اجرای تگ‌های Django داخل کامنت‌های HTML).
- چرخهٔ حیات سفارش و پرداخت: Idempotency پرداخت، لغو و بازگشت موجودی/تخفیف، مهلت ۲۰ ثانیه‌ای وبهوک فاکتور n8n.

### Performance

- کش تمام‌صفحه‌ای بازدیدکنندگان ناشناس با باطل‌سازی خودکار روی سیگنال‌های مدل، GZip، پشتیبانی اختیاری از Redis و بهینه‌سازی کوئری‌ها.
- بازطراحی ادمین با شیشهٔ مایع ارزان: `backdrop-filter` فقط روی نوارها و لایه‌های شناور، اسکرول ۶۰fps.

### Security

- CSP مبتنی بر Nonce، هدرهای امنیتی، Rate Limiting روی عملیات حساس، محدودیت تلاش OTP، Sanitizer URL منوها و نقشه، قید `stock >= 0` در دیتابیس و حفاظت `PROTECT` روی حذف دسته.

### Documentation

- `README.md` جامع، `docs/INDEX.md`، `env.example`، `n8n/proxy-setup/GO-LIVE.md` و گزارش‌های `docs/reports/`.

[Unreleased]: https://github.com/Ario0325/Ario-Shop/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/Ario0325/Ario-Shop/releases/tag/v1.0.0
