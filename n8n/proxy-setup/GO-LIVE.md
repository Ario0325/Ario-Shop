# راهنمای فعلی دیپلوی — آریو شاپ (n8n جدید + Cloudflare جدید + PythonAnywhere)

> این فایل وضعیت واقعی و به‌روز است. راهنمای قدیمی در `docs/archive/n8n-legacy-setup.md` و `Telegram-Setup.md` مربوط به اکانت‌های قدیمی است.
> مخزن گیت دیپلوی: `https://github.com/Ario0325/Ario-Shop` (شامل کد، `db.sqlite3` با داده‌های فروشگاه، و `media/`).

## مقادیر فعلی

| مورد | مقدار |
|---|---|
| دامنه PythonAnywhere | `https://n8ncloudflare0325.pythonanywhere.com` |
| یوزرنیم PythonAnywhere | `n8ncloudflare0325` |
| n8n | `https://aliabdi.app.n8n.cloud` — Workflow: `Ario Shop - Automation` (ID: `OCHuAFFdp9WLQygn`) |
| Cloudflare Worker | `https://ario-shop-proxy.n8ncloudflare0325.workers.dev` |
| ایمیل فروشگاه (SMTP) | `arioshop652@gmail.com` (App Password در `.env` / `~/pa.env`) |
| ربات تلگرام | `@Aria_Shop_Orders_bot` |
| توکن وبهوک‌ها | `N8N_WEBHOOK_SECRET` در `.env` (باید با `secret_token` داخل نودهای IF ورک‌فلو یکی باشد) |

## معماری

```
Django (PythonAnywhere) → Cloudflare Worker (ario-shop-proxy) → n8n (aliabdi.app.n8n.cloud) → Gmail SMTP / Telegram Bot
```

سه وبهوک: `/webhook/django-auth-event` (ثبت‌نام و بازیابی رمز)، `/webhook/order-paid` (فاکتور)، `/webhook/new-order-notify` (تلگرام).

---

## آنچه روی PythonAnywhere انجام شده

- ایمیل اکانت تأیید شده است.
- Web app ساخته شده: **Manual configuration**، Python **3.13**.
- Source code: `/home/n8ncloudflare0325/Ario` (کلون‌شده از `Ario-Shop`).
- Virtualenv: `/home/n8ncloudflare0325/Ario/venv` (Python 3.13، ساخته شده و وابستگی‌ها نصب شده).
- WSGI file (`/var/www/n8ncloudflare0325_pythonanywhere_com_wsgi.py`) — همان فایل [`deploy/pythonanywhere/wsgi.py`](../../deploy/pythonanywhere/wsgi.py) در ریپو است؛ بعد از هر clone فقط با یک `cp` کپی می‌شود (بخش «دیپلوی از گیت‌هاب» پایین‌تر). این فایل سه کار می‌کند: افزودن مسیر ریپو و مسیر `site-packages` ونو به `sys.path` (uWSGI پایتون‌اِنی‌ور خودش را اجرا می‌کند و ونو را به `sys.path` اضافه نمی‌کند)، خواندن `~/pa.env` پیش از بارگذاری تنظیمات (چون `pa.env` بیرون از ریپو است و با `git pull` دست‌نخورده می‌ماند)، و ساخت اپلیکیشن Django:

```python
import os
import sys

path = '/home/n8ncloudflare0325/Ario'
venv_site = '/home/n8ncloudflare0325/Ario/venv/lib/python3.13/site-packages'

for p in (path, venv_site):
    if p not in sys.path:
        sys.path.insert(0, p)

os.chdir(path)

# Load production environment from ~/pa.env (kept outside the git repo)
try:
    from dotenv import load_dotenv
    load_dotenv('/home/n8ncloudflare0325/pa.env')
except Exception:
    pass

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Ario_Shop.settings')

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

- Static files:
  - `/static/` → **در تب Web نگاشت ندهید**؛ WhiteNoise (با `CompressedManifestStaticFilesStorage`) فایل‌های استاتیک را از `staticfiles/` با هدر `Cache-Control: immutable` و فشرده‌سازی gzip/br سرو می‌کند. نگاشت `/static/` در PythonAnywhere این هدرها را حذف می‌کند و امتیاز «Use efficient cache lifetimes» در PageSpeed را پایین می‌آورد.
  - `/media/` → `/home/n8ncloudflare0325/Ario/media` (فایل‌های آپلودی کاربران؛ باید نگاشت بماند)
  - نکته: بعد از تغییر نگاشت‌ها یا اولین clone، حتماً **Reload** بزنید؛ وگرنه مسیر `/media/` به اپ Django می‌رسد و ۴۰۴ برمی‌گرداند.
- فایل محیط تولید در `/home/n8ncloudflare0325/pa.env` آماده است (شامل DEBUG=False، SECRET_KEY تولیدی، دامنه جدید، ایمیل و آدرس‌های ورکر جدید).

---

## دیپلوی از گیت‌هاب (مخزن `Ario-Shop`)

مخزن عمومی است و شامل کد، `db.sqlite3` (محصولات، سفارش‌ها، کاربران) و `media/` است؛ پس با clone همه داده‌ها هم می‌آیند. در **Consoles → Bash** روی PythonAnywhere:

```bash
# 1) دریافت پروژه (پوشه ~/Ario خالی است، پس clone داخل آن کار می‌کند)
cd ~/Ario
git clone https://github.com/Ario0325/Ario-Shop.git .

# 2) ساخت virtualenv (همان مسیری که در تب Web ثبت شده: /home/n8ncloudflare0325/Ario/venv)
python3.13 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# 3) بررسی تنظیمات، دیتابیس و فایل‌های استاتیک
python manage.py check --deploy
python manage.py migrate            # db.sqlite3 از گیت آمده؛ migrate فقط بررسی/اعمال مهاجرت‌های جدید است
python manage.py collectstatic --noinput
python manage.py warm_thumbs        # ساخت تصاویر WebP (پوشه media/thumbs در گیت نیست)

# 4) خروج از virtualenv (اختیاری)
deactivate

# 5) کپی فایل WSGI آماده از ریپو (مسیر ونو و خواندن ~/pa.env در آن هست)
cp ~/Ario/deploy/pythonanywhere/wsgi.py /var/www/n8ncloudflare0325_pythonanywhere_com_wsgi.py
```

سپس در تب **Web** روی **Reload** بزنید (بدون Reload، نگاشت `/media/` فعال نمی‌شود و `/media/...` با ۴۰۴ برمی‌گردد).

> به‌روزرسانی بعدی: `cd ~/Ario && git pull && source venv/bin/activate && pip install -r requirements.txt && python manage.py migrate && python manage.py collectstatic --noinput` و Reload. اگر فایل‌های CSS/JS منبع (`static/assets/css/ar-*.css`، `static/assets/js/ar*.js`) تغییر کرده‌اند، پیش از commit روی سیستم محلی `python tools/build_assets.py` را اجرا کنید (باندل، JS مینیفای و CSS بحرانی را بازمی‌سازد؛ تست `Core_Module.tests.test_assets` کهنگی را می‌گیرد).
>
> نکته: `~/pa.env` بیرون از ریپو است و توسط WSGI خوانده می‌شود؛ نیازی به کپی آن به `~/Ario/.env` نیست. `venv/` و `staticfiles/` در `.gitignore` هستند و `git pull` مزاحمشان نمی‌شود.

---

## تست

ابزار عیب‌یابی (روی PythonAnywhere با `venv/bin/python tools/notify_diag.py`):

```bash
python tools/notify_diag.py                    # تنظیمات فعال، ۱۰ سفارش آخر و خطوط [n8n]/[telegram] لاگ
python tools/notify_diag.py --send-order 31    # ارسال واقعی payload فاکتور همان سفارش (زمان و پاسخ n8n را نشان می‌دهد)
python tools/notify_diag.py --send-telegram 31 # ارسال واقعی اعلان تلگرام
```

> ⏱ ارسال ایمیل فاکتور در n8n حدود ۴ تا ۵ ثانیه طول می‌کشد (ساخت HTML + SMTP جیمیل)، بنابراین `N8N_TIMEOUT_SECONDS` روی ۲۰ ثانیه تنظیم شده است. با مقدار قبلی (۳ ثانیه) جنگو زودتر از n8n بی‌خیال می‌شد و در لاگ «timeout» ثبت می‌کرد، هرچند n8n ایمیل را در ادامه ارسال می‌کرد.
>
> 📌 شاخهٔ تلگرام (`new-order-notify`) تا وقتی chatId ربات `@Aria_Shop_Orders_bot` در نود «ارسال پیام تلگرام» خالی باشد با خطای ۵۰۰ برمی‌گردد؛ کافی است یک‌بار در تلگرام به ربات `/start` بدهید و بعد `python .workbuddy-ai/n8n-rebuild/finish_telegram.py` اجرا شود (یا chatId را دستی در n8n ست کنید).

```bash
# از Bash خود PythonAnywhere یا هر جای دیگر
curl https://ario-shop-proxy.n8ncloudflare0325.workers.dev/
# → {"status":"ok", ...}

curl -X POST https://ario-shop-proxy.n8ncloudflare0325.workers.dev/webhook/django-auth-event \
  -H "Content-Type: application/json" \
  -d '{"event":"register","email":"arioshop652@gmail.com","username":"تست","code":"123456","secret_token":"<N8N_WEBHOOK_SECRET>"}'
# → {"status":"ok","message":"email sent"}

curl -X POST https://ario-shop-proxy.n8ncloudflare0325.workers.dev/webhook/new-order-notify \
  -H "Content-Type: application/json" \
  -d '{"secret_token":"<N8N_WEBHOOK_SECRET>","order_id":1,"order_number":"TEST-1","customer_name":"تست","customer_email":"a@b.com","customer_phone":"0912","total_price":100000,"shipping_cost":0,"discount":0,"payment_method":"آنلاین","shipping_address":"تهران","items":[],"created_at":"2026-12-21","status":"paid"}'
```

سپس روی سایت: ثبت‌نام با ایمیل واقعی، فراموشی رمز، و یک سفارش آزمایشی.

---

## تغییرات کد نسبت به نسخه قبل

- `n8n/proxy-setup/worker.js` → `N8N_BASE_URL = "https://aliabdi.app.n8n.cloud"` (دیپلوی‌شده با API روی اکانت Cloudflare جدید).
- `Ario_Shop/settings.py` → دامنه `n8ncloudflare0325.pythonanywhere.com` به `_PYTHONANYWHERE_HOSTS` و پیش‌فرض `SITE_BASE_URL` اضافه شد.
- `env.example` → آدرس‌های ورکر جدید و ایمیل فروشگاه.
- ورک‌فلو در n8n جدید ساخته شد؛ `secret_token`ها به مقدار جدید در `.env` تغییر کرد و ایمیل فرستنده `arioshop652@gmail.com` شد.
