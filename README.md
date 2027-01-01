# آریو شاپ (Ario Shop)

[![CI](https://github.com/Ario0325/Ario-Shop/actions/workflows/ci.yml/badge.svg)](https://github.com/Ario0325/Ario-Shop/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django 5.2](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-PythonAnywhere-2ea44f)](https://n8ncloudflare0325.pythonanywhere.com)

فروشگاه اینترنتی فارسی‌زبان و راست‌به‌چپ (RTL) ساخته‌شده با Django 5.2 — کاتالوگ محصولات، سبد خرید، کد تخفیف، سفارش و پرداخت آزمایشی، حساب کاربری با تأیید ایمیل و اعلان‌های ایمیل/تلگرام از طریق n8n.

## فهرست مطالب

- [نمایی از فروشگاه](#نمایی-از-فروشگاه)
- [معرفی پروژه](#معرفی-پروژه)
- [امکانات کلیدی](#امکانات-کلیدی)
- [پشته فناوری](#پشته-فناوری)
- [ساختار پروژه](#ساختار-پروژه)
- [اجرای لوکال](#اجرای-لوکال)
- [متغیرهای محیطی](#متغیرهای-محیطی)
- [تست‌ها](#تستها)
- [استقرار روی PythonAnywhere](#استقرار-روی-pythonanywhere)
- [مستندات](#مستندات)
- [گزارش‌ها](#گزارشها)
- [مشارکت و امنیت](#مشارکت-و-امنیت)
- [مجوز](#مجوز)

## نمایی از فروشگاه

<p align="center">
  <img src="docs/screenshots/home-desktop.webp" alt="صفحهٔ اصلی آریو شاپ — تم روشن (دسکتاپ)" width="640">
  <img src="docs/screenshots/home-mobile.webp" alt="صفحهٔ اصلی آریو شاپ — موبایل" width="150">
</p>
<p align="center">
  <img src="docs/screenshots/product-dark.webp" alt="صفحهٔ محصول — تم تاریک" width="420">
  <img src="docs/screenshots/home-dark.webp" alt="صفحهٔ اصلی — تم تاریک" width="420">
</p>
<p align="center">
  <img src="docs/screenshots/admin-dashboard.webp" alt="داشبورد پنل مدیریت با تاریخ شمسی" width="620">
</p>

## معرفی پروژه

آریو شاپ یک فروشگاه آنلاین Django با معماری **ماژولار (Monolithic Modular)** است؛ هر بخش کسب‌وکار در یک Django App مستقل قرار دارد. رابط کاربری کاملاً فارسی و RTL است، تاریخ‌ها در نمایش شمسی هستند و ذخیره‌سازی در دیتابیس میلادی انجام می‌شود. دیتابیس پیش‌فرض SQLite است (مناسب اجرای محلی و پلن رایگان PythonAnywhere) و با متغیر محیطی `DB_ENGINE` می‌توان به PostgreSQL سوییچ کرد.

## امکانات کلیدی

- **فروشگاه (Storefront):** صفحه اصلی با محصولات جدید و محبوب، دسته‌بندی‌ها، پاپ‌آپ خبرنامه، تم روشن/تیره، منوی پویا (دسکتاپ و موبایل) و طراحی کاملاً واکنش‌گرا.
- **کاتالوگ محصولات:** لیست محصولات با فیلتر دسته‌بندی، برند، سایز، رنگ، محدوده قیمت و موجودی؛ مرتب‌سازی و صفحه‌بندی؛ صفحه دسته‌بندی؛ صفحه محصول با گالری تصاویر، رنگ‌ها، سایزها، محصولات مرتبط، محصول قبلی/بعدی و نظرات.
- **جستجو:** جستجوی محصولات (`/shop/search/`) و پیشنهاد زنده محصول و دسته‌بندی (`/shop/suggest/`).
- **سبد خرید:** سبد مبتنی بر Session برای مهمان و همگام‌سازی با دیتابیس برای کاربر واردشده؛ دراور/دراپ‌داون سبد با AJAX؛ افزودن، حذف و تغییر تعداد؛ نوار پیشرفت ارسال رایگان.
- **کد تخفیف:** درصدی یا مبلغ ثابت، روی کل سبد یا یک محصول خاص، با بازه زمانی، سقف تخفیف، حداقل مبلغ سفارش و محدودیت تعداد استفاده (کل و هر کاربر).
- **سفارش و پرداخت:** Checkout با فرم آدرس، پرداخت آزمایشی (بدون درگاه واقعی) با کاهش اتمیک موجودی انبار، فاکتور آنلاین، لغو سفارش توسط کاربر (با بازگشت موجودی) و اعلان سفارش جدید در پنل ادمین.
- **حساب کاربری:** ورود با ایمیل یا نام کاربری، ثبت‌نام با کد تأیید ۶ رقمی ایمیلی (OTP)، بازیابی رمز عبور با کد یک‌بارمصرف، داشبورد کاربر، لیست سفارشات و نظرات کاربر.
- **نظرات و دیدگاه‌ها:** ثبت نظر فقط برای کاربران واردشده، با تأیید مدیر و محدودیت زمانی بین دو نظر.
- **درباره ما و تماس با ما:** صفحه درباره ما (دیدگاه، ماموریت، تیم، برندها، نظرات مشتریان) و فرم تماس با محدودیت نرخ (Rate Limiting).
- **پنل مدیریت:** ادمین سفارشی‌شده Django با تاریخ شمسی، داشبورد آماری با نمودارهای SVG (بدون CDN)، اعلان لحظه‌ای سفارش‌های جدید و تنظیمات مجزا برای هر ماژول.
- **سئو:** `robots.txt`، `sitemap.xml` (صفحات ثابت، محصولات، دسته‌بندی‌ها)، Canonical، متاتگ‌های Open Graph/Twitter، داده ساختاریافته JSON-LD (Organization، WebSite، Product) و Breadcrumb.
- **PWA:** فایل `manifest.json` و Service Worker (`sw.js`) برای کش دارایی‌های استاتیک.
- **اعلان‌ها و ایمیل:** ارسال ایمیل کد تأیید/بازیابی رمز، ایمیل فاکتور و اعلان تلگرام سفارش جدید از طریق وبهوک‌های n8n (از مسیر Cloudflare Worker).
- **امنیت و کارایی:** CSP با Nonce، هدرهای امنیتی، Rate Limiting روی عملیات حساس، کش تمام‌صفحه‌ای بازدیدکنندگان ناشناس (`PAGE_CACHE_TTL`) و باطل‌سازی خودکار کش با سیگنال‌های مدل‌ها.

## پشته فناوری

| بخش | فناوری |
|---|---|
| Backend | Python 3.13، Django 5.2 |
| دیتابیس | SQLite (پیش‌فرض) یا PostgreSQL با `psycopg` |
| فایل‌های استاتیک | WhiteNoise (`CompressedManifestStaticFilesStorage` در حالت production) |
| فرانت‌اند | Django Templates، HTML/CSS/JS خالص (بدون فریم‌ورک build)، RTL |
| ایمیل و اعلان | n8n Cloud + Cloudflare Worker (پروکسی) + Gmail SMTP + Telegram Bot |
| کتابخانه‌های کمکی | `django-ratelimit`، `jdatetime`، `Pillow`، `requests`، `argon2-cffi`، `python-dotenv` |
| هاست | PythonAnywhere (SQLite) |

## ساختار پروژه

```
Ario/
├── Ario_Shop/          # تنظیمات، urls، wsgi/asgi
├── Core_Module/        # هسته مشترک: میدل‌ور امنیتی، کش صفحه، سئو/JSON-LD، sitemaps، تاریخ شمسی، ابزار تصویر
├── Home_Module/        # صفحه اصلی و robots.txt
├── Products_Module/    # محصولات، دسته‌بندی، برند، جستجو، نظرات
├── Accounts_Module/    # ورود/ثبت‌نام، OTP ایمیل، داشبورد کاربر
├── Cart_Module/        # سبد خرید، کد تخفیف، سفارش، پرداخت، فاکتور، وبهوک‌های n8n
├── Menu_Module/        # منوی پویا (نوار ناوبری و فوتر)
├── Contact_Module/     # فرم تماس و اطلاعات تماس
├── AboutUs_Module/     # صفحه درباره ما، تیم، برندها، نظرات مشتریان
├── templates/          # قالب‌های مشترک (shared) و ادمین
├── static/             # CSS/JS/فونت/تصاویر، sw.js
├── media/              # فایل‌های آپلودی (در گیت نگهداری می‌شود)
├── docs/               # مستندات، گزارش‌ها و اسکرین‌شات‌ها
├── n8n/proxy-setup/    # ورکر Cloudflare و راهنمای go-live
├── tools/              # اسکریپت‌های QA و بنچمارک
├── .github/            # CI، قالب‌های Issue و Pull Request، Dependabot
├── env.example         # الگوی متغیرهای محیطی
├── requirements.txt
├── pyproject.toml      # پیکربندی لینتر (Ruff)
├── CONTRIBUTING.md
├── SECURITY.md
├── CHANGELOG.md
└── manage.py
```

## اجرای لوکال

پیش‌نیاز: Python 3.13 و Git Bash (یا هر ترمینال دیگر).

```bash
# 1) ساخت و فعال‌سازی محیط مجازی
python -m venv .venv
source .venv/Scripts/activate        # Windows / Git Bash

# 2) نصب وابستگی‌ها
pip install -r requirements.txt

# 3) ساخت فایل محیطی
cp env.example .env
# در .env برای توسعه لوکال: DEBUG=True و DB_ENGINE=sqlite3
# (در حالت DEBUG نیازی به DJANGO_SECRET_KEY نیست ولی می‌توانید مقدار بدهید)

# 4) دیتابیس و اجرای سرور
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

سایت روی `http://127.0.0.1:8000/` و پنل مدیریت روی `http://127.0.0.1:8000/admin/` در دسترس است.

نکته‌ها:

- فایل `.env` در گیت نیست؛ فقط `env.example` به‌عنوان الگو در مخزن است.
- در حالت `DEBUG=True` ایمیل‌ها در کنسول چاپ می‌شوند و بک‌اند ایمیل SMTP فعال نیست؛ برای ارسال واقعی کدهای تأیید باید `DEBUG=False` و متغیرهای `N8N_*` معتبر باشند.
- برای پر کردن دیتابیس با داده نمونه: `python manage.py populate_db` (تخریبی است؛ فقط روی دیتابیس توسعه).
- برای ساخت بندانگشتی‌های WebP: `python manage.py warm_thumbs`.
- سوییچ دیتابیس: در `.env` مقدار `DB_ENGINE=postgresql` را همراه با `DB_NAME`، `DB_USER`، `DB_PASSWORD`، `DB_HOST` و `DB_PORT` تنظیم کنید و سپس `python manage.py migrate` را اجرا کنید. مقدار پیش‌فرض `sqlite3` است (فایل `db.sqlite3` یا مسیر `DB_PATH`).

## متغیرهای محیطی

متغیرها از `.env` (در ریشه پروژه) خوانده می‌شوند؛ فهرست کامل در `env.example` و `Ario_Shop/settings.py` است.

| متغیر | پیش‌فرض | توضیح |
|---|---|---|
| `DEBUG` | `False` | حالت توسعه؛ در production باید `False` باشد |
| `DJANGO_SECRET_KEY` | — | در `DEBUG=False` الزامی است (در غیر این صورت خطا می‌دهد) |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1,::1` | فهرست میزبان‌های مجاز با کاما؛ دامنه‌های PythonAnywhere همیشه اضافه می‌شوند |
| `SITE_BASE_URL` | `https://n8ncloudflare0325.pythonanywhere.com` | آدرس عمومی سایت برای Canonical، Open Graph، JSON-LD، sitemap و robots |
| `CANONICAL_HOST_REDIRECT` | `True` در production | هدایت ۳۰۱ سایر هاست‌ها (دامنه‌های اضافه PythonAnywhere) به میزبان `SITE_BASE_URL` |
| `SECURE_SSL_REDIRECT` | `True` در production | هدایت HTTP به HTTPS؛ اگر هاست `X-Forwarded-Proto` را درست نفرستد `False` بگذارید |
| `DB_ENGINE` | `sqlite3` | `sqlite3` یا `postgresql` |
| `DB_PATH` | `BASE_DIR/db.sqlite3` | مسیر دلخواه فایل SQLite |
| `DB_NAME` / `DB_USER` / `DB_PASSWORD` / `DB_HOST` / `DB_PORT` | `ario_shop` / `ario` / — / `127.0.0.1` / `5432` | تنظیمات PostgreSQL (فقط با `DB_ENGINE=postgresql`) |
| `DB_CONN_MAX_AGE` / `DB_CONNECT_TIMEOUT` | `60` / `5` | نگهداری اتصال و مهلت اتصال PostgreSQL (ثانیه) |
| `EMAIL_HOST` / `EMAIL_PORT` / `EMAIL_USE_SSL` | `smtp.gmail.com` / `465` / `True` | SMTP ایمیل (فقط وقتی `DEBUG=False`) |
| `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` | — | نام کاربری و App Password جیمیل |
| `DEFAULT_FROM_EMAIL` | `آریو شاپ <noreply@localhost>` | فرستنده پیش‌فرض ایمیل |
| `N8N_WEBHOOK_URL` | — | وبهوک ثبت‌نام و بازیابی رمز (`/webhook/django-auth-event`) |
| `N8N_WEBHOOK_SECRET` | — | توکن مشترک وبهوک‌ها (باید با `secret_token` در n8n یکی باشد) |
| `N8N_ORDER_WEBHOOK_URL` | — | وبهوک ایمیل فاکتور (`/webhook/order-paid`) |
| `N8N_ORDER_WEBHOOK_SECRET` | مقدار `N8N_WEBHOOK_SECRET` | توکن وبهوک سفارش |
| `N8N_TELEGRAM_WEBHOOK_URL` | — | وبهوک اعلان تلگرام (`/webhook/new-order-notify`) |
| `N8N_SENDER_EMAIL` | — | ایمیل فرستنده که به n8n ارسال می‌شود |
| `N8N_TIMEOUT_SECONDS` | `20` | مهلت درخواست‌های وبهوک (ارسال ایمیل فاکتور در n8n حدود ۴ تا ۵ ثانیه طول می‌کشد) |
| `OTP_EXPIRY_MINUTES` | `15` | مدت اعتبار کد تأیید و بازیابی رمز |
| `OTP_MAX_ATTEMPTS` | `5` | حداکثر تلاش ناموفق برای هر کد یک‌بارمصرف؛ پس از آن کد باطل می‌شود |
| `PAGE_CACHE_TTL` | `120` | مدت کش تمام‌صفحه‌ای بازدیدکنندگان ناشناس (ثانیه) |
| `FREE_SHIPPING_THRESHOLD` | `500000` | سقف ارسال رایگان (تومان) |
| `FLAT_SHIPPING_FEE` | `49000` | هزینه ارسال ثابت (تومان) |
| `LOG_LEVEL` | `INFO` | سطح لاگ‌گیری |

## تست‌ها

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --parallel=1
ruff check .
```

۱۵۸ تست در `Cart_Module/tests/` (جریان سبد، AJAX صفحه سبد، کد تخفیف، پرداخت async و چرخه حیات سفارش: idempotency پرداخت، لغو و برگشت موجودی/تخفیف)، `Accounts_Module/tests/` (امنیت OTP، محدودیت تلاش، محدودیت نرخ تأیید کد، بازیابی رمز و ثبت‌نام)، `Contact_Module/tests/` (محدودیت نرخ فرم تماس)، `Core_Module/tests/` (GZip، بندانگشتی‌ها، سئو: متا، JSON-LD، sitemap، robots و هاست کانونیکال، پایپ‌لاین دارایی‌ها، تصاویر، سخت‌سازی و تست‌های نگهبان دیزاین سیستم: هم‌ترازی توکن‌های تم تاریک، کف اندازه فونت، عدم پنهان‌سازی محتوای LCP با پیش‌بارگذار و احترام به کاهش حرکت) و `Products_Module/tests/` (فیلترها) قرار دارد. تست‌ها روی SQLite و PostgreSQL هر دو پاس می‌شوند.

همین بررسی‌ها در هر Push و Pull Request روی شاخهٔ `main` با گردش‌کار [`.github/workflows/ci.yml`](.github/workflows/ci.yml) اجرا می‌شوند: لینتر Ruff، بررسی سیستم Django، کنترل مهاجرت‌های معوق، ۱۵۸ تست و `check --deploy` با تنظیمات تولید.

## استقرار روی PythonAnywhere

مقادیر و وضعیت فعلی سرویس‌ها (n8n، Cloudflare Worker، ربات تلگرام) در `n8n/proxy-setup/GO-LIVE.md` نگهداری می‌شود. خلاصه مراحل:

1. **دریافت کد** در Bash کنسول PythonAnywhere:

   ```bash
   cd ~
   git clone https://github.com/Ario0325/Ario-Shop.git Ario   # یا: cd ~/Ario && git pull
   ```

2. **فایل محیط تولید** را در `~/pa.env` بیرون از مخزن قرار دهید (بر اساس `env.example`): `DEBUG=False`، `DJANGO_SECRET_KEY` تولیدی، `DB_ENGINE=sqlite3`، `SITE_BASE_URL=https://n8ncloudflare0325.pythonanywhere.com`، ایمیل SMTP و آدرس‌های وبهوک ورکر. فایل WSGI همین فایل را می‌خواند، پس نیازی به `~/Ario/.env` نیست. مقدار `SECURE_SSL_REDIRECT` را فقط اگر هاست `X-Forwarded-Proto` را درست ارسال می‌کند `True` بگذارید.

3. **محیط مجازی و وابستگی‌ها** (Python 3.13):

   ```bash
   cd ~/Ario
   python3.13 -m venv venv
   source venv/bin/activate
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. **دیتابیس و استاتیک**:

   ```bash
   python manage.py migrate
   python manage.py collectstatic --noinput
   python manage.py createsuperuser   # فقط اگر با دیتابیس خالی شروع می‌کنید
   ```

5. **تنظیمات Web tab:** Web app از نوع Manual configuration با Python 3.13، مسیر Source code برابر `/home/n8ncloudflare0325/Ario`، مسیر Virtualenv برابر `/home/n8ncloudflare0325/Ario/venv`، و فایل WSGI مطابق نمونه `GO-LIVE.md`. نگاشت‌ها: **فقط** `/media/` به `/home/n8ncloudflare0325/Ario/media`؛ نگاشت `/static/` را اضافه نکنید چون WhiteNoise فایل‌های استاتیک را از `staticfiles/` با هدر `Cache-Control: immutable` و gzip سرو می‌کند و نگاشت PythonAnywhere این هدرها را از بین می‌برد.

6. **Reload** و بررسی:

   ```bash
   python manage.py check --deploy
   python manage.py test --parallel=1
   ```

نکته: `db.sqlite3` (همراه با `media/`) به‌عنوان Snapshot استقرار به‌صورت آگاهانه در مخزن نگهداری می‌شود تا با clone یا `git pull` داده‌های فروشگاه هم منتقل شوند؛ `migrate` فقط مهاجرت‌های جدید را اعمال می‌کند. برای ساخت بندانگشتی‌های WebP پس از استقرار، `python manage.py warm_thumbs` را اجرا کنید (پوشهٔ `media/thumbs/` در گیت نیست).

## مستندات

فهرست کامل مستندات در [`docs/INDEX.md`](docs/INDEX.md) است. مهم‌ترین‌ها:

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — معماری ماژول‌ها، جریان داده، کش و امنیت
- [`docs/API.md`](docs/API.md) — مسیرها، ویوها و پارامترهای هر endpoint
- [`docs/MODELS.md`](docs/MODELS.md) — مدل‌های داده و روابط
- [`docs/CONVENTIONS.md`](docs/CONVENTIONS.md) — قوانین کدنویسی
- [`docs/frontend-structure.md`](docs/frontend-structure.md) — ساختار قالب‌ها و فایل‌های استاتیک
- [`docs/ROADMAP.md`](docs/ROADMAP.md) — نقشه راه توسعه
- [`docs/SETUP_AND_TESTING_GUIDE.txt`](docs/SETUP_AND_TESTING_GUIDE.txt) — راهنمای راه‌اندازی n8n و تست احراز هویت ایمیلی
- [`docs/n8n_django_auth_guide.md`](docs/n8n_django_auth_guide.md) — راهنمای جامع پیاده‌سازی احراز هویت ایمیلی با n8n
- [`docs/deployment/README.md`](docs/deployment/README.md) — یادداشت استقرار و لینک به `GO-LIVE.md`
- [`n8n/proxy-setup/GO-LIVE.md`](n8n/proxy-setup/GO-LIVE.md) — راهنمای به‌روز go-live روی PythonAnywhere

## گزارش‌ها

- [`docs/reports/BENCHMARK_REPORT.md`](docs/reports/BENCHMARK_REPORT.md) — گزارش بنچمارک، تست و بهینه‌سازی (عملکرد، امنیت، دسترسی‌پذیری، سئو، انتقال به PostgreSQL)
- [`docs/reports/ARCHITECTURE_REVIEW_2026-12.md`](docs/reports/ARCHITECTURE_REVIEW_2026-12.md) — بازبینی معماری و طراحی سیستم (یافته‌ها، اصلاحات و پیشنهادهای فاز بعد)
- [`docs/reports/SEO_AUDIT_2026-12.md`](docs/reports/SEO_AUDIT_2026-12.md) — بازبینی سئو (متابرها، ساختار داده، sitemap/robots، هاست کانونیکال و اصلاحات)
- [`docs/reports/FULL_REVIEW_BENCHMARK_2026-12.md`](docs/reports/FULL_REVIEW_BENCHMARK_2026-12.md) — بازبینی جامع و بنچمارک (معماری، دیزاین سیستم، سئو، امنیت، سرعت، UX/UI): نتایج Lighthouse، مرورگر واقعی، تست بار و پروفایل کوئری + اصلاحات اعمال‌شده
- [`docs/reports/AUDIT_REPORT_2026-12.md`](docs/reports/AUDIT_REPORT_2026-12.md) — گزارش جامع ارتقای ظاهری، ممیزی معماری، امنیت، سئو، سرعت و پاک‌سازی کد بلااستفاده
- [`docs/reports/security_audit_report.md`](docs/reports/security_audit_report.md) — گزارش آدیت امنیتی (تاریخی، ژوئن ۲۰۲۶)
- [`docs/archive/`](docs/archive/) — مستندات و گزارش‌های تاریخی (آدیت قدیمی، پلن تقویم شمسی، ورک‌فلوی قدیمی n8n)

## مشارکت و امنیت

- راهنمای مشارکت، قواعد کدنویسی، Commit و اجرای تست‌ها: [`CONTRIBUTING.md`](CONTRIBUTING.md)
- گزارش خصوصی آسیب‌پذیری‌های امنیتی: [`SECURITY.md`](SECURITY.md)
- قوانین رفتار حرفه‌ای جامعه: [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md)
- تاریخچهٔ تغییرات و نسخه‌ها: [`CHANGELOG.md`](CHANGELOG.md)
- قواعد کدنویسی و معماری: [`docs/CONVENTIONS.md`](docs/CONVENTIONS.md)

## مجوز

این پروژه تحت مجوز [MIT](LICENSE) منتشر شده است.
