from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from Accounts_Module.models import UserProfile
from Cart_Module.models import DiscountCode, Order, OrderItem
from Cart_Module.services import (
    CART_SESSION_KEY,
    DISCOUNT_SESSION_KEY,
    DiscountUnavailableError,
    N8nOrderService,
    build_cart_totals,
    place_order,
)
from Products_Module.models import Category, Product

User = get_user_model()


class OrderLifecycleTestBase(TestCase):
    def setUp(self):
        # محدودیت نرخ بر اساس شناسه کاربر در کش است و بین تست‌ها باقی می‌ماند
        cache.clear()
        self.user = User.objects.create_user(
            username='buyer@example.com',
            email='buyer@example.com',
            password='StrongPass123!',
        )
        UserProfile.objects.update_or_create(
            user=self.user,
            defaults={
                'full_name': 'Test Buyer',
                'phone': '09120000000',
                'address': 'Tehran, Test St',
                'postal_code': '1111111111',
                'city': 'Tehran',
            },
        )
        self.category = Category.objects.create(name='Cat', slug='cat')
        self.product = Product.objects.create(
            name='Lifecycle Product',
            slug='lifecycle-product',
            category=self.category,
            description='Test product',
            price=Decimal('100000'),
            stock=5,
            is_available=True,
            is_active=True,
        )
        self.client.force_login(self.user)

    def _make_order(self, quantity=2, status='pending', discount=None, discount_amount=Decimal('0')):
        order = Order.objects.create(
            user=self.user,
            full_name='Test Buyer',
            phone='09120000000',
            email='buyer@example.com',
            address='Tehran, Test St',
            postal_code='1111111111',
            city='Tehran',
            subtotal=Decimal('100000') * quantity,
            discount_code=discount,
            discount_amount=discount_amount,
            shipping_cost=Decimal('49000'),
            total=Decimal('100000') * quantity - discount_amount + Decimal('49000'),
            tax=Decimal('0'),
            status=status,
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            quantity=quantity,
            price=Decimal('100000'),
            total=Decimal('100000') * quantity,
        )
        return order

    def _address(self):
        return {
            'full_name': 'Test Buyer',
            'phone': '09120000000',
            'city': 'Tehran',
            'address': 'Tehran, Test St',
            'postal_code': '1111111111',
        }


class PaymentIdempotencyTests(OrderLifecycleTestBase):
    def test_second_payment_post_does_not_deduct_stock_or_notify_again(self):
        order = self._make_order(quantity=2)
        payment_url = reverse('cart:payment', args=[order.id])

        with patch.object(N8nOrderService, 'notify_order_async') as notify, \
                self.captureOnCommitCallbacks(execute=True):
            first = self.client.post(payment_url)
            second = self.client.post(payment_url)

        self.assertRedirects(first, reverse('cart:invoice', args=[order.id]))
        self.assertRedirects(second, reverse('cart:invoice', args=[order.id]))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)
        order.refresh_from_db()
        self.assertEqual(order.status, 'paid')
        notify.assert_called_once()

    def test_cancelled_order_cannot_be_paid(self):
        order = self._make_order(quantity=2, status='cancelled')

        response = self.client.post(reverse('cart:payment', args=[order.id]))

        self.assertRedirects(response, reverse('accounts:order_detail', args=[order.id]))
        order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(order.status, 'cancelled')
        self.assertEqual(self.product.stock, 5)

    def test_payment_with_insufficient_stock_rolls_back_everything(self):
        order = self._make_order(quantity=4)
        self.product.stock = 2
        self.product.save(update_fields=['stock'])

        with patch.object(N8nOrderService, 'notify_order_async') as notify:
            response = self.client.post(reverse('cart:payment', args=[order.id]))

        self.assertRedirects(response, reverse('cart:payment', args=[order.id]))
        order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(order.status, 'pending')
        self.assertEqual(self.product.stock, 2)
        notify.assert_not_called()

    def test_payment_marks_out_of_stock_product_unavailable(self):
        order = self._make_order(quantity=5)

        with patch.object(N8nOrderService, 'notify_order_async'), \
                self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse('cart:payment', args=[order.id]))

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 0)
        self.assertFalse(self.product.is_available)


class OrderCancelTests(OrderLifecycleTestBase):
    def test_cancel_pending_order_does_not_inflate_stock(self):
        order = self._make_order(quantity=3, status='pending')

        response = self.client.post(reverse('accounts:order_cancel', args=[order.id]))

        self.assertRedirects(response, reverse('accounts:orders'))
        order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(order.status, 'cancelled')
        self.assertEqual(self.product.stock, 5)

    def test_cancel_paid_order_restocks_and_releases_discount(self):
        discount = DiscountCode.objects.create(
            code='CANCEL10', title='Cancel 10',
            discount_type=DiscountCode.TYPE_PERCENT, value=Decimal('10'),
            used_count=1,
        )
        order = self._make_order(quantity=2, status='paid', discount=discount, discount_amount=Decimal('20000'))
        self.product.stock = 3
        self.product.save(update_fields=['stock'])

        response = self.client.post(reverse('accounts:order_cancel', args=[order.id]))

        self.assertRedirects(response, reverse('accounts:orders'))
        order.refresh_from_db()
        self.product.refresh_from_db()
        discount.refresh_from_db()
        self.assertEqual(order.status, 'cancelled')
        self.assertEqual(self.product.stock, 5)
        self.assertEqual(discount.used_count, 0)

        # لغو دوباره نباید موجودی را دوباره افزایش دهد
        second = self.client.post(reverse('accounts:order_cancel', args=[order.id]))
        self.assertRedirects(second, reverse('accounts:order_detail', args=[order.id]))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)

    def test_cancel_processing_order_restores_availability(self):
        order = self._make_order(quantity=5, status='processing')
        self.product.stock = 0
        self.product.is_available = False
        self.product.save(update_fields=['stock', 'is_available'])

        self.client.post(reverse('accounts:order_cancel', args=[order.id]))

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)
        self.assertTrue(self.product.is_available)

    def test_cancelled_order_no_longer_counts_towards_per_user_discount_limit(self):
        discount = DiscountCode.objects.create(
            code='ONCE', title='Once', discount_type=DiscountCode.TYPE_FIXED,
            value=Decimal('5000'), usage_limit_per_user=1,
        )
        self._make_order(quantity=1, status='cancelled', discount=discount)
        self.assertTrue(discount.user_can_use(self.user))

        self._make_order(quantity=1, status='pending', discount=discount)
        self.assertFalse(discount.user_can_use(self.user))


class CheckoutAtomicityTests(OrderLifecycleTestBase):
    def _set_cart(self, items, discount=None):
        session = self.client.session
        session[CART_SESSION_KEY] = {str(pid): qty for pid, qty in items.items()}
        if discount:
            session[DISCOUNT_SESSION_KEY] = discount
        session.save()

    def test_checkout_creates_order_and_items_atomically(self):
        self._set_cart({self.product.id: 2})

        response = self.client.post(reverse('cart:checkout'), self._address())

        order = Order.objects.get()
        self.assertRedirects(response, reverse('cart:payment', args=[order.id]))
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.items.first().total, Decimal('200000'))
        self.assertEqual(order.total, Decimal('249000'))

    def test_checkout_rejects_when_stock_vanished(self):
        self._set_cart({self.product.id: 2})
        self.product.stock = 1
        self.product.save(update_fields=['stock'])

        response = self.client.post(reverse('cart:checkout'), self._address())

        self.assertRedirects(response, reverse('cart:detail'))
        self.assertEqual(Order.objects.count(), 0)

    def test_place_order_refuses_exhausted_discount_atomically(self):
        discount = DiscountCode.objects.create(
            code='LASTONE', title='Last one', discount_type=DiscountCode.TYPE_FIXED,
            value=Decimal('10000'), usage_limit_total=1, used_count=1,
        )
        items = [{
            'product': self.product,
            'quantity': 1,
            'price': self.product.price,
            'total': self.product.price,
        }]
        totals = build_cart_totals(items, discount)

        with self.assertRaises(DiscountUnavailableError):
            place_order(
                user=self.user, items=items, totals=totals,
                discount_code=discount, address=self._address(),
            )

        self.assertEqual(Order.objects.count(), 0)
        discount.refresh_from_db()
        self.assertEqual(discount.used_count, 1)


class WebhookConfigTests(OrderLifecycleTestBase):
    @override_settings(
        N8N_ORDER_WEBHOOK_URL='https://hooks.example.test/order',
        N8N_TELEGRAM_WEBHOOK_URL='https://hooks.example.test/telegram',
        N8N_ORDER_WEBHOOK_SECRET='order-secret',
        N8N_SENDER_EMAIL='sender@example.test',
    )
    def test_order_service_reads_settings_at_call_time(self):
        order = self._make_order(quantity=1)
        payload = N8nOrderService.build_order_payload(order)
        self.assertEqual(payload['secret_token'], 'order-secret')
        self.assertEqual(payload['sender_email'], 'sender@example.test')

        with patch('Core_Module.webhooks.requests.post') as post:
            post.return_value.status_code = 200
            post.return_value.raise_for_status.return_value = None
            self.assertTrue(N8nOrderService._send_to_n8n(payload))

        post.assert_called_once()
        args, kwargs = post.call_args
        self.assertEqual(args[0], 'https://hooks.example.test/order')
        self.assertEqual(kwargs['headers']['X-Webhook-Secret'], 'order-secret')

    @override_settings(N8N_WEBHOOK_URL='https://hooks.example.test/auth',
                       N8N_WEBHOOK_SECRET='auth-secret', N8N_SENDER_EMAIL='a@example.test')
    def test_auth_service_reads_settings_at_call_time(self):
        from Accounts_Module.services import N8nAuthService

        with patch('Core_Module.webhooks.requests.post') as post:
            post.return_value.status_code = 200
            post.return_value.raise_for_status.return_value = None
            self.assertTrue(N8nAuthService.send_verification_email('u@example.test', 'u', '123456'))

        args, kwargs = post.call_args
        self.assertEqual(args[0], 'https://hooks.example.test/auth')
        self.assertEqual(kwargs['json']['secret_token'], 'auth-secret')
        self.assertEqual(kwargs['json']['sender_email'], 'a@example.test')

    def test_webhook_without_url_is_skipped(self):
        with override_settings(N8N_WEBHOOK_URL=''), \
                patch('Core_Module.webhooks.requests.post') as post:
            from Accounts_Module.services import N8nAuthService
            self.assertFalse(N8nAuthService.send_verification_email('u@example.test', 'u', '1'))
        post.assert_not_called()


class AdminOrdersApiTests(OrderLifecycleTestBase):
    def test_negative_limit_is_clamped(self):
        staff = User.objects.create_user(
            username='staff@example.com', email='staff@example.com',
            password='StrongPass123!', is_staff=True,
        )
        self._make_order(quantity=1, status='paid')
        self.client.force_login(staff)

        response = self.client.get(reverse('cart:api_new_orders'), {'limit': '-5'})

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertEqual(len(data['orders']), 1)
