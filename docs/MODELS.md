# MODELS.md — مدل‌های داده Ario Shop

> مستندات کامل مدل‌های دیتابیس

## Products_Module

### Category — دسته‌بندی محصولات
| فیلد | نوع | توضیح |
|---|---|---|
| `name` | CharField(200) | نام دسته‌بندی |
| `slug` | SlugField(200, unique) | نامک (URL-safe) |
| `image` | ImageField | تصویر دسته‌بندی |
| `parent` | FK(self) | دسته والد (برای زیردسته‌ها) |
| `is_active` | BooleanField | فعال/غیرفعال |
| `created_at` | DateTimeField(auto) | تاریخ ایجاد |
| `updated_at` | DateTimeField(auto) | تاریخ به‌روزرسانی |

**روابط**: `children` (reverse از parent)، `products` (از Product)

---

### Brand — برند محصولات
| فیلد | نوع | توضیح |
|---|---|---|
| `name` | CharField(200) | نام برند |
| `slug` | SlugField(200, unique) | نامک |
| `logo` | ImageField | لوگوی برند |
| `is_active` | BooleanField | فعال/غیرفعال |
| `created_at` | DateTimeField(auto) | تاریخ ایجاد |

**روابط**: `products` (از Product)

---

### Product — محصول
| فیلد | نوع | توضیح |
|---|---|---|
| `name` | CharField(300) | نام محصول |
| `slug` | SlugField(300, unique) | نامک |
| `category` | FK(Category) | دسته‌بندی |
| `brand` | FK(Brand, nullable) | برند |
| `description` | TextField | توضیحات کوتاه |
| `full_description` | TextField | توضیحات کامل |
| `additional_info` | TextField | اطلاعات بیشتر |
| `shipping_info` | TextField | اطلاعات ارسال |
| `price` | DecimalField(12,0) | قیمت (تومان) |
| `old_price` | DecimalField(12,0, nullable) | قیمت قبلی (برای تخفیف) |
| `stock` | IntegerField | موجودی انبار |
| `is_available` | BooleanField | موجود است |
| `is_active` | BooleanField | فعال |
| `label` | CharField(10) | برچسب: new/sale/hot/top/out |
| `views_count` | IntegerField | تعداد بازدید |
| `created_at` | DateTimeField(auto) | تاریخ ایجاد |
| `updated_at` | DateTimeField(auto) | تاریخ به‌روزرسانی |

**Properties**: `discount_percentage`، `average_rating`، `get_rating_percentage()`
**روابط**: `images`، `colors`، `sizes`، `reviews`، `order_items`، `cart_items`، `discount_codes`

---

### ProductImage — تصویر محصول
| فیلد | نوع | توضیح |
|---|---|---|
| `product` | FK(Product) | محصول مرتبط |
| `image` | ImageField | فایل تصویر |
| `alt_text` | CharField(200) | متن جایگزین |
| `is_main` | BooleanField | تصویر اصلی |
| `order` | IntegerField | ترتیب نمایش |
| `created_at` | DateTimeField(auto) | تاریخ ایجاد |

---

### ProductColor — رنگ محصول
| فیلد | نوع | توضیح |
|---|---|---|
| `product` | FK(Product) | محصول مرتبط |
| `name` | CharField(50) | نام رنگ |
| `code` | CharField(7) | کد رنگ (#RRGGBB) |
| `is_available` | BooleanField | موجود است |

---

### ProductSize — سایز محصول
| فیلد | نوع | توضیح |
|---|---|---|
| `product` | FK(Product) | محصول مرتبط |
| `size` | CharField(10) | سایز: xs/s/m/l/xl/xxl |
| `is_available` | BooleanField | موجود است |

**Unique Constraint**: (`product`, `size`)

---

### ProductReview — نظر محصول
| فیلد | نوع | توضیح |
|---|---|---|
| `product` | FK(Product) | محصول مرتبط |
| `user` | FK(User, nullable) | کاربر ثبت‌کننده |
| `name` | CharField(200) | نام نظردهنده |
| `email` | EmailField | ایمیل نظردهنده |
| `rating` | IntegerField(1-5) | امتیاز |
| `title` | CharField(200) | عنوان نظر |
| `comment` | TextField | متن نظر |
| `is_approved` | BooleanField | تایید شده |
| `created_at` | DateTimeField(auto) | تاریخ ایجاد |

---

## Accounts_Module

### UserProfile — پروفایل کاربر
| فیلد | نوع | توضیح |
|---|---|---|
| `user` | OneToOneField(User) | کاربر مرتبط |
| `full_name` | CharField(200) | نام و نام خانوادگی |
| `phone` | CharField(20) | شماره تماس |
| `address` | TextField | آدرس |
| `postal_code` | CharField(20) | کد پستی |
| `city` | CharField(100) | شهر |
| `created_at` | DateTimeField(auto) | تاریخ ایجاد |
| `updated_at` | DateTimeField(auto) | تاریخ به‌روزرسانی |

**روش**: `get_display_name()` — نام نمایشی کاربر

---

## Cart_Module

### DiscountCode — کد تخفیف
| فیلد | نوع | توضیح |
|---|---|---|
| `code` | CharField(50, unique) | کد تخفیف (uppercase) |
| `title` | CharField(200) | عنوان |
| `description` | TextField | توضیحات |
| `discount_type` | CharField(20) | نوع: percent/fixed |
| `scope` | CharField(20) | محدوده: cart/product |
| `product` | FK(Product, nullable) | محصول مرتبط (scope=product) |
| `value` | DecimalField(12,0) | مقدار تخفیف |
| `max_discount_amount` | DecimalField(12,0, nullable) | سقف تخفیف درصدی |
| `min_order_amount` | DecimalField(12,0) | حداقل مبلغ سفارش |
| `starts_at` | DateTimeField(nullable) | تاریخ شروع |
| `ends_at` | DateTimeField(nullable) | تاریخ انقضا |
| `usage_limit_total` | PositiveIntegerField(nullable) | سقف کل استفاده |
| `usage_limit_per_user` | PositiveIntegerField(nullable) | سقف استفاده هر کاربر |
| `used_count` | PositiveIntegerField | تعداد دفعات استفاده |
| `is_active` | BooleanField | فعال |
| `created_at` | DateTimeField(auto) | تاریخ ایجاد |
| `updated_at` | DateTimeField(auto) | تاریخ به‌روزرسانی |

**روش‌ها**: `is_valid_now()`، `has_usage_remaining()`، `user_can_use(user)`، `calculate_discount(base_amount)`، `get_discount_for_cart(cart_items)`

---

### Order — سفارش
| فیلد | نوع | توضیح |
|---|---|---|
| `user` | FK(User, nullable) | کاربر |
| `order_number` | CharField(50, unique) | شماره سفارش (ORD-YYYYMMDD-XXXXXXXX) |
| `status` | CharField(20) | وضعیت: pending/paid/processing/shipped/delivered/cancelled |
| `full_name` | CharField(200) | نام مشتری |
| `phone` | CharField(20) | شماره تماس |
| `email` | EmailField | ایمیل |
| `address` | TextField | آدرس |
| `postal_code` | CharField(20) | کد پستی |
| `city` | CharField(100) | شهر |
| `subtotal` | DecimalField(14,0) | جمع قبل از تخفیف |
| `discount_code` | FK(DiscountCode, nullable) | کد تخفیف |
| `discount_amount` | DecimalField(14,0) | مبلغ تخفیف |
| `total` | DecimalField(14,0) | مبلغ نهایی |
| `shipping_cost` | DecimalField(12,0) | هزینه ارسال |
| `tax` | DecimalField(12,0) | مالیات |
| `created_at` | DateTimeField(default=now) | تاریخ ثبت |
| `updated_at` | DateTimeField(auto) | تاریخ به‌روزرسانی |

**روابط**: `items` (از OrderItem)

---

### OrderItem — آیتم سفارش
| فیلد | نوع | توضیح |
|---|---|---|
| `order` | FK(Order) | سفارش مرتبط |
| `product` | FK(Product, nullable) | محصول |
| `product_name` | CharField(300) | نام محصول (snapshot) |
| `quantity` | PositiveIntegerField | تعداد |
| `price` | DecimalField(12,0) | قیمت واحد (snapshot) |
| `total` | DecimalField(14,0) | مجموع (= price × quantity) |

---

### CartItem — آیتم سبد خرید (دیتابیس)
| فیلد | نوع | توضیح |
|---|---|---|
| `user` | FK(User) | کاربر |
| `product` | FK(Product) | محصول |
| `quantity` | PositiveIntegerField | تعداد |
| `created_at` | DateTimeField(auto) | تاریخ ایجاد |
| `updated_at` | DateTimeField(auto) | تاریخ به‌روزرسانی |

**Unique Constraint**: (`user`, `product`)

---

## Menu_Module

### MenuItem — آیتم منو
| فیلد | نوع | توضیح |
|---|---|---|
| `title` | CharField(100) | عنوان |
| `url` | CharField(255, nullable) | آدرس |
| `parent` | FK(self, nullable) | منوی والد |
| `order` | IntegerField | ترتیب نمایش (0-1000) |
| `is_active` | BooleanField | فعال |
| `menu_type` | CharField(20) | نوع: main/footer |
| `created_at` | DateTimeField(auto) | تاریخ ایجاد |
| `updated_at` | DateTimeField(auto) | تاریخ به‌روزرسانی |

**Properties**: `resolved_url`، `has_children`
**روش**: `get_children()` — فرزندان فعال

---

## Contact_Module

### ContactMessage — پیام تماس
| فیلد | نوع | توضیح |
|---|---|---|
| `name` | CharField(100) | نام |
| `email` | EmailField | ایمیل |
| `phone` | CharField(15, nullable) | شماره موبایل |
| `subject` | CharField(200, nullable) | موضوع |
| `message` | TextField | پیام |
| `is_read` | BooleanField | خوانده شده |
| `created_at` | DateTimeField(auto) | تاریخ ارسال |

---

### ContactInfo — اطلاعات تماس
| فیلد | نوع | توضیح |
|---|---|---|
| `office_address` | TextField | آدرس دفتر |
| `email` | EmailField | ایمیل |
| `phone1` | CharField(15) | تلفن اول |
| `phone2` | CharField(15, nullable) | تلفن دوم |
| `map_embed` | TextField | کد iframe نقشه |
| `facebook_url` | URLField(nullable) | لینک فیسبوک |
| `twitter_url` | URLField(nullable) | لینک توییتر |
| `instagram_url` | URLField(nullable) | لینک اینستاگرام |
| `youtube_url` | URLField(nullable) | لینک یوتیوب |
| `pinterest_url` | URLField(nullable) | لینک پینترست |
| `is_active` | BooleanField | فعال |

**نکته**: فقط یک رکورد فعال مجاز است (در save بررسی می‌شود)

---

## AboutUs_Module

### AboutPage — صفحه درباره ما (Singleton)
| فیلد | نوع | توضیح |
|---|---|---|
| `vision_title` | CharField(100) | عنوان بخش دید ما |
| `vision_description` | TextField | متن بخش دید ما |
| `mission_title` | CharField(100) | عنوان بخش ماموریت ما |
| `mission_description` | TextField | متن بخش ماموریت ما |
| `who_we_are_title` | CharField(100) | عنوان بخش ما که هستیم |
| `who_we_are_subtitle` | TextField | زیرعنوان |
| `who_we_are_description` | TextField | متن اصلی |
| `who_we_are_image_front` | ImageField | تصویر جلو |
| `who_we_are_image_back` | ImageField | تصویر پشت |
| `brands_title` | CharField(100) | عنوان بخش برندها |
| `brands_description` | TextField | متن بخش برندها |
| `team_title` | CharField(100) | عنوان بخش تیم |
| `testimonials_title` | CharField(100) | عنوان بخش نظرات |

**نکته**: Singleton — `self.pk = 1` در `save()`

---

### Brand (AboutUs) — برند همکار
| فیلد | نوع | توضیح |
|---|---|---|
| `name` | CharField(100) | نام برند |
| `logo` | ImageField | لوگو |
| `website` | URLField | آدرس سایت |
| `order` | PositiveIntegerField | ترتیب نمایش |
| `is_active` | BooleanField | فعال |

---

### TeamMember — عضو تیم
| فیلد | نوع | توضیح |
|---|---|---|
| `name` | CharField(100) | نام |
| `position` | CharField(100) | سمت |
| `photo` | ImageField | عکس |
| `bio` | TextField | بیوگرافی |
| `facebook_url` | URLField | فیسبوک |
| `twitter_url` | URLField | توییتر |
| `instagram_url` | URLField | اینستاگرام |
| `order` | PositiveIntegerField | ترتیب نمایش |
| `is_active` | BooleanField | فعال |

---

### Testimonial — نظر مشتری
| فیلد | نوع | توضیح |
|---|---|---|
| `customer_name` | CharField(100) | نام مشتری |
| `customer_role` | CharField(100) | نقش مشتری |
| `photo` | ImageField(nullable) | عکس |
| `review` | TextField | متن نظر |
| `order` | PositiveIntegerField | ترتیب نمایش |
| `is_active` | BooleanField | فعال |
| `created_at` | DateTimeField(auto) | تاریخ ثبت |
