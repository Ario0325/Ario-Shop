# API.md — مسیرها و ویوهای Ario Shop

> مستندات کامل URL‌ها، ویوها و رفتار هر endpoint
>
> **یادداشت (آذر ۱۴۰۵):** این سند در خرداد ۱۴۰۵ نوشته شده است. موارد به‌روزتر (بر اساس `urls.py` و ویوهای فعلی):
>
> - سبد خرید برای کاربر مهمان هم فعال است (بر پایه Session) و برای کاربر واردشده با دیتابیس همگام می‌شود؛ `cart_add` و `cart_remove` نیاز به ورود ندارند و برای درخواست‌های AJAX پاسخ JSON برمی‌گردانند.
> - خروج (`/accounts/logout/`) فقط با POST انجام می‌شود.
> - بازیابی رمز عبور با کد OTP انجام می‌شود: `/accounts/forget-password/` → `/accounts/forget-password/verify/` و ارسال مجدد با `/accounts/forget-password/resend/`؛ مسیرهای `password_reset_done` و `password_reset_confirm` وجود ندارند.
> - endpointهای اضافه‌شده: `GET /shop/suggest/?q=` (پیشنهاد زنده محصول و دسته‌بندی)، `GET /cart/drawer/` و `GET /cart/state/` (به‌روزرسانی سبد بدون رفرش)، `GET/POST /accounts/verify-email/`، `POST /accounts/resend-verification/`، `GET /admin/core/dashboard-stats/` (API آمار داشبورد ادمین)، `GET /robots.txt`، `GET /sitemap.xml`، `GET /manifest.json` و `GET /sw.js`.

## Home_Module

### `GET /` — صفحه اصلی
- **ویو**: `index` (FBV)
- **نام URL**: `index`
- **کش**: 5-15 دقیقه
- **Context**: `new_products` (8 عدد)، `trending_products` (8 عدد)، `main_categories` (6 عدد)
- **تمپلیت**: `Home_Module/index.html`

---

## Products_Module (`/shop/`)

### `GET /shop/` — لیست محصولات
- **ویو**: `product_list` (FBV)
- **نام URL**: `products:list`
- **پارامترهای GET**:
  - `category` — slug دسته‌بندی
  - `brand` — لیست slug برندها (multi)
  - `size` — لیست سایزها (multi)
  - `color` — لیست کدهای رنگ (multi)
  - `min_price` / `max_price` — محدوده قیمت
  - `available` — فقط محصولات موجود
  - `sort` — مرتب‌سازی: popularity/date/price_low/price_high/rating
  - `page` — شماره صفحه (12 آیتم در هر صفحه)
- **Context**: `page_obj`, `products`, `categories`, `brands`, `selected_category`, `price_range`, `current_sort`, `total_products`, `query_string`
- **تمپلیت**: `products/product_list.html`

### `GET /shop/search/?q=...` — جستجو
- **ویو**: `search_products` (FBV)
- **نام URL**: `products:search`
- **پارامترها**: `q` (query)، `sort`، `page`
- **جستجو در**: name, description, category__name, brand__name
- **تمپلیت**: `products/product_list.html`

### `GET /shop/category/<slug>/` — محصولات دسته‌بندی
- **ویو**: `category_products` (FBV)
- **نام URL**: `products:category`
- **پارامترها**: `sort`، `page`
- **تمپلیت**: `products/product_list.html`

### `GET /shop/<slug>/` — جزئیات محصول
- **ویو**: `product_detail` (FBV)
- **نام URL**: `products:detail`
- **عملیات**: افزایش `views_count` (atomic)
- **Context**: `product`, `reviews`, `review_form`, `related_products` (8 عدد)، `product_images`، `product_colors`، `product_sizes`، `prev_product`، `next_product`
- **تمپلیت**: `products/product_detail.html`

### `POST /shop/<slug>/` — ثبت نظر
- **پارامتر POST**: `submit_review`، `name`، `email`، `rating`، `title`، `comment`
- **Rate Limit**: 5 دقیقه cooldown (cache-based)
- **نیاز به ورود**: بله
- **Redirect**: همان صفحه با `?review_submitted=1#product-review-tab`

---

## Accounts_Module (`/accounts/`)

### `GET/POST /accounts/login/` — ورود و ثبت‌نام
- **ویو**: `LoginRegisterView` (CBV - View)
- **نام URL**: `accounts:login_register`
- **تب ورود**: `login` در POST
  - فیلدها: `username` (ایمیل یا نام کاربری)، `password`، `remember_me`
  - Backend: `EmailOrUsernameBackend`
  - `cycle_key()` برای جلوگیری از Session Fixation
  - `load_cart_from_db()` برای همگام‌سازی سبد
- **تب ثبت‌نام**: `register` در POST
  - فیلدها: `email`، `password1`، `password2`، `accept_terms`
  - username = email
- **تمپلیت**: `accounts/login_register.html`

### `GET /accounts/logout/` — خروج
- **ویو**: `LogoutView` (CBV - View)
- **نام URL**: `accounts:logout`
- **عملیات**: `sync_cart_to_db()` → `logout()`
- **Redirect**: صفحه اصلی

### `GET/POST /accounts/dashboard/` — داشبورد
- **ویو**: `dashboard_view` (FBV)
- **نام URL**: `accounts:dashboard`
- **نیاز به ورود**: بله
- **فرم**: `ProfileForm` (full_name, phone, address, postal_code, city)
- **تمپلیت**: `accounts/dashboard.html`

### `GET /accounts/orders/` — لیست سفارشات
- **ویو**: `user_orders_view` (FBV)
- **نام URL**: `accounts:orders`
- **نیاز به ورود**: بله
- **تمپلیت**: `accounts/orders.html`

### `GET /accounts/orders/<order_id>/` — جزئیات سفارش
- **ویو**: `user_order_detail_view` (FBV)
- **نام URL**: `accounts:order_detail`
- **نیاز به ورود**: بله + مالکیت سفارش
- **تمپلیت**: `accounts/order_detail.html`

### `POST /accounts/orders/<order_id>/cancel/` — لغو سفارش
- **ویو**: `user_order_cancel_view` (FBV)
- **نام URL**: `accounts:order_cancel`
- **نیاز به ورود**: بله + مالکیت سفارش
- **قابل لغو**: pending, paid, processing
- **عملیات**: `status = 'cancelled'`

### `GET /accounts/comments/` — نظرات کاربر
- **ویو**: `user_comments_view` (FBV)
- **نام URL**: `accounts:comments`
- **نیاز به ورود**: بله
- **تمپلیت**: `accounts/comments.html`

### `GET/POST /accounts/forget-password/` — بازیابی رمز
- **ویو**: `ForgetPasswordView` (PasswordResetView)
- **نام URL**: `accounts:forget_password`
- **تمپلیت**: `accounts/forget_password.html`

### `GET /accounts/forget-password/done/` — تأیید ارسال ایمیل
- **ویو**: `ForgetPasswordDoneView`
- **نام URL**: `accounts:password_reset_done`

### `GET/POST /accounts/reset/<uidb64>/<token>/` — تعیین رمز جدید
- **ویو**: `ForgetPasswordConfirmView`
- **نام URL**: `accounts:password_reset_confirm`

### `GET /accounts/reset/done/` — اتمام بازیابی
- **ویو**: `ForgetPasswordCompleteView`
- **نام URL**: `accounts:password_reset_complete`

---

## Cart_Module (`/cart/`)

### `GET /cart/` — صفحه سبد خرید
- **ویو**: `cart_detail` (FBV)
- **نام URL**: `cart:detail`
- **Decorator**: `@never_cache`
- **رفتار**: اگر سبد خالی باشد → redirect به `cart:empty`
- **Context**: `cart_items`، `cart_total`، `shipping_cost`، `discount_code`، `discount_amount`، `discounted_product_id`، `total_payable`
- **تمپلیت**: `cart/cart.html`

### `GET /cart/empty/` — سبد خالی
- **ویو**: `cart_empty` (FBV)
- **نام URL**: `cart:empty`
- **تمپلیت**: `cart/cart_empty.html`

### `POST /cart/add/<product_id>/` — افزودن به سبد
- **ویو**: `cart_add` (FBV)
- **نام URL**: `cart:add`
- **نیاز به ورود**: بله
- **پارامتر POST**: `quantity` (پیش‌فرض: 1)، `next` (URL بازگشت)
- **بررسی**: موجودی انبار
- **عملیات**: به‌روزرسانی سشن → `sync_cart_to_db()` → پاک کردن کش سبد
- **Redirect**: `next` یا `cart:detail`

### `POST /cart/remove/<product_id>/` — حذف از سبد
- **ویو**: `cart_remove` (FBV)
- **نام URL**: `cart:remove`
- **نیاز به ورود**: بله
- **پارامتر POST**: `next`
- **عملیات**: حذف از سشن → `sync_cart_to_db()` → پاک کردن کش سبد

### `POST /cart/update/` — به‌روزرسانی سبد
- **ویو**: `cart_update` (FBV)
- **نام URL**: `cart:update`
- **نیاز به ورود**: بله
- **پارامتر POST**: `qty_{product_id}` (برای هر آیتم)
- **رفتار**: qty < 1 → حذف آیتم

### `POST /cart/discount/apply/` — اعمال کد تخفیف
- **ویو**: `discount_apply` (FBV)
- **نام URL**: `cart:discount_apply`
- **Rate Limit**: 10/min per user
- **نیاز به ورود**: بله
- **پارامتر POST**: `code`
- **اعتبارسنجی**: فعال بودن، تاریخ، سقف استفاده، حداقل مبلغ، وجود محصول (scope=product)

### `POST /cart/discount/remove/` — حذف کد تخفیف
- **ویو**: `discount_remove` (FBV)
- **نام URL**: `cart:discount_remove`

### `GET/POST /cart/checkout/` — ثبت سفارش
- **ویو**: `checkout_view` (FBV)
- **نام URL**: `cart:checkout`
- **Rate Limit**: 5/min per user
- **نیاز به ورود**: بله
- **پیش‌نیاز**: پروفایل تکمیل (name, phone, address)
- **عملیات**:
  1. اعتبارسنجی مجدد کد تخفیف
  2. ایجاد `Order` + `OrderItem`ها
  3. افزایش `used_count` کد تخفیف
  4. خالی کردن سبد و کد تخفیف
  5. `sync_cart_to_db()`
- **Redirect**: `cart:payment`

### `GET/POST /cart/payment/<order_id>/` — پرداخت
- **ویو**: `payment_view` (FBV)
- **نام URL**: `cart:payment`
- **Rate Limit**: 10/min per user
- **نیاز به ورود**: بله + مالکیت سفارش
- **Decorator**: `@never_cache`
- **POST** (شبیه‌سازی پرداخت):
  1. `transaction.atomic()`: کاهش موجودی انبار
  2. `order.status = 'paid'`
  3. Redirect به فاکتور
- **تمپلیت**: `cart/payment.html`

### `GET /cart/invoice/<order_id>/` — فاکتور
- **ویو**: `invoice_view` (FBV)
- **نام URL**: `cart:invoice`
- **نیاز به ورود**: بله + مالکیت سفارش
- **تمپلیت**: `cart/invoice.html`

### `GET /cart/api/new-orders/` — API سفارشات جدید
- **ویو**: `api_new_orders` (FBV)
- **نام URL**: `cart:api_new_orders`
- **نیاز به ورود**: بله (staff only)
- **پارامتر GET**: `since` (timestamp)، `limit` (max 50)
- **خروجی JSON**: `orders`، `total_count`، `last_check`، `server_time`، `server_time_persian`

---

## Contact_Module (`/Contact_us/`)

### `GET/POST /Contact_us/` — فرم تماس
- **ویو**: `contact_view` (FBV)
- **نام URL**: `contact`
- **Rate Limit**: 5/min (IP) + 10/day (email)
- **فرم**: `ContactForm` (name, email, phone, subject, message)
- **Context**: `form`، `contact_info`
- **تمپلیت**: `Contact_Module/Contact.html`

---

## AboutUs_Module (`/About_us/`)

### `GET /About_us/` — صفحه درباره ما
- **ویو**: `about_view` (FBV)
- **نام URL**: `about`
- **Context**: `about_page`، `brands`، `team_members`، `testimonials`
- **تمپلیت**: `AboutUs_Module/about.html`

---

## Django Admin (`/admin/`)

### پنل مدیریت
- **سفارشی‌سازی**: ویجت‌های تاریخ شمسی، inline‌ها، fieldsets
- **API نوتیفیکیشن**: `/admin/` → JavaScript فراخوانی `/cart/api/new-orders/`
- **تمپلیت‌های سفارشی**: `templates/admin/base_site.html`، `index.html`، `login.html`
