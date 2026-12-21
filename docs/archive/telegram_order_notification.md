# 📦 راهنمای پیاده‌سازی: اطلاع‌رسانی سفارش جدید از طریق تلگرام

> **آرشیو (تاریخی):** این سند مربوط به اکانت و توکن‌های قدیمی n8n است و اعلان تلگرام در حال حاضر پیاده‌سازی شده است. راهنمای به‌روز: `n8n/proxy-setup/GO-LIVE.md`.

> این فایل یک راهنمای کامل برای یک هوش مصنوعی دیگر است تا کد پروژه Django را ویرایش کرده و سیستم اطلاع‌رسانی سفارش جدید از طریق ربات تلگرام را پیاده‌سازی کند.

---

## 🌐 معماری کلی سیستم

```
Django (PythonAnywhere - Free Plan)
        ↓  HTTP POST
Cloudflare Worker  (پروکسی واسط)
        ↓  HTTP POST
n8n Webhook  (https://tjnryhbtgvrfdcs.app.n8n.cloud/webhook/new-order-notify)
        ↓
Telegram Bot  →  پیام به ادمین
```

### چرا Cloudflare Worker؟
پلن رایگان PythonAnywhere اجازه ارسال درخواست به دامنه‌های خارجی (مثل n8n.cloud) را نمی‌دهد. بنابراین از یک Cloudflare Worker رایگان به عنوان پروکسی استفاده می‌شود که این محدودیت را دور می‌زند.

---

## 📡 اطلاعات n8n Webhook

| مشخصه | مقدار |
|---|---|
| **Webhook URL (Production)** | `https://tjnryhbtgvrfdcs.app.n8n.cloud/webhook/new-order-notify` |
| **HTTP Method** | POST |
| **Content-Type** | application/json |
| **Secret Token** | `ario-shop-secret-token` |
| **Workflow ID** | `TAoxgG2aAdYV81px` |

> ⚠️ این webhook جدید است و باید در n8n اضافه شود (جدا از webhook های موجود).

---

## 📤 ساختار Payload که Django باید ارسال کند

```json
{
  "secret_token": "ario-shop-secret-token",
  "order_id": 142,
  "order_number": "ORD-000142",
  "customer_name": "علی محمدی",
  "customer_email": "ali@example.com",
  "customer_phone": "09123456789",
  "total_price": 450000,
  "shipping_cost": 30000,
  "discount": 0,
  "payment_method": "آنلاین - زرین‌پال",
  "shipping_address": "تهران، خیابان ولیعصر، پلاک ۱۲",
  "items": [
    {
      "name": "کفش اسپرت مردانه",
      "quantity": 1,
      "unit_price": 350000,
      "total_price": 350000
    },
    {
      "name": "جوراب ورزشی",
      "quantity": 2,
      "unit_price": 50000,
      "total_price": 100000
    }
  ],
  "created_at": "2026-06-15T14:30:00Z",
  "status": "paid"
}
```

---

## ☁️ Cloudflare Worker

### این Worker قبلاً برای webhook های دیگر ساخته شده. باید یک مسیر جدید برای سفارش‌ها اضافه شود.

اگر Worker فعلی یک فایل جداگانه است، باید منطق زیر را به آن اضافه کنید:

```javascript
// worker.js  (فایل Cloudflare Worker)

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    
    // --- مسیرهای موجود ---
    if (url.pathname === '/auth-event') {
      return forwardTo(request, 'https://tjnryhbtgvrfdcs.app.n8n.cloud/webhook/django-auth-event');
    }
    
    if (url.pathname === '/order-paid') {
      return forwardTo(request, 'https://tjnryhbtgvrfdcs.app.n8n.cloud/webhook/order-paid');
    }

    // --- مسیر جدید: اطلاع‌رسانی سفارش جدید به تلگرام ---
    if (url.pathname === '/new-order-notify') {
      return forwardTo(request, 'https://tjnryhbtgvrfdcs.app.n8n.cloud/webhook/new-order-notify');
    }

    return new Response('Not Found', { status: 404 });
  }
};

async function forwardTo(request, targetUrl) {
  const body = await request.text();
  const response = await fetch(targetUrl, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: body,
  });
  const responseText = await response.text();
  return new Response(responseText, {
    status: response.status,
    headers: { 'Content-Type': 'application/json' },
  });
}
```

> اگر Worker فعلی ساختار متفاوتی دارد، همان منطق `/new-order-notify` را به آن اضافه کن.

---

## 🐍 کد Django

### ۱. یک فایل جدید `notifications.py` در اپ سفارش‌ها بساز

مسیر پیشنهادی: `orders/notifications.py`

```python
# orders/notifications.py

import requests
import json
import logging
from django.conf import settings

logger = logging.getLogger(__name__)


def notify_new_order_telegram(order):
    """
    اطلاع‌رسانی سفارش جدید به ادمین از طریق تلگرام (از طریق n8n).
    این تابع بعد از ثبت سفارش جدید فراخوانی می‌شود.
    
    Args:
        order: آبجکت Order از Django ORM
    """
    
    # آدرس Cloudflare Worker شما
    CLOUDFLARE_WORKER_URL = getattr(
        settings, 
        'CLOUDFLARE_WORKER_URL', 
        'https://YOUR-WORKER.YOUR-SUBDOMAIN.workers.dev'
    )
    
    endpoint = f"{CLOUDFLARE_WORKER_URL}/new-order-notify"
    
    # ساخت لیست آیتم‌های سفارش
    items = []
    for item in order.items.all():  # نام related_name را بر اساس مدل خودت تنظیم کن
        items.append({
            "name": item.product.name,
            "quantity": item.quantity,
            "unit_price": int(item.unit_price),
            "total_price": int(item.quantity * item.unit_price),
        })
    
    payload = {
        "secret_token": "ario-shop-secret-token",
        "order_id": order.id,
        "order_number": str(order.order_number),  # یا order.id اگر order_number نداری
        "customer_name": order.user.get_full_name() or order.user.username,
        "customer_email": order.user.email,
        "customer_phone": getattr(order, 'phone', '') or getattr(order.user, 'phone', ''),
        "total_price": int(order.total_price),
        "shipping_cost": int(getattr(order, 'shipping_cost', 0)),
        "discount": int(getattr(order, 'discount', 0)),
        "payment_method": getattr(order, 'payment_method', 'آنلاین'),
        "shipping_address": str(getattr(order, 'shipping_address', '')),
        "items": items,
        "created_at": order.created_at.isoformat() if hasattr(order, 'created_at') else '',
        "status": order.status if hasattr(order, 'status') else 'paid',
    }
    
    try:
        response = requests.post(
            endpoint,
            json=payload,
            timeout=10,
        )
        if response.status_code == 200:
            logger.info(f"✅ اطلاع‌رسانی تلگرام برای سفارش {order.id} موفق بود.")
        else:
            logger.warning(
                f"⚠️ اطلاع‌رسانی تلگرام برای سفارش {order.id} ناموفق بود. "
                f"Status: {response.status_code}, Response: {response.text}"
            )
    except requests.exceptions.RequestException as e:
        # عمداً Exception رو raise نمی‌کنیم تا ثبت سفارش متوقف نشود
        logger.error(f"❌ خطا در ارسال اطلاع‌رسانی تلگرام: {str(e)}")
```

---

### ۲. فراخوانی تابع در View مربوط به ثبت سفارش

در هر جایی که سفارش جدید ثبت می‌شود (بعد از تایید پرداخت یا ذخیره سفارش)، این تابع را صدا بزن:

```python
# orders/views.py  یا  orders/signals.py

from .notifications import notify_new_order_telegram

# --- روش ۱: در View مستقیم ---
def payment_callback(request):
    # ... منطق تایید پرداخت ...
    
    order = Order.objects.get(id=order_id)
    order.status = 'paid'
    order.save()
    
    # اطلاع‌رسانی به ادمین از طریق تلگرام
    notify_new_order_telegram(order)
    
    return redirect('order_success')


# --- روش ۲: با Django Signals (پیشنهادی) ---
# در فایل orders/signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Order
from .notifications import notify_new_order_telegram

@receiver(post_save, sender=Order)
def on_order_status_change(sender, instance, created, **kwargs):
    """هروقت وضعیت سفارش به 'paid' تغییر کرد، اطلاع بده."""
    if instance.status == 'paid':
        # فقط وقتی تازه paid شده (نه هر بار ذخیره)
        notify_new_order_telegram(instance)
```

> ⚠️ **نکته مهم:** اگر از Signal استفاده می‌کنی، مطمئن شو که signal فقط یک بار (نه چند بار) برای هر سفارش فیر می‌شود. می‌توانی یک فیلد `telegram_notified = BooleanField(default=False)` به مدل Order اضافه کنی تا جلوی ارسال تکراری را بگیری.

---

### ۳. تنظیمات settings.py

```python
# settings.py

# آدرس Cloudflare Worker
CLOUDFLARE_WORKER_URL = 'https://YOUR-WORKER.YOUR-SUBDOMAIN.workers.dev'

# اطمینان از اینکه requests نصب است
# pip install requests
```

---

### ۴. اضافه کردن فیلد جلوگیری از ارسال تکراری (اختیاری اما توصیه شده)

```python
# orders/models.py

class Order(models.Model):
    # ... فیلدهای موجود ...
    
    # فیلد جدید - جلوگیری از اطلاع‌رسانی تکراری
    telegram_notified = models.BooleanField(default=False)
```

سپس در `notifications.py`:

```python
def notify_new_order_telegram(order):
    if order.telegram_notified:
        logger.info(f"سفارش {order.id} قبلاً اطلاع‌رسانی شده بود.")
        return
    
    # ... کد ارسال ...
    
    if response.status_code == 200:
        order.telegram_notified = True
        order.save(update_fields=['telegram_notified'])
```

---

## 🔧 نکات مهم برای هوش مصنوعی مجری

### نام‌های واقعی مدل
- نام فیلدهای مدل `Order` باید با مدل واقعی پروژه تطابق داشته باشند.
- احتمالاً نام‌های زیر نیاز به تطبیق دارند:
  - `order.items.all()` — ممکن است `order.orderitem_set.all()` باشد
  - `item.product.name` — ممکن است `item.title` یا `item.name` باشد
  - `item.unit_price` — ممکن است `item.price` باشد
  - `order.shipping_address` — ممکن است یک ForeignKey به مدل `Address` باشد

### مدیریت خطا
- **مهم‌ترین نکته:** اگر ارسال به تلگرام شکست خورد، ثبت سفارش **نباید** متوقف شود.
- تمام کد اطلاع‌رسانی باید داخل `try/except` باشد.
- فقط `logger.error` بزن، `raise` نکن.

### وابستگی‌ها
```bash
pip install requests
```
احتمالاً `requests` از قبل نصب است اما مطمئن شو.

---

## ✅ چک‌لیست پیاده‌سازی

- [ ] Cloudflare Worker مسیر `/new-order-notify` را اضافه کرده‌ای
- [ ] فایل `orders/notifications.py` ساخته شده
- [ ] نام فیلدهای مدل با مدل واقعی تطابق دارد
- [ ] تابع در جای مناسب (view یا signal) فراخوانی می‌شود
- [ ] `CLOUDFLARE_WORKER_URL` در `settings.py` تنظیم شده
- [ ] (اختیاری) فیلد `telegram_notified` به مدل اضافه شده و migrate شده

---

## 🧪 تست

برای تست، می‌توانی موقتاً این کد را در shell Django اجرا کنی:

```python
# python manage.py shell
from orders.models import Order
from orders.notifications import notify_new_order_telegram

order = Order.objects.last()  # آخرین سفارش
notify_new_order_telegram(order)
```

---

## 📋 جمع‌بندی تغییرات

| فایل | عملیات |
|---|---|
| `worker.js` (Cloudflare) | اضافه کردن مسیر `/new-order-notify` |
| `orders/notifications.py` | فایل جدید — تابع ارسال به تلگرام |
| `orders/views.py` یا `orders/signals.py` | فراخوانی `notify_new_order_telegram` |
| `orders/models.py` | (اختیاری) فیلد `telegram_notified` |
| `settings.py` | اضافه کردن `CLOUDFLARE_WORKER_URL` |

---

*این فایل توسط Claude برای پروژه آریو شاپ تهیه شده است.*
