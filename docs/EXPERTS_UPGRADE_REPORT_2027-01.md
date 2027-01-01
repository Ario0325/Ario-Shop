# گزارش ارتقای اکسپرت‌ها و تیم اکسپرت (نسخه حرفه‌ای ۲۰۲۷-۰۱)

> تاریخ: ۱۱ دی ۱۴۰۵ / ۱ ژانویه ۲۰۲۷ · دامنه: ۷ اکسپرت موجود + ۱ تیم + ۲ اکسپرت جدید
> روش: تحقیق از منابع رسمی (Anthropic، OpenAI، Google، OWASP، Django، W3C، web.dev، Playwright، Martin Fowler) → تحلیل شکاف → بازنویسی و تکمیل پرامپت‌ها → افزودن متخصصان جدید → اعتبارسنجی و ثبت مجدد

---

## ۱. خلاصه اجرایی

| قبل | بعد |
|---|---|
| ۷ اکسپرت تکی + ۱ تیم ۸ نفره (سرپرست + ۷) | **۹ اکسپرت تکی + ۱ تیم ۱۰ نفره (سرپرست + ۹)** |
| پرامپت‌ها: نقش + توانایی‌ها + استاندارد آریو + گردش‌کار + قالب خروجی + قواعد ایمنی | همه موارد قبل + **مثال‌های کاربردی (few-shot)**، **شرط توقف و پرسش (Stop and Ask)**، **چک‌لیست خودبازبینی**، **استانداردها و منابع رسمی ۲۰۲۵–۲۰۲۶**، **تفکیک صریح واقعیت/فرض** |
| تیم: ۴ گردش‌کار (WF-1 تا WF-4) | ۵ گردش‌کار (+ **WF-5: بازبینی پیش از انتشار / GO-NO-GO**) + **قالب Delegation Brief** + **قواعد مقیاس تلاش** + **Quality Gate سرپرست** + جدول مسیریابی به‌روز |
| بدون پوشش تست/QA و استقرار/DevOps | دو متخصص جدید: **`qa-testing-expert` (مهسا)** و **`devops-expert` (سینا)** |

همه ۱۰ بسته پس از تغییرات با `validate_expert.py` **بدون خطا و بدون هشدار** تأیید و در `marketplace.json` ثبت شدند.

---

## ۲. تحقیق: چه چیزی از منابع رسمی یاد گرفتیم؟

### ۲.۱ طراحی پرامپت عامل‌ها و تیم‌های چندعاملی
- **Anthropic — Building effective agents**: ساده‌ترین راه‌حل را اول انتخاب کن؛ «گردش‌کار» (workflow با مسیرهای از پیش تعریف‌شده) را از «عامل» (agent) جدا کن؛ پیچیدگی را فقط وقتی اضافه کن که ارزشش را داشته باشد.
- **Anthropic — Effective context engineering**: پرامپت سیستمی باید در «ارتفاع درست» باشد؛ نه منطق if/else سفت‌وسخت، نه دستور مبهم. «کمینه‌ترین مجموعه توکن‌های پرسایتگنال» که رفتار مطلوب را کامل ترسیم کند.
- **Anthropic — Multi-agent research system**: برای هر زیرعامل باید **هدف، قالب خروجی، راهنمای ابزار/منبع و مرزهای روشن** تعریف شود؛ بدون آن، کارها تکراری یا ناقص می‌شوند. همچنین **قواعد مقیاس تلاش** را صریح به سرپرست بگو (کار ساده = ۱ عامل، بررسی جامع = همه).
- **Claude Code — Subagents**: `description` کلید مسیریابی است و باید کوتاه و روشن باشد؛ جزئیات به پرامپت سیستمی برود؛ ابزارها و محدوده را عمدی تعیین کن.
- **OpenAI / Google prompting guides**: مشخص و عددی بنویس («≤ ۳ جمله» نه «کوتاه»)؛ دستورهای منفی و قالب خروجی را در انتها بگذار؛ ۳–۵ مثال متنوع و هم‌قالب اضافه کن؛ «چه کاری بکن» را جای «چه کاری نکن» تقویت کن؛ شرایط توقف و پرسش را به‌صورت شرط صریح بنویس؛ برای اقدام‌های برگشت‌ناپذیر انسان را در حلقه نگه دار؛ از تأکیدهای اغراق‌آمیز («CRITICAL: You MUST») جز در الزامات واقعی پرهیز کن.
- **نتیجه برای ما**: ساختار هر پرامپت بازنویسی شد تا شامل این بخش‌ها باشد: نقش، زبان، توانایی‌ها، خط پایه (استاندارد آریو)، روش کار، **مثال‌های کاربردی**، قالب خروجی، **Stop and Ask**، **Self-check**، خط قرمزها، تطبیق با نوع پروژه، **منابع رسمی**.

### ۲.۲ استانداردهای تخصصی ۲۰۲۵–۲۰۲۶ که در نسخه قبل نبود
- **Django 5.2/6.0 Deployment Checklist**: `check --deploy`، `DEBUG=False`، `SECRET_KEY` از محیط + **`SECRET_KEY_FALLBACKS`** برای چرخش کلید، `ALLOWED_HOSTS` صریح، سرور WSGI/ASGI واقعی، HTTPS/HSTS/کوکی امن، PostgreSQL در تولید، `collectstatic` با هش، خطا/لاگ/مانیتورینگ، **بکاپ تست‌شده**.
- **OWASP Top 10:2025**: دسته‌های جدید/تغییریافته — A03 Software Supply Chain Failures، A09 Security Logging & Alerting Failures، A10 Mishandling of Exceptional Conditions؛ SSRF زیر A01 Broken Access Control.
- **OWASP ASVS 5.0 (مه ۲۰۲۵)**: فصل‌های V1 تا V17 (Encoding & Sanitization، Validation & Business Logic، Web Frontend Security، API، File Handling، Authentication، Session، Authorization، Tokens، OAuth/OIDC، Cryptography، Secure Communication، Configuration، Data Protection، Secure Coding & Architecture، Logging & Error Handling، WebRTC) و سطوح L1/L2/L3.
- **Google Search Central**: سیاست داده‌های ساختاریافته (فقط محتوای قابل‌مشاهده، بدون نظر جعلی، صفحات ساختاریافته را با robots/noindex مسدود نکنید)؛ سلسله‌مراتب کانونیکال (ریدایرکت > `rel=canonical` > sitemap)؛ محدودیت sitemap (۵۰٬۰۰۰ URL / ۵۰MB) و فقط URLهای کانونیکال؛ hreflang برای نسخه‌های زبانی نه canonical.
- **web.dev / Google CWV**: آستانه‌ها در **صدک ۷۵** برای موبایل و دسکتاپ جداگانه: **LCP ≤ 2.5s، INP ≤ 200ms (جایگزین FID)، CLS ≤ 0.1**؛ تفکیک داده میدانی (CrUX/RUM) از آزمایشگاهی (Lighthouse).
- **W3C Design Tokens (DTCG) 2025.10**: اولین نسخه پایدار (Community Group Report، نه Recommendation): `$value`/`$type`/`$description`، انواع توکن، alias با `{group.token}`، ماژول Resolver برای تم‌ها، اعتبارسنجی در CI.
- **WCAG 2.2 (AA)**: معیارهای جدید — 2.4.11 Focus Not Obscured، 2.5.7 Dragging Movements، 2.5.8 Target Size (حداقل ۲۴×۲۴ CSS px در AA)، 3.2.6 Consistent Help، 3.3.7 Redundant Entry، 3.3.8 Accessible Authentication.
- **تست**: هرم تست (Martin Fowler)، Playwright best practices (لوکیتورهای کاربرمحور، جداسازی تست‌ها، انتظار خودکار، بدون sleep، trace)، axe-core، k6.
- **عملیات**: Twelve-Factor App، ADR، C4 model، Strangler Fig / Expand-Contract، WhiteNoise.

---

## ۳. تحلیل شکاف (چه چیزی کم بود؟)

### الف) شکاف‌های ساختاری در پرامپت‌ها (در هر ۷ اکسپرت)
1. **مثال کاربردی نداشتند** — مدل نمی‌دید «خروجی خوب» چه شکلی است. → ۳ مثال واقعی (ورودی → شواهد → پاسخ/کد) به هر اکسپرت اضافه شد.
2. **شرط توقف و پرسش صریح نبود** — معلوم نبود کجا باید از کاربر اجازه بگیرد (مثلاً مایگریشن روی دیتابیس واقعی، تغییر robots.txt تولید، چرخش کلید). → بخش «Stop and Ask» با فهرست اقدام‌های برگشت‌ناپذیر اضافه شد.
3. **چک‌لیست خودبازبینی نبود** — خروجی قبل از تحویل بازبینی نمی‌شد. → بخش «Self-check before delivering» با ۵–۶ معیار.
4. **منبع/استاندارد رسمی ذکر نشده بود** — دانش پرامپت به‌روزرسانی‌پذیر نبود. → بخش «Standards & references (2025–2026)» با URLهای رسمی.
5. **تفکیک «واقعیت / فرض / بررسی‌نشده»** در قالب خروجی بعضی‌ها نبود. → به قالب خروجی و چک‌لیست اضافه شد.
6. **`description`ها طولانی و کلی بودند** — طبق راهنمای subagentها، description کلید مسیریابی است و باید کوتاه و پرکلیدواژه باشد. → بازنویسی شدند (کلیدواژه‌های trigger).
7. **راهنمای استفاده از ابزار/داده** مبهم بود. → بخش «How I work» شامل خواندن فایل، اجرای دستور خواندنی، و محدودیت‌ها.

### ب) شکاف‌های دانش تخصصی
| حوزه | کمبود | افزوده شد |
|---|---|---|
| سئو | سیاست‌های Google برای structured data، سلسله‌مراتب canonical، محدودیت sitemap، hreflang، آستانه‌های CWV | همه در خط پایه + منابع |
| امنیت | OWASP Top 10:2025، ASVS 5.0، زنجیره تأمین، لاگ/هشدار امنیتی، مدیریت خطای fail-closed، چرخش کلید | نگاشت OWASP/ASVS، بخش supply chain/logging، `SECRET_KEY_FALLBACKS`، SSRF |
| دیتابیس | PostgreSQL در تولید، بکاپ/بازیابی، `migrate --plan`، expand-contract، connection pooling | بخش‌های جدید + مثال آمادگی PostgreSQL |
| دیزاین‌سیستم | DTCG 2025.10، معیارهای جدید WCAG 2.2 AA | بخش DTCG + ۶ معیار جدید ۲.۲ |
| معماری | 12-Factor، ADR، C4، Strangler/Expand-Contract، fitness checks، صف پایدار | خط پایه و منابع + مثال «مونولیت یا میکروسرویس؟» |
| فرانت‌اند | INP جای FID، داده میدانی vs آزمایشگاهی، Playwright best practices، WCAG 2.2 | خط پایه به‌روز + مثال INP |
| بک‌اند | چک‌لیست تولید Django، چرخش کلید، لاگ امن، تست‌های `assertNumQueries` | بخش Production readiness + مثال‌ها |

### ج) شکاف‌های پوشش تیم
1. **هیچ متخصص تست/QA نبود** — با اینکه پروژه ۱۰۴ تست و ابزارهای Playwright دارد.
2. **هیچ متخصص استقرار/DevOps/عملیات نبود** — استقرار PythonAnywhere، CI/CD، بکاپ، مانیتورینگ، رول‌بک پوشش داده نمی‌شد.
3. **گردش‌کار پیش از انتشار (go-live) نبود** — WF-5 اضافه شد.
4. **سرپرست قالب استاندارد برای تحویل کار به اعضا نداشت** → «Delegation Brief» ۸خطی اضافه شد.
5. **قاعده مقیاس تلاش نبود** → جدول Effort Scaling.
6. **Quality Gate و رویه بازگرداندن خروجی ضعیف نبود** → بخش کنترل کیفیت سرپرست.
7. **جدول مسیریابی و خروجی نهایی** برای دو عضو جدید و بخش‌های تازه به‌روز شد.

---

## ۴. تغییرات روی ۷ اکسپرت موجود

هر ۷ فایل `agents/<name>.md` بازنویسی شد. بخش‌های مشترک اضافه‌شده: **Worked examples (۳ مثال)**، **Stop and ask**، **Self-check before delivering**، **Standards & references (2025–2026)**، بازنویسی `description`، به‌روزرسانی قالب خروجی (تفکیک فرض/واقعیت/بررسی‌نشده).

| اکسپرت | افزوده‌های اختصاصی |
|---|---|
| `seo-expert` | سیاست Google برای structured data، سلسله‌مراتب canonical، محدودیت sitemap (50k/50MB) و فقط URL کانونیکال، hreflang، آستانه CWV p75، بخش i18n/consolidation، ۳ مثال (rich result خراب، sitemap با هاست اشتباه، طراحی سئوی سایت آموزشی) |
| `security-expert` | نگاشت کامل OWASP Top 10:2025، فهرست فصل‌های ASVS 5.0 + سطوح L1/L2/L3، زنجیره تأمین (pin، pip-audit، SBOM)، لاگ/هشدار امنیتی، fail-closed، `SECRET_KEY_FALLBACKS`، SSRF، بند ۷.۴ ASVS (خاتمه نشست)، ۳ مثال (چک‌اوت، XSS در PR، آمادگی تولید) |
| `database-expert` | PostgreSQL توصیه تولید + استخر اتصال، expand-contract، `migrate --plan`، بکاپ و بازیابی تست‌شده، ۳ مثال (صفحه کند، مدل دوره آموزشی، آمادگی PostgreSQL) |
| `design-system-expert` | DTCG 2025.10 (types، alias، Resolver، CI)، شش معیار جدید WCAG 2.2 AA (2.4.11، 2.5.7، 2.5.8، 3.2.6، 3.3.7، 3.3.8)، ۳ مثال (دارک سیستم، قرارداد کامپوننت کارت دوره، آمادگی WCAG 2.2) |
| `software-architect` | C4، 12-Factor، ADR، Strangler/Expand-Contract، fitness checks، صف پایدار در برابر thread pool، نکته right-sizing چندعاملی، ۳ مثال (بازبینی، بلوپرینت LMS، مونولیت/میکروسرویس) |
| `frontend-expert` | آستانه‌های CWV با INP، داده میدانی vs آزمایشگاهی، Playwright best practices، WCAG 2.2 (هدف ۲۴×۲۴، فوکوس پوشیده‌نشده)، ۳ مثال (Lighthouse 84، ساخت سکشن دوره، INP بالا) |
| `backend-expert` | چک‌لیست تولید Django (SECRET_KEY_FALLBACKS، سرور واقعی، لاگ/خطا)، fail-closed، تست‌های `assertNumQueries`/`override_settings`، صف پایدار، ۳ مثال (لغو سفارش، بازبینی ویو، brute-force OTP) |

---

## ۵. دو اکسپرت جدید

### ۵.۱ `qa-testing-expert` — مهسا (QA & Test Automation Engineer)
- **دسته‌بندی:** `10-ProjectQuality` · **آواتار:** `avatars/expert.png` (۳۷۹KB)
- **توانایی‌ها:** استراتژی تست و هرم تست، تست‌های Django (unit/service/view، `assertNumQueries`، `override_settings`، factory)، تست‌های idempotency/همزمانی/OTP/rate limit، Playwright E2E طبق best practices، QA دسترسی‌پذیری (axe، کیبورد، فوکوس، هدف لمسی) و کارایی (Lighthouse، بودجه CWV، k6)، چک‌لیست QA و گیت‌های CI، تحلیل تست‌های flaky/کند.
- **خط پایه از پروژه:** ۱۰۴ تست Ario، ابزارهای Playwright (`motion_qa`، `interaction_check`، `render_check`، `admin_qa`، `admin_perf`)، بنچمارک (`http_audit`، `browser_audit`، `loadtest`، `query_profile`)، تست‌های نگهبان.
- **۳ پرامپت آماده:** طراحی استراتژی+نوشتن تست؛ بازبینی تست‌ها/گیت‌ها؛ چک‌لیست QA + E2E جریان‌های حیاتی.

### ۵.۲ `devops-expert` — سینا (DevOps, Deployment & Reliability Engineer)
- **دسته‌بندی:** `02-Engineering` · **آواتار:** `avatars/expert.png` (۲۸۳KB)
- **توانایی‌ها:** آمادگی تولید (Django deployment checklist)، مدیریت env/secrets و چرخش کلید، CI/CD (تست ماتریکسی SQLite+PostgreSQL، `makemigrations --check`، `check --deploy`، `--check` دارایی‌ها، pip-audit، deploy با تأیید دستی)، تحویل static/media (WhiteNoise هش‌دار + کش immutable، CDN/S3)، بکاپ/DR، لاگ/مانیتورینگ/هشدار، انتشار کم‌توقف و رول‌بک، رانبوک حادثه.
- **خط پایه از پروژه:** استقرار PythonAnywhere (`pa.env` بیرون از ریپو، `venv/bin/python` + dotenv، pull→migrate→collectstatic→Reload→curl)، حذف mapping `/static/` به نفع WhiteNoise، `SECURE_SSL_REDIRECT=False` عمدی، SW cache bump، ریسک‌های باقی‌مانده (DB در گیت، نبود CI، لاگ فقط کنسول).
- **۳ پرامپت آماده:** بازبینی آمادگی تولید + چک‌لیست go-live؛ ساخت CI/CD؛ طراحی مانیتورینگ/بکاپ/رانبوک رول‌بک.

---

## ۶. ارتقای تیم `web-guild` (نسخه 1.1.0)

| مورد | قبل | بعد |
|---|---|---|
| اعضا | سرپرست + ۷ متخصص | **سرپرست + ۹ متخصص** (افزودن `qa-testing-expert` و `devops-expert`) |
| `plugin.json` | ۸ عضو | ۱۰ عضو در `members`، ۹ در `teamInfo.memberAgents`، `agents` ۱۰ مسیر، نسخه `1.1.0` |
| گردش‌کارها | WF-1 تا WF-4 | **WF-1 تا WF-5** (WF-5: بازبینی پیش از انتشار با تصمیم GO/NO-GO) |
| WF-1 ممیزی کامل | ۷ عضو موازی | ۹ عضو موازی + فاز ۲ هدفمند + گزارش واحد |
| WF-2 بلوپرینت | بدون تست/استقرار | فاز ۳ شامل برنامه تست QA + برنامه استقرار/CI/بکاپ DevOps؛ فاز ۴ برنامه تحویل |
| WF-3 تحویل فیچر | بدون تست | فاز ۲ شامل «برنامه تست» QA؛ فاز ۴ اجرای تست + بازبینی امنیتی + بررسی DB + بررسی انتشار DevOps |
| Delegation Brief | نبود | قالب ۸ خطی (هدف، زمینه، محدوده، ورودی فازها، خروجی، شواهد، شرط توقف، بازگشت) |
| Effort Scaling | نبود | جدول ۵ سطحی از ۱ متخصص تا ۹ متخصص |
| Quality Gate | نبود | ۵ معیار بررسی خروجی عضو + رویه «یک بار بازگرداندن به همان عضو» |
| جدول مسیریابی | ۷ ردیف | ۹ ردیف + گردش‌کارهای چندحوزه‌ای |
| مثال‌ها | نداشت | ۴ مثال کامل (ممیزی، LMS، کد تخفیف، آمادگی انتشار) |
| خودبازبینی سرپرست | نداشت | ۵ معیار قبل از ارسال گزارش نهایی |
| فایل‌های اعضا | نسخه فشرده قدیمی | **همگام‌سازی خودکار از نسخه‌های ارتقایافته** + بلوک «Team context» و بخش «SendMessage hand-back» |

> آواتار اعضای جدید و تصویر گروهی تیم (۱۰ نفر) تولید شد؛ آواتار سرپرست و اعضای قبلی حفظ شد.

---

## ۷. اعتبارسنجی و ثبت

```
validate_expert.py → 10/10: ✅ Expert package is valid!  (بدون هیچ هشدار)
register_expert.py → همه ثبت/به‌روزرسانی شدند
marketplace.json → 10 ورودی:
seo-expert, security-expert, database-expert, design-system-expert, software-architect,
frontend-expert, backend-expert, web-guild, qa-testing-expert, devops-expert
```

- طول `displayDescription.zh` همه در بازه ۴۰–۵۰ کاراکتر (اصلاح سه مورد: QA، DevOps، تیم).
- `tags` هر ۱۰ بسته دقیقاً ۳ مورد؛ `quickPrompts` دقیقاً ۳ مورد و برابر با `defaultInitPrompt`.
- آواتارها: ۵۱۲×۵۱۲ PNG و همه زیر ۵۰۰KB.
- هیچ `[TODO]` باقی نمانده است.

### فایل‌های تغییریافته/جدید
- **بازنویسی‌شده:** `plugins/<7 expert>/agents/<name>.md`
- **جدید:** `plugins/qa-testing-expert/**`، `plugins/devops-expert/**`
- **به‌روزرسانی‌شده:** `plugins/web-guild/.codebuddy-plugin/plugin.json`، `plugins/web-guild/agents/*.md` (۱۰ فایل)، `plugins/web-guild/avatars/*`، `plugins/web-guild/README.md`
- **مستندات:** این گزارش + به‌روزرسانی `docs/WORKBUDDY_EXPERTS_GUIDE.md` و `docs/INDEX.md`

---

## ۸. نحوه استفاده از نسخه جدید

- اگر کارت‌ها در **My Experts** به‌روز نشدند، WorkBuddy را یک‌بار ببندید و باز کنید.
- برای کارهای تک‌حوزه‌ای همان ۹ اکسپرت تکی؛ برای کارهای بزرگ تیم `web-guild` را صدا بزنید.
- نمونه درخواست‌های تازه:
  - «آمادگی تولید سایتم را بررسی کن و چک‌لیست go-live بده» → `devops-expert` یا تیم (WF-5)
  - «برای قابلیت کد تخفیف تست‌های لازم را طراحی و بنویس» → `qa-testing-expert` یا تیم (WF-3)
  - «آیا رابط کاربری‌ام با WCAG 2.2 AA سازگار است؟» → `design-system-expert`
  - «پروژه‌ام چقدر با OWASP Top 10:2025 فاصله دارد؟» → `security-expert`
- **به‌روزرسانی آینده:** بعد از ویرایش هر فایل `agents/*.md`، دو دستور `validate_expert.py` و `register_expert.py` را اجرا کنید. (فایل‌های اعضای تیم از نسخه تکی همگام‌سازی شده‌اند؛ اگر نسخه تکی را عوض کردید، تغییر را در نسخه تیمی هم اعمال کنید.)

---

## ۹. منابع تحقیق (رسمی)

**طراحی عامل و پرامپت**
- Anthropic — Building effective agents: https://www.anthropic.com/research/building-effective-agents
- Anthropic — Effective context engineering for AI agents: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- Anthropic — How we built our multi-agent research system: https://www.anthropic.com/research/multi-agent-research-system
- Claude Code — Subagents: https://docs.anthropic.com/en/docs/claude-code/sub-agents
- OpenAI — Prompt engineering guide: https://platform.openai.com/docs/guides/prompt-engineering
- Google — Prompt design strategies / Gemini 3 prompting guide: https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/start/gemini-3-prompting-guide

**Django و عملیات**
- Django deployment checklist: https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/
- Django security: https://docs.djangoproject.com/en/5.2/topics/security/
- Django database optimization: https://docs.djangoproject.com/en/5.2/topics/db/optimization/
- The Twelve-Factor App: https://12factor.net/
- WhiteNoise: https://whitenoise.readthedocs.io/
- GitHub Actions docs: https://docs.github.com/en/actions

**امنیت**
- OWASP Top 10:2025: https://owasp.org/Top10/2025/
- OWASP ASVS 5.0: https://owasp.org/www-project-application-security-verification-standard/
- OWASP Cheat Sheet Series: https://cheatsheetseries.owasp.org/

**سئو و کارایی**
- Google Search Central — Structured data policies: https://developers.google.com/search/docs/appearance/structured-data/sd-policies
- Google Search Central — Sitemaps: https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap
- Google Search Central — Canonical URLs: https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls
- web.dev — Core Web Vitals: https://web.dev/articles/vitals

**دیزاین‌سیستم و دسترسی‌پذیری**
- W3C Design Tokens Format 2025.10: https://www.designtokens.org/TR/2025.10/format/
- WCAG 2.2: https://www.w3.org/TR/WCAG22/ ; What's new in 2.2: https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/

**تست و معماری**
- Martin Fowler — Practical Test Pyramid: https://martinfowler.com/articles/practical-test-pyramid.html
- Playwright — Best practices: https://playwright.dev/docs/best-practices
- ADR: https://adr.github.io/ ; C4 model: https://c4model.com/

---

## ۱۰. پیوست: افزودن متخصص بررسی کد و پاک‌سازی (نسخه ۱.۲ تیم)

- **`code-cleanup-expert` (پویا — Code Review & Cleanup Engineer، دسته 02-Engineering):** پیدا کردن کد مرده، فایل‌ها/پوشه‌ها/دارایی‌های بی‌استفاده، تکرار و باقی‌مانده‌ها؛ ردیابی مراجع به روش Django؛ ماتریس تصمیم **SAFE / NEEDS CONFIRMATION / KEEP**؛ اصل «حصار چسترتون» (تا دلیل وجود چیزی را ندانید حذف نکنید)؛ حذف فقط پس از تأیید کاربر و در دسته‌های ≤۱۰ موردی با اجرای کامل تست‌ها/چک‌ها بعد از هر دسته و برگشت فوری در صورت خطا؛ محافظت از مایگریشن‌ها، `.env`، `db.sqlite3`، `media/`، فایل‌های تولیدشده و هوک‌های فریم‌ورک.
- **تیم `web-guild` → v1.2.0:** عضو جدید اضافه شد (سرپرست + ۱۰ متخصص)؛ گردش‌کار **WF-6: پاک‌سازی امن کد** (موجودی → ماتریس تصمیم → مسیریابی موارد پرریسک → حذف دسته‌ای پس از تأیید → گزارش)؛ چک‌باکس Quality Gate برای «هیچ حذف/جابه‌جایی بدون تأیید»؛ جدول مسیریابی و WF-1/3 به‌روز شد؛ تصویر گروهی تیم برای ۱۱ نفر بازتولید شد.
- **اعتبارسنجی:** ۱۱ بسته معتبر (۱۰ اکسپرت + ۱ تیم) و ۱۱ ورودی در `marketplace.json`.
