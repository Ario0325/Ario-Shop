# راهنمای مشارکت (Contributing)

از اینکه می‌خواهید به بهبود آریو شاپ کمک کنید سپاسگزاریم. این راهنما کوتاه و عملی است تا تغییرات شما سریع‌تر بررسی و پذیرفته شوند.

## پیش‌نیازها

- Python 3.13 و Git
- (اختیاری، فقط برای تغییر CSS/JS) Node.js و Playwright برای اجرای `python tools/build_assets.py`

## راه‌اندازی محیط توسعه

```bash
git clone https://github.com/Ario0325/Ario-Shop.git Ario
cd Ario
python -m venv .venv
source .venv/Scripts/activate        # Windows / Git Bash
pip install -r requirements.txt
cp env.example .env
# در .env برای توسعهٔ لوکال: DEBUG=True و DB_ENGINE=sqlite3
python manage.py migrate
python manage.py runserver
```

جزئیات بیشتر در [`README.md`](README.md) آمده است.

## قواعد کدنویسی

- قواعد پروژه در [`docs/CONVENTIONS.md`](docs/CONVENTIONS.md) آمده است: نام‌گذاری، ساختار ماژول‌ها، کش، امنیت و RTL.
- هر ماژول جدید باید به‌صورت `<Domain>_Module` نام‌گذاری شود (مثلاً `Blog_Module`) و ساختار استاندارد ماژول‌ها را دنبال کند.
- کامنت‌ها، `verbose_name`ها و پیام‌های کاربر فارسی هستند؛ نام متغیرها، توابع و کلاس‌ها انگلیسی.
- قالب‌های هر ماژول در `<Domain>_Module/templates/<app_name>/` و کد مشترک در `Core_Module/` قرار می‌گیرد.

## سبک Commit و شاخه‌ها

از [Conventional Commits](https://www.conventionalcommits.org/) استفاده کنید:

```
<type>(<scope>): <توضیح کوتاه>
```

انواع رایج: `feat`، `fix`، `docs`، `refactor`، `perf`، `test`، `chore`، `ci`، `build`.

- شاخه‌ها از `main` ساخته شوند و نام توصیفی داشته باشند: `feat/product-compare`، `fix/cart-total-rounding`، `docs/contributing-guide`.
- هر Pull Request بهتر است یک هدف مشخص داشته باشد و تغییرات نامرتبط را با هم ترکیب نکند.
- پیام‌های Commit و توضیحات PR می‌توانند فارسی یا انگلیسی باشند؛ فقط یکدست و روشن باشند.

## تست و بررسی پیش از ارسال

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --parallel=1
ruff check .
```

- تست‌های جدید برای قابلیت‌ها یا رفع اشکال‌ها اضافه کنید (محل قرارگیری: `<Module>/tests/test_*.py`).
- در صورت تغییر مدل‌ها، مهاجرت را با `python manage.py makemigrations` بسازید و commit کنید.
- اگر مدل‌ها، مسیرها یا پیکربندی تغییر کرده، مستندات `docs/` (مثلاً `MODELS.md`، `API.md`، `ARCHITECTURE.md`) را به‌روز کنید.

## تغییر در CSS/JS (پایپ‌لاین دارایی‌ها)

فایل‌های منبع CSS/JS در `static/assets/css/ar-*.css` و `static/assets/js/ar*.js` قرار دارند و خروجی‌های build (باندل مینیفای، JS مینیفای و CSS بحرانی) در مخزن commit می‌شوند. اگر منابع را تغییر دادید:

```bash
python tools/build_assets.py
```

سپس:

- نسخهٔ دارایی‌ها را در قالب‌ها (`?v=YYYY-MM-DDx`) به‌روز کنید.
- مقدار `CACHE_NAME` را در `static/sw.js` افزایش دهید.
- تست `Core_Module/tests/test_assets.py` نباید کهنگی خروجی‌ها را گزارش کند.

جزئیات کامل در [`docs/frontend-structure.md`](docs/frontend-structure.md) آمده است.

## گزارش اشکال و درخواست قابلیت

- برای گزارش اشکال یا پیشنهاد قابلیت از قالب‌های Issue در GitHub استفاده کنید.
- **آسیب‌پذیری‌های امنیتی را هرگز در Issue عمومی ثبت نکنید**؛ طبق [`SECURITY.md`](SECURITY.md) به‌صورت خصوصی گزارش دهید.

## رفتار حرفه‌ای

همهٔ مشارکت‌کنندگان باید [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) را رعایت کنند.

## مجوز

با ارسال مشارکت، موافقت می‌کنید که مشارکت شما تحت مجوز [`LICENSE`](LICENSE) (MIT) منتشر شود.
