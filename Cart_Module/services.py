"""
سرویس‌های دامنه سبد خرید: همگام‌سازی سبد، کد تخفیف، چرخه حیات سفارش و اعلان‌ها
"""
import logging
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone

from Core_Module.webhooks import post_webhook
from .models import CartItem

logger = logging.getLogger(__name__)

CART_SESSION_KEY = 'cart'
DISCOUNT_SESSION_KEY = 'discount_code'


# ─────────────────────────────────────────────────────────────────────────────
# سرویس‌های سبد خرید (DB sync)
# ─────────────────────────────────────────────────────────────────────────────

def load_cart_from_db(request):
    """وقتی کاربر وارد شد، سبد ذخیره شده را به سشن منتقل می‌کند."""
    if not request.user.is_authenticated:
        return

    session_cart = request.session.get(CART_SESSION_KEY) or {}
    items = CartItem.objects.filter(user=request.user).select_related('product')
    if not items.exists():
        return

    for item in items:
        pid = str(item.product_id)
        session_cart[pid] = max(session_cart.get(pid, 0), item.quantity)

    request.session[CART_SESSION_KEY] = session_cart
    request.session.modified = True


def sync_cart_to_db(request):
    """سبد سشن را در خروج/ورود در دیتابیس ذخیره می‌کند."""
    if not request.user.is_authenticated:
        return

    session_cart = request.session.get(CART_SESSION_KEY) or {}
    if not session_cart:
        CartItem.objects.filter(user=request.user).delete()
        return

    with transaction.atomic():
        for pid, qty in session_cart.items():
            if qty < 1:
                continue
            CartItem.objects.update_or_create(
                user=request.user,
                product_id=int(pid),
                defaults={'quantity': qty},
            )

        CartItem.objects.filter(user=request.user).exclude(
            product_id__in=list(session_cart.keys())
        ).delete()


def merge_cart_on_login(request):
    """سبد مهمان سشن را با سبد ذخیره‌شدهٔ حساب ادغام می‌کند.

    قاعدهٔ ادغام ``max`` است تا مقدار ثبت‌شده قبلی کم نشود و آیتم تکراری
    ساخته نشود. سپس سبد سشن به‌روزرسانی می‌شود و در دیتابیس ذخیره می‌گردد.
    """
    if not request.user.is_authenticated:
        return

    session_cart = request.session.get(CART_SESSION_KEY) or {}
    if session_cart:
        from Products_Module.models import Product

        valid_ids = set(
            Product.objects.filter(pk__in=list(session_cart.keys()))
            .values_list('pk', flat=True)
        )
        stored = {
            item.product_id: item
            for item in CartItem.objects.filter(user=request.user)
        }
        for raw_pid, raw_qty in session_cart.items():
            try:
                pid = int(raw_pid)
                qty = int(raw_qty)
            except (TypeError, ValueError):
                continue
            if qty < 1 or pid not in valid_ids:
                continue
            item = stored.get(pid)
            merged = max(qty, item.quantity) if item else qty
            if item:
                if item.quantity != merged:
                    item.quantity = merged
                    item.save(update_fields=['quantity'])
            else:
                CartItem.objects.create(user=request.user, product_id=pid, quantity=merged)

    load_cart_from_db(request)
    sync_cart_to_db(request)
    request.session['_cart_loaded'] = True
    _clear_cart_cache(request)


def cart_cache_key(request):
    """کلید کش مشترک برای context سبد (هدر، دراور و صفحهٔ سبد)."""
    if request.user.is_authenticated:
        return f'cartctx2_user_{request.user.id}'
    if request.session.session_key:
        return f'cartctx2_session_{request.session.session_key}'
    return None


def _clear_cart_cache(request):
    key = cart_cache_key(request)
    if key:
        cache.delete(key)


# ─────────────────────────────────────────────────────────────────────────────
# سرویس‌های کد تخفیف
# ─────────────────────────────────────────────────────────────────────────────

def get_active_discount_code(request):
    """
    کد تخفیف فعال در سشن را برمی‌گرداند.
    اگر کدی در سشن نباشد یا کد دیگر معتبر نباشد، None برمی‌گرداند.
    """
    from .models import DiscountCode

    code_str = request.session.get(DISCOUNT_SESSION_KEY)
    if not code_str:
        return None

    try:
        code = DiscountCode.objects.select_related('product').get(
            code=code_str.upper(),
            is_active=True,
        )
    except DiscountCode.DoesNotExist:
        # کد دیگر وجود ندارد یا غیرفعال شده - از سشن پاک کن
        request.session.pop(DISCOUNT_SESSION_KEY, None)
        request.session.modified = True
        return None

    return code


def validate_discount_code(code_str, cart_items, user, request=None):
    """
    اعتبارسنجی کامل یک کد تخفیف.

    پارامترها:
        code_str: رشته کد تخفیف
        cart_items: لیست آیتم‌های سبد (از _cart_item_list)
        user: شیء کاربر
        request: درخواست HTTP (اختیاری)

    برمی‌گرداند:
        (discount_code_obj, error_message)
        اگر معتبر باشد: (DiscountCode, None)
        اگر نامعتبر باشد: (None, 'پیام خطا')
    """
    from .models import DiscountCode

    if not code_str:
        return None, 'کد تخفیف وارد نشده است.'

    code_str = code_str.strip().upper()

    try:
        code = DiscountCode.objects.select_related('product').get(code=code_str)
    except DiscountCode.DoesNotExist:
        return None, 'کد تخفیف وارد شده معتبر نیست.'

    # بررسی فعال بودن
    if not code.is_active:
        return None, 'این کد تخفیف فعال نیست.'

    # بررسی تاریخ شروع
    now = timezone.now()
    if code.starts_at and now < code.starts_at:
        return None, 'این کد تخفیف هنوز فعال نشده است.'

    # بررسی تاریخ انقضا
    if code.ends_at and now > code.ends_at:
        return None, 'این کد تخفیف منقضی شده است.'

    # بررسی سقف کل استفاده
    if not code.has_usage_remaining():
        return None, 'ظرفیت استفاده از این کد تخفیف تمام شده است.'

    # بررسی سقف استفاده هر کاربر
    if not code.user_can_use(user):
        return None, 'شما قبلاً از این کد تخفیف استفاده کرده‌اید.'

    # بررسی حداقل مبلغ سفارش
    cart_total = sum(item['total'] for item in cart_items)
    if code.min_order_amount and cart_total < code.min_order_amount:
        return None, (
            f'حداقل مبلغ سفارش برای استفاده از این کد '
            f'{code.min_order_amount:,.0f} تومان است.'
        )

    # بررسی وجود محصول در سبد (برای scope=product)
    if code.scope == DiscountCode.SCOPE_PRODUCT:
        product_ids_in_cart = {item['product'].id for item in cart_items}
        if code.product_id not in product_ids_in_cart:
            product_name = code.product.name if code.product else 'محصول مورد نظر'
            return None, f'این کد تخفیف فقط برای «{product_name}» معتبر است و آن محصول در سبد شما نیست.'

    return code, None


def apply_discount_to_session(request, code_str):
    """کد تخفیف را در سشن ذخیره می‌کند."""
    request.session[DISCOUNT_SESSION_KEY] = code_str.strip().upper()
    request.session.modified = True


def remove_discount_from_session(request):
    """کد تخفیف را از سشن حذف می‌کند."""
    request.session.pop(DISCOUNT_SESSION_KEY, None)
    request.session.modified = True


def calculate_cart_with_discount(cart_items, discount_code):
    """
    محاسبه مبالغ سبد خرید با احتساب تخفیف.

    برمی‌گرداند:
        dict با کلیدهای:
            subtotal: جمع قبل از تخفیف
            discount_amount: مبلغ تخفیف
            total_payable: مبلغ قابل پرداخت
            discounted_product_id: شناسه محصول تخفیف‌خورده (یا None)
    """
    subtotal = sum(item['total'] for item in cart_items)

    if discount_code:
        discount_amount, base_amount, discounted_product_id = discount_code.get_discount_for_cart(cart_items)
    else:
        discount_amount = Decimal('0')
        discounted_product_id = None

    total_payable = max(subtotal - discount_amount, Decimal('0'))

    return {
        'subtotal': subtotal,
        'discount_amount': discount_amount,
        'total_payable': total_payable,
        'discounted_product_id': discounted_product_id,
    }


def build_cart_totals(cart_items, discount_code=None):
    """جمع سبد، تخفیف و هزینهٔ ارسال را در یک‌جا حساب می‌کند.

    آستانهٔ ارسال رایگان روی مبلغ خالص کالاها (پس از تخفیف) اعمال می‌شود تا
    با مبلغی که مشتری واقعاً بابت کالا می‌پردازد هم‌خوان باشد.
    """
    base = calculate_cart_with_discount(cart_items, discount_code)
    goods_net = base['total_payable']
    threshold = Decimal(getattr(settings, 'FREE_SHIPPING_THRESHOLD', 500000))
    fee = Decimal(getattr(settings, 'FLAT_SHIPPING_FEE', 49000))

    has_items = bool(cart_items)
    is_free_shipping = (not has_items) or (goods_net >= threshold)
    shipping_cost = Decimal('0') if is_free_shipping else fee
    remaining = max(threshold - goods_net, Decimal('0')) if has_items else threshold
    percent = 100 if is_free_shipping and has_items else 0
    if has_items and threshold > 0 and not is_free_shipping:
        percent = int(max(min((goods_net / threshold) * 100, 100), 0))

    return {
        'subtotal': base['subtotal'],
        'discount_amount': base['discount_amount'],
        'discounted_product_id': base['discounted_product_id'],
        'goods_net': goods_net,
        'shipping_cost': shipping_cost,
        'total_payable': goods_net + shipping_cost,
        'free_shipping_threshold': threshold,
        'free_shipping_remaining': remaining,
        'free_shipping_percent': percent,
        'is_free_shipping': is_free_shipping,
    }


# ─────────────────────────────────────────────────────────────────────────────
# چرخه حیات سفارش (ثبت، پرداخت، لغو) — منطق دامنه، مستقل از لایه نمایش
# ─────────────────────────────────────────────────────────────────────────────

CANCELLABLE_STATUSES = ('pending', 'paid', 'processing')
# فقط این وضعیت‌ها موجودی انبار را رزرو کرده‌اند (کاهش موجودی هنگام پرداخت است)
STOCK_RESERVED_STATUSES = ('paid', 'processing')


class OrderError(Exception):
    """خطای پایه دامنه سفارش"""


class OrderNotFound(OrderError):
    """سفارش برای این کاربر وجود ندارد."""


class OrderNotPayable(OrderError):
    def __init__(self, status):
        self.status = status
        super().__init__(f'order is not payable (status={status})')


class OrderNotCancellable(OrderError):
    def __init__(self, status):
        self.status = status
        super().__init__(f'order is not cancellable (status={status})')


class InsufficientStockError(OrderError):
    def __init__(self, product_name):
        self.product_name = product_name
        super().__init__(f'insufficient stock: {product_name}')


class DiscountUnavailableError(OrderError):
    """کد تخفیف در لحظه ثبت سفارش دیگر ظرفیت یا شرایط استفاده ندارد."""


def place_order(*, user, items, totals, discount_code, address):
    """ثبت اتمیک سفارش در وضعیت ``pending``.

    * موجودی کالاها بررسی (و در PostgreSQL قفل) می‌شود؛ کاهش موجودی در زمان
      پرداخت انجام می‌شود، بنابراین سفارش پرداخت‌نشده موجودی را قفل نمی‌کند.
    * مصرف کد تخفیف (``used_count``) با قفل ردیف کد و در همان تراکنش افزایش
      می‌یابد تا دو سفارش هم‌زمان نتوانند آخرین ظرفیت کد را مصرف کنند.
    """
    from django.db.models import F
    from Products_Module.models import Product
    from .models import DiscountCode, Order, OrderItem

    with transaction.atomic():
        if discount_code is not None:
            locked_code = DiscountCode.objects.select_for_update().get(pk=discount_code.pk)
            if not locked_code.has_usage_remaining() or not locked_code.user_can_use(user):
                raise DiscountUnavailableError(locked_code.code)
            DiscountCode.objects.filter(pk=locked_code.pk).update(used_count=F('used_count') + 1)

        products = {
            product.pk: product
            for product in Product.objects.select_for_update()
            .filter(pk__in=[item['product'].pk for item in items])
            .order_by('pk')
        }
        for item in items:
            product = products.get(item['product'].pk)
            if (
                product is None
                or not product.is_active
                or not product.is_available
                or product.stock < item['quantity']
            ):
                raise InsufficientStockError(item['product'].name)

        order = Order.objects.create(
            user=user,
            full_name=address['full_name'],
            phone=address['phone'],
            email=user.email or '',
            address=address['address'],
            postal_code=address.get('postal_code', ''),
            city=address['city'],
            subtotal=totals['subtotal'],
            discount_code=discount_code,
            discount_amount=totals['discount_amount'],
            total=totals['total_payable'],
            shipping_cost=totals['shipping_cost'],
            tax=Decimal('0'),
            status='pending',
        )
        OrderItem.objects.bulk_create([
            OrderItem(
                order=order,
                product=item['product'],
                product_name=item['product'].name,
                quantity=item['quantity'],
                price=item['price'],
                total=item['total'],
            )
            for item in items
        ])
    return order


def pay_order(order_id, user):
    """پرداخت سفارش به‌صورت اتمیک و idempotent.

    خروجی ``(order, changed)`` است؛ اگر سفارش قبلاً پرداخت شده باشد
    ``changed=False`` خواهد بود و نه موجودی دوباره کم می‌شود و نه اعلان
    تکراری ارسال می‌گردد. فقط سفارش ``pending`` قابل پرداخت است.
    """
    from Products_Module.models import Product
    from .models import Order

    with transaction.atomic():
        try:
            order = (
                Order.objects.select_for_update()
                .prefetch_related('items')
                .get(pk=order_id, user=user)
            )
        except Order.DoesNotExist:
            raise OrderNotFound(order_id)

        if order.status == 'paid':
            return order, False
        if order.status != 'pending':
            raise OrderNotPayable(order.status)

        # قفل کالاها به ترتیب شناسه برای جلوگیری از deadlock بین دو پرداخت هم‌زمان
        for item in sorted(order.items.all(), key=lambda row: row.product_id or 0):
            product = (
                Product.objects.select_for_update().filter(pk=item.product_id).first()
                if item.product_id else None
            )
            if product is None:
                raise InsufficientStockError(item.product_name)
            if product.stock < item.quantity:
                raise InsufficientStockError(product.name)
            product.stock -= item.quantity
            if product.stock <= 0:
                product.is_available = False
            product.save(update_fields=['stock', 'is_available'])

        order.status = 'paid'
        order.save(update_fields=['status', 'updated_at'])
        # اعلان فقط پس از commit موفق تراکنش
        transaction.on_commit(lambda: N8nOrderService.notify_order_async(order))
    return order, True


def cancel_order(order_id, user):
    """لغو سفارش توسط کاربر.

    موجودی انبار فقط زمانی برمی‌گردد که واقعاً در پرداخت کم شده باشد؛ لغو
    سفارش ``pending`` (پرداخت‌نشده) موجودی را افزایش نمی‌دهد. سهم مصرف‌شده
    کد تخفیف هم آزاد می‌شود.
    """
    from django.db.models import F
    from Products_Module.models import Product
    from .models import DiscountCode, Order

    with transaction.atomic():
        try:
            order = Order.objects.select_for_update().get(pk=order_id, user=user)
        except Order.DoesNotExist:
            raise OrderNotFound(order_id)

        if order.status not in CANCELLABLE_STATUSES:
            raise OrderNotCancellable(order.status)

        if order.status in STOCK_RESERVED_STATUSES:
            for item in order.items.all():
                if not item.product_id:
                    continue
                Product.objects.filter(pk=item.product_id).update(
                    stock=F('stock') + item.quantity
                )
                Product.objects.filter(
                    pk=item.product_id, stock__gt=0, is_available=False
                ).update(is_available=True)

        if order.discount_code_id:
            DiscountCode.objects.filter(
                pk=order.discount_code_id, used_count__gt=0
            ).update(used_count=F('used_count') - 1)

        order.status = 'cancelled'
        order.save(update_fields=['status', 'updated_at'])
    return order


# ─────────────────────────────────────────────────────────────────────────────
# سرویس ارسال ایمیل تأیید سفارش به n8n
# ─────────────────────────────────────────────────────────────────────────────

class N8nOrderService:
    """سرویس ارسال رویداد تأیید سفارش به n8n برای ایمیل فاکتور و اعلان تلگرام"""

    @classmethod
    def _config(cls):
        """پیکربندی در زمان فراخوانی خوانده می‌شود (نه در زمان import)."""
        return {
            'order_url': getattr(settings, 'N8N_ORDER_WEBHOOK_URL', ''),
            'telegram_url': getattr(settings, 'N8N_TELEGRAM_WEBHOOK_URL', ''),
            'secret': getattr(settings, 'N8N_ORDER_WEBHOOK_SECRET', ''),
            'sender': getattr(settings, 'N8N_SENDER_EMAIL', ''),
        }

    @classmethod
    def _build_headers(cls):
        return {'Content-Type': 'application/json'}

    @classmethod
    def _send_to_n8n(cls, payload):
        config = cls._config()
        sent = post_webhook(
            config['order_url'],
            payload,
            secret=config['secret'],
            label='n8n-order',
        )
        if sent:
            logger.info(
                '[n8n] ایمیل تأیید سفارش ارسال شد: order=%s', payload.get('order_number')
            )
        return sent

    @classmethod
    def _customer_fields(cls, order):
        customer_name = order.full_name
        if not customer_name and order.user:
            customer_name = order.user.get_full_name() or order.user.username
        customer_email = order.email
        if not customer_email and order.user:
            customer_email = order.user.email
        return customer_name, customer_email

    @classmethod
    def _items_payload(cls, order):
        # order.items is prefetched by the payment view, so this stays one query
        return [
            {
                "name": item.product_name,
                "quantity": item.quantity,
                "unit_price": int(item.price),
                "total_price": int(item.total),
            }
            for item in order.items.all()
        ]

    @classmethod
    def build_order_payload(cls, order):
        customer_name, customer_email = cls._customer_fields(order)
        config = cls._config()
        return {
            "secret_token": config['secret'],
            "order_id": order.id,
            "order_number": order.order_number,
            "customer_name": customer_name or "مشتری",
            "customer_email": customer_email or "",
            "payment_status": "paid",
            "total_price": int(order.subtotal),
            "shipping_cost": int(order.shipping_cost),
            "discount": int(order.discount_amount),
            "created_at": order.created_at.isoformat(),
            "shipping_address": order.address,
            "items": cls._items_payload(order),
            "sender_email": config['sender'],
        }

    @classmethod
    def build_telegram_payload(cls, order):
        customer_name, customer_email = cls._customer_fields(order)
        return {
            "secret_token": cls._config()['secret'],
            "order_id": order.id,
            "order_number": order.order_number,
            "customer_name": customer_name or "—",
            "customer_email": customer_email or "",
            "customer_phone": order.phone or '',
            "total_price": int(order.subtotal),
            "shipping_cost": int(order.shipping_cost),
            "discount": int(order.discount_amount),
            "payment_method": "پرداخت آنلاین",
            "shipping_address": order.address,
            "items": cls._items_payload(order),
            "created_at": order.created_at.isoformat(),
            "status": "paid",
        }

    @classmethod
    def send_order_confirmation(cls, order):
        return cls._send_to_n8n(cls.build_order_payload(order))

    @classmethod
    def _send_telegram(cls, payload):
        config = cls._config()
        sent = post_webhook(
            config['telegram_url'],
            payload,
            secret=config['secret'],
            label='telegram',
        )
        if sent:
            logger.info(
                '[telegram] اعلان سفارش ارسال شد: order=%s', payload.get('order_number')
            )
        return sent

    @classmethod
    def send_telegram_notification(cls, order):
        return cls._send_telegram(cls.build_telegram_payload(order))

    @classmethod
    def notify_order_async(cls, order):
        """وبهوک‌ها را بعد از پاسخ پرداخت و در استخر ترد محدود ارسال می‌کند.

        Payloadها در همین ترد ساخته می‌شوند تا کوئری‌های دیتابیس داخل ترد
        پس‌زمینه اجرا نشوند؛ فقط فراخوانی‌های شبکه آنجا انجام می‌شوند.
        به‌جای ساخت بی‌مهار ترد برای هر سفارش، از یک ThreadPoolExecutor با
        سقف ثابت استفاده می‌شود تا زیر بار سنگین تعداد تردها کنترل‌شده بماند.
        """
        try:
            order_payload = cls.build_order_payload(order)
            telegram_payload = cls.build_telegram_payload(order)
        except Exception:
            logger.exception("[n8n] ساخت payload اعلان سفارش %s ناموفق بود", order.pk)
            return None

        def deliver():
            cls._send_to_n8n(order_payload)
            cls._send_telegram(telegram_payload)

        try:
            return _NOTIFY_EXECUTOR.submit(deliver)
        except Exception:
            logger.exception("[n8n] اجرای اعلان سفارش %s ناموفق بود", order.pk)
            return None


# استخر مشترک ارسال اعلان‌های پس از پرداخت (حداکثر ۴ ارسال هم‌زمان)
_NOTIFY_EXECUTOR = ThreadPoolExecutor(max_workers=4, thread_name_prefix='order-notify')