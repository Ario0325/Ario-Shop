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
- [`n8n/proxy-setup/worker.js`](../../n8n/proxy-setup/worker.js) — سورس Cloudflare Worker
- [`env.example`](../../env.example) — الگوی متغیرهای محیطی تولید (`.env` روی سرور)
- [`requirements.txt`](../../requirements.txt) — وابستگی‌های نصب در virtualenv
- [`docs/reports/BENCHMARK_REPORT.md`](../reports/BENCHMARK_REPORT.md) — بخش ۱۲: یادآوری استقرار روی PythonAnywhere با SQLite

## خلاصه استقرار

1. دریافت کد از GitHub (`Ario0325/Ario-Shop`) در `~/Ario` روی PythonAnywhere.
2. قرار دادن `.env` تولید در `~/Ario/.env` (`DEBUG=False`، `DJANGO_SECRET_KEY`، `DB_ENGINE=sqlite3`، `SITE_BASE_URL`، تنظیمات ایمیل و `N8N_*`).
3. ساخت virtualenv با Python 3.13 و اجرای `pip install -r requirements.txt`.
4. اجرای `python manage.py migrate` و `python manage.py collectstatic --noinput`.
5. نگاشت `/static/` به `~/Ario/staticfiles` و `/media/` به `~/Ario/media` و تنظیم فایل WSGI مطابق `GO-LIVE.md`.
6. Reload در تب Web و بررسی با `python manage.py check --deploy`.

جزئیات کامل و مقادیر فعلی (n8n، Worker، ربات تلگرام، ایمیل) فقط در `GO-LIVE.md` نگهداری می‌شود.
