# استقرار (Deployment)

این پوشه فقط نقطه ورود مستندات استقرار است. راهنمای اصلی و به‌روز در [`n8n/proxy-setup/GO-LIVE.md`](../../n8n/proxy-setup/GO-LIVE.md) نگهداری می‌شود و جزئیات آن اینجا تکرار نشده است.

## معماری اعلان‌ها

```
Django (PythonAnywhere) -> Cloudflare Worker (ario-shop-proxy) -> n8n Cloud -> Gmail SMTP / Telegram Bot
```

پلن رایگان PythonAnywhere اجازه درخواست خروجی مستقیم به `n8n.cloud` را نمی‌دهد؛ به همین دلیل درخواست‌ها از یک Cloudflare Worker عبور می‌کنند.

سه وبهوک:

| مسیر | کاربرد |
|---|---|
| `/webhook/django-auth-event` | ایمیل کد تأیید ثبت‌نام و بازیابی رمز عبور |
| `/webhook/order-paid` | ایمیل فاکتور پس از پرداخت سفارش |
| `/webhook/new-order-notify` | اعلان تلگرام سفارش جدید به ادمین |

## فایل‌های مرتبط

- [`n8n/proxy-setup/GO-LIVE.md`](../../n8n/proxy-setup/GO-LIVE.md) — مقادیر فعلی، تنظیمات WSGI، نگاشت استاتیک/مدیا و مراحل باقی‌مانده
- [`deploy/pythonanywhere/wsgi.py`](../../deploy/pythonanywhere/wsgi.py) — فایل WSGI آماده برای کپی روی `/var/www/..._wsgi.py` (افزودن مسیر ونو به `sys.path` و خواندن `~/pa.env`)
- [`n8n/proxy-setup/worker.js`](../../n8n/proxy-setup/worker.js) — سورس Cloudflare Worker
- [`env.example`](../../env.example) — الگوی متغیرهای محیطی تولید (`.env` روی سرور)
- [`requirements.txt`](../../requirements.txt) — وابستگی‌های نصب در virtualenv
- [`docs/reports/BENCHMARK_REPORT.md`](../reports/BENCHMARK_REPORT.md) — بخش ۱۲: یادآوری استقرار روی PythonAnywhere با SQLite

## خلاصه استقرار

1. دریافت کد از GitHub (`Ario0325/Ario-Shop`) در `~/Ario` روی PythonAnywhere (شامل `db.sqlite3` و `media/`).
2. قرار دادن محیط تولید در `~/pa.env` بیرون از ریپو (`DEBUG=False`، `DJANGO_SECRET_KEY`، `DB_ENGINE=sqlite3`، `SITE_BASE_URL`، تنظیمات ایمیل و `N8N_*`). فایل WSGI همین را می‌خواند، پس نیازی به `~/Ario/.env` نیست.
3. ساخت virtualenv با Python 3.13 (`python3.13 -m venv venv`) و اجرای `pip install -r requirements.txt`.
4. اجرای `python manage.py migrate`، `python manage.py collectstatic --noinput` و `python manage.py warm_thumbs`.
5. کپی `deploy/pythonanywhere/wsgi.py` روی `/var/www/n8ncloudflare0325_pythonanywhere_com_wsgi.py` و در تب Web فقط نگاشت `/media/` به `~/Ario/media` را ثبت کنید. نگاشت `/static/` را اضافه نکنید: WhiteNoise فایل‌های استاتیک (هش‌دار، فشرده، با `Cache-Control: immutable`) را از `~/Ario/staticfiles` سرو می‌کند و نگاشت PythonAnywhere این هدرها را از بین می‌برد.
6. Reload در تب Web و بررسی با `python manage.py check --deploy` (و در صورت نیاز یک Reload دیگر تا نگاشت `/media/` فعال شود).
7. اگر CSS/JS منبع تغییر کرده، پیش از commit روی سیستم محلی `python tools/build_assets.py` را اجرا کنید (باندل CSS، JS مینیفای و CSS بحرانی درون‌خطی را می‌سازد).

جزئیات کامل و مقادیر فعلی (n8n، Worker، ربات تلگرام، ایمیل) فقط در `GO-LIVE.md` نگهداری می‌شود.
