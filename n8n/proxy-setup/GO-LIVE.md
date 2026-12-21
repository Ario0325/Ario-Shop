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
- Source code: `/home/n8ncloudflare0325/Ario` (پوشه خالی ساخته شده تا `git clone` داخلش ممکن باشد).
- Virtualenv: `/home/n8ncloudflare0325/Ario/venv` (هنوز ساخته نشده — بعد از آپلود پروژه ساخته می‌شود).
- WSGI file (`/var/www/n8ncloudflare0325_pythonanywhere_com_wsgi.py`) — `pa.env` را قبل از بارگذاری تنظیمات می‌خواند (چون `pa.env` بیرون از ریپو است و با `git pull` دست‌نخورده می‌ماند):

```python
import os
import sys

path = '/home/n8ncloudflare0325/Ario'
if path not in sys.path:
    sys.path.insert(0, path)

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
  - `/static/` → `/home/n8ncloudflare0325/Ario/staticfiles`
  - `/media/` → `/home/n8ncloudflare0325/Ario/media`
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
```

سپس در تب **Web** روی **Reload** بزنید.

> به‌روزرسانی بعدی: `cd ~/Ario && git pull && source venv/bin/activate && pip install -r requirements.txt && python manage.py migrate && python manage.py collectstatic --noinput` و Reload.
>
> نکته: `~/pa.env` بیرون از ریپو است و توسط WSGI خوانده می‌شود؛ نیازی به کپی آن به `~/Ario/.env` نیست. `venv/` و `staticfiles/` در `.gitignore` هستند و `git pull` مزاحمشان نمی‌شود.

---

## تست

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
