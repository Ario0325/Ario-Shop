# فهرست مستندات آریو شاپ

راهنمای اصلی پروژه و شروع سریع در [`README.md`](../README.md) قرار دارد. این فهرست همه مستندات موجود در `docs/` و مستندات مرتبط خارج از آن را معرفی می‌کند.

## مستندات فنی

| سند | توضیح | وضعیت |
|---|---|---|
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | معماری ماژول‌ها، لایه‌ها، جریان داده (سبد، تخفیف، احراز هویت)، کش، امنیت و تگ‌های سفارشی | پایه (خرداد ۱۴۰۵) — تغییرات جدیدتر در یادداشت بالای سند |
| [`API.md`](API.md) | مسیرها، ویوها، پارامترها و رفتار هر endpoint | پایه (خرداد ۱۴۰۵) — endpointهای جدیدتر در یادداشت بالای سند |
| [`MODELS.md`](MODELS.md) | مدل‌های داده، فیلدها، روابط و متدها | پایه |
| [`CONVENTIONS.md`](CONVENTIONS.md) | قوانین کدنویسی، نام‌گذاری، ساختار ماژول، کش و امنیت | پایه |
| [`frontend-structure.md`](frontend-structure.md) | ساختار قالب‌ها، فایل‌های استاتیک، JS و CSS | به‌روز |
| [`ROADMAP.md`](ROADMAP.md) | نقشه راه توسعه فازهای بعدی | تاریخی — یادداشت به‌روزرسانی در بالای سند |
| [`AGENTS.md`](AGENTS.md) | راهنمای دستیارهای هوش مصنوعی برای کار روی پروژه | پایه — برخی جزئیات نسخه/مسیر اصلاح شده |
| [`SETUP_AND_TESTING_GUIDE.txt`](SETUP_AND_TESTING_GUIDE.txt) | راهنمای گام‌به‌گام راه‌اندازی n8n، ایمپورت ورک‌فلو و تست احراز هویت ایمیلی | تاریخی — برای استقرار فعلی از `GO-LIVE.md` استفاده کنید |
| [`n8n_django_auth_guide.md`](n8n_django_auth_guide.md) | راهنمای جامع پیاده‌سازی احراز هویت ایمیلی با n8n و Django | تاریخی — بخشی از آن معماری اولیه API را توصیف می‌کند |

## استقرار و n8n

| سند | توضیح |
|---|---|
| [`deployment/README.md`](deployment/README.md) | یادداشت کوتاه استقرار و لینک‌ها به فایل‌های deploy |
| [`../n8n/proxy-setup/GO-LIVE.md`](../n8n/proxy-setup/GO-LIVE.md) | راهنمای به‌روز go-live: دامنه PythonAnywhere، Cloudflare Worker، n8n و ربات تلگرام |
| [`../n8n/proxy-setup/worker.js`](../n8n/proxy-setup/worker.js) | سورس Cloudflare Worker (پروکسی Django به n8n) |
| [`../env.example`](../env.example) | الگوی متغیرهای محیطی تولید |

## گزارش‌ها

| سند | توضیح |
|---|---|
| [`reports/BENCHMARK_REPORT.md`](reports/BENCHMARK_REPORT.md) | گزارش بنچمارک، تست و بهینه‌سازی (آذر ۱۴۰۵): نتایج قبل/بعد عملکرد، انتقال به PostgreSQL، امنیت، دسترسی‌پذیری، سئو و توصیه‌های باقی‌مانده |
| [`reports/SEO_AUDIT_2026-12.md`](reports/SEO_AUDIT_2026-12.md) | بازبینی سئو (آذر ۱۴۰۵): متا و OG، JSON-LD، sitemap با دامنه ثابت، هاست کانونیکال ۳۰۱، robots و اصلاحات |
| [`reports/ARCHITECTURE_REVIEW_2026-12.md`](reports/ARCHITECTURE_REVIEW_2026-12.md) | بازبینی معماری و طراحی سیستم (آذر ۱۴۰۵): یافته‌ها، اصلاحات اعمال‌شده (چرخه سفارش، OTP، وبهوک‌ها، schema drift) و پیشنهادهای فاز بعد |
| [`reports/FULL_REVIEW_BENCHMARK_2026-12.md`](reports/FULL_REVIEW_BENCHMARK_2026-12.md) | بازبینی جامع و بنچمارک (آذر ۱۴۰۵): معماری، دیزاین سیستم، سئو، امنیت، سرعت و UX/UI — نتایج Lighthouse و مرورگر واقعی (قبل/بعد)، تست بار، پروفایل کوئری، اصلاحات LCP/تایپوگرافی/تپ‌تارگت/کش Redis و فهرست اولویت‌دار اقدامات باقی‌مانده |
| [`reports/AUDIT_REPORT_2026-12.md`](reports/AUDIT_REPORT_2026-12.md) | گزارش جامع ارتقای ظاهری، ممیزی معماری، امنیت، سئو، سرعت و پاک‌سازی کد بلااستفاده (آذر ۱۴۰۵): نتایج تست‌ها، کنترل مهاجرت‌ها، `check --deploy`، ممیزی CSP و Playwright |
| [`reports/security_audit_report.md`](reports/security_audit_report.md) | گزارش آدیت امنیتی (ژوئن ۲۰۲۶، تاریخی): ۴۳ یافته و اصلاحات انجام‌شده |

## راهنمای اکسپرت‌های WorkBuddy

| سند | توضیح |
|---|---|
| [`WORKBUDDY_EXPERTS_GUIDE.md`](WORKBUDDY_EXPERTS_GUIDE.md) | راهنمای مبتدی: اکسپرت و تیم اکسپرت چیست، ۱۰ اکسپرت و تیم `web-guild` چه می‌کنند، نحوه استفاده، ویرایش و پرسش‌های رایج |
| [`EXPERTS_UPGRADE_REPORT_2027-01.md`](EXPERTS_UPGRADE_REPORT_2027-01.md) | گزارش ارتقای حرفه‌ای اکسپرت‌ها (ژانویه ۲۰۲۷): تحقیق از منابع رسمی، تحلیل شکاف، تغییرات هر اکسپرت، افزودن QA و DevOps، ارتقای تیم به v1.1.0 و منابع |

## آرشیو (تاریخی — نگهداری نمی‌شود)

| سند | توضیح | دلیل آرشیو |
|---|---|---|
| [`archive/AUDIT_REPORT.txt`](archive/AUDIT_REPORT.txt) | آدیت جامع اولیه (ژوئن ۲۰۲۶) | با `reports/security_audit_report.md` و `reports/BENCHMARK_REPORT.md` جایگزین شده است |
| [`archive/telegram_order_notification.md`](archive/telegram_order_notification.md) | راهنمای اولیه پیاده‌سازی اعلان تلگرام سفارش | مربوط به اکانت و توکن‌های قدیمی n8n؛ نسخه فعلی در `GO-LIVE.md` است |
| [`archive/persian_calendar_implementation.md`](archive/persian_calendar_implementation.md) | پلن پیاده‌سازی تقویم شمسی | پیاده‌سازی کامل شده است (`Core_Module/templatetags/jalali_tags.py` و ویجت‌های ادمین) |
| [`archive/n8n-auth-email-workflow.json`](archive/n8n-auth-email-workflow.json) | خروجی قدیمی ورک‌فلوی n8n «آریو شاپ - ایمیل احراز هویت» | ورک‌فلوی فعلی در n8n Cloud با نام «Ario Shop - Automation» جایگزین آن شده است |

## بازگشت

- [`README.md`](../README.md) — معرفی پروژه، اجرای لوکال و استقرار

## مستندات مخزن (ریشه)

| سند | توضیح |
|---|---|
| [`CONTRIBUTING.md`](../CONTRIBUTING.md) | راهنمای مشارکت: راه‌اندازی، سبک Commit، تست‌ها و چک‌لیست PR |
| [`SECURITY.md`](../SECURITY.md) | سیاست امنیتی و مسیر گزارش خصوصی آسیب‌پذیری |
| [`CODE_OF_CONDUCT.md`](../CODE_OF_CONDUCT.md) | قوانین رفتار حرفه‌ای جامعه (Contributor Covenant 2.1) |
| [`CHANGELOG.md`](../CHANGELOG.md) | تاریخچهٔ تغییرات و نسخه‌ها (Keep a Changelog) |
| [`LICENSE`](../LICENSE) | مجوز MIT |
| [`.github/`](../.github/) | گردش‌کار CI، قالب‌های Issue و Pull Request، Dependabot و CODEOWNERS |
