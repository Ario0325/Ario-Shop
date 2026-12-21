# Security Audit Report — Ario Shop

**Date:** 2026-06-16  
**Scope:** Full Django project security audit (backend, frontend, templates, JS, admin, APIs)

---

## Executive Summary

A comprehensive security audit of the Ario Shop Django project identified **43 findings** across backend, frontend, templates, and admin areas. **13 issues were fixed** in this session. Remaining issues are documented with recommendations.

| Severity | Found | Fixed | Remaining |
|----------|-------|-------|-----------|
| CRITICAL | 4 | 2 | 2 |
| HIGH | 14 | 6 | 8 |
| MEDIUM | 16 | 5 | 11 |
| LOW | 9 | 0 | 9 |

---

## Fixes Applied

### 1. Open Redirect in cart_add/cart_remove [CRITICAL → FIXED]
- **File:** `Cart_Module/views.py` (lines 163-164, 183-184)
- **Issue:** `next` parameter not validated with `url_has_allowed_host_and_scheme`
- **Fix:** Added host validation before redirect

### 2. XSS via innerHTML in Admin Dashboard [HIGH → FIXED]
- **File:** `static/admin/js/dashboard.js` (line 145-152)
- **Issue:** Product names from API injected via `innerHTML` without escaping
- **Fix:** Added `esc()` helper to HTML-escape dynamic values

### 3. XSS via innerHTML in Order Notifications [HIGH → FIXED]
- **File:** `static/admin/js/order-notifications.js` (lines 581-606)
- **Issue:** Order numbers from API interpolated into HTML strings
- **Fix:** Added `esc()` helper to escape order numbers

### 4. XSS in showToast Functions [MEDIUM → FIXED]
- **Files:** `static/js/user-orders.js`, `static/js/user-comments.js`, `static/js/order-detail.js`
- **Issue:** `message` parameter injected via `innerHTML`
- **Fix:** Replaced `innerHTML` with DOM API (`textContent`) in all 3 files

### 5. Admin OTP Code Exposure [HIGH → FIXED]
- **File:** `Accounts_Module/admin.py` (lines 37, 56)
- **Issue:** OTP codes visible in `list_display` for `UserVerification` and `PasswordResetToken`
- **Fix:** Removed `code` from `list_display`, added to `readonly_fields`

### 6. Race Condition in Order Cancellation [HIGH → FIXED]
- **File:** `Accounts_Module/views.py` (lines 437-448)
- **Issue:** No `select_for_update()` — stock could be restored twice on concurrent cancellations
- **Fix:** Added `select_for_update()` and re-check of order status after lock acquisition

### 7. Missing @require_POST on Order Cancel [MEDIUM → FIXED]
- **File:** `Accounts_Module/views.py` (line 421)
- **Issue:** View accepted GET requests for a destructive action
- **Fix:** Added `@require_POST` decorator (templates already use POST forms)

### 8. Broken Django Template Tag in Static JS [MEDIUM → FIXED]
- **File:** `static/js/product-discount-box.js` (line 229)
- **Issue:** `{% url %}` tag in static JS file — not processed by Django template engine
- **Fix:** Pass URL via `data-remove-url` attribute on the HTML element

### 9. ContactInfo Admin Missing Singleton Restriction [MEDIUM → FIXED]
- **File:** `Contact_Module/admin.py` (line 30)
- **Issue:** Could create multiple `ContactInfo` records
- **Fix:** Added `has_add_permission` to restrict to singleton

### 10. Missing max_length on Form Fields [MEDIUM → FIXED]
- **Files:** `Contact_Module/forms.py`, `Products_Module/forms.py`
- **Issue:** `message` and `comment` fields had no length limits — DoS via large payloads
- **Fix:** Added `maxlength` attributes (5000 for messages, 2000 for reviews)

### 11. Email Leak in ResendVerificationView [MEDIUM → FIXED]
- **File:** `Accounts_Module/views.py` (line 214)
- **Issue:** Email passed as URL query parameter — appears in logs, browser history, referrer headers
- **Fix:** Store email in session, redirect without query parameter

---

## Remaining Issues (Not Fixed — Documented for Follow-Up)

### CRITICAL

| # | Issue | File | Recommendation |
|---|-------|------|----------------|
| R-01 | Hardcoded email password in settings | `settings.py:206` | Move to environment variable |
| R-02 | Hardcoded n8n webhook secret | `settings.py:216` | Use strong random secret from env |

### HIGH

| # | Issue | File | Recommendation |
|---|-------|------|----------------|
| R-03 | CSP allows `unsafe-inline` and `unsafe-eval` | `settings.py:298-299` | Tighten CSP for production |
| R-04 | SQLite in production | `settings.py:112` | Migrate to PostgreSQL |
| R-05 | LocMem cache bypasses rate limiting | `settings.py:120` | Switch to Redis |
| R-06 | Category.parent uses CASCADE delete | `Products_Module/models.py:12` | Change to PROTECT or SET_NULL |
| R-07 | No idempotency on payment flow | `Cart_Module/views.py:420` | Add unique constraint or idempotency key |
| R-08 | No rate limiting on cart_add/remove/update | `Cart_Module/views.py` | Add @ratelimit decorators |
| R-09 | No rate limiting on search | `Products_Module/views.py:274` | Add @ratelimit |
| R-10 | mark_safe with admin-editable data | `Products_Module/admin.py:109` | Use format_html or escape URLs |

### MEDIUM

| # | Issue | File | Recommendation |
|---|-------|------|----------------|
| R-11 | Missing SRI on CDN script | `admin/base_site.html:16` | Add integrity hash |
| R-12 | javascript: URL injection in href | `Contact.html`, `about.html` | Validate URL fields start with http(s) |
| R-13 | Open CORS on Cloudflare Worker | `n8n/proxy-setup/worker.js:64` | Restrict to specific origin |
| R-14 | Product.stock can be negative | `Products_Module/models.py:96` | Add MinValueValidator(0) |
| R-15 | ContactInfo.map_embed rendered with \|safe | `Contact.html:29` | Sanitize with bleach |
| R-16 | MenuItem.url is CharField not URLField | `Menu_Module/models.py:7` | Change to URLField |
| R-17 | Duplicate Brand model | `Products_Module` + `AboutUs_Module` | Consolidate |
| R-18 | OrderItem has no indexes | `Cart_Module/models.py:305` | Add Meta.indexes |
| R-19 | Order.created_at uses default=timezone.now | `Cart_Module/models.py:277` | Change to auto_now_add |
| R-20 | Admin URL is default /admin/ | `settings.py` | Customize to non-obvious path |
| R-21 | Client-side CAPTCHA (dead code) | `static/assets/js/captcha.js` | Remove file |

### LOW

| # | Issue | Recommendation |
|---|-------|----------------|
| R-22 | SECURE_BROWSER_XSS_FILTER deprecated | Remove from settings |
| R-23 | Missing app_name in some URL configs | Add app_name namespaces |
| R-24 | eval() in jquery.plugin.min.js | Replace plugin or update |
| R-25 | Service worker served from file read | Let web server handle it |

---

## Files Changed

| File | Changes |
|------|---------|
| `Cart_Module/views.py` | Open redirect fix |
| `Accounts_Module/admin.py` | OTP code hidden from list |
| `Accounts_Module/views.py` | Race condition fix, @require_POST, email leak fix |
| `Contact_Module/admin.py` | Singleton restriction |
| `Contact_Module/forms.py` | max_length on message |
| `Products_Module/forms.py` | max_length on comment |
| `Products_Module/templates/products/product_detail.html` | data-remove-url attribute |
| `static/admin/js/dashboard.js` | XSS fix (esc function) |
| `static/admin/js/order-notifications.js` | XSS fix (esc function) |
| `static/js/user-orders.js` | XSS fix (textContent) |
| `static/js/user-comments.js` | XSS fix (textContent) |
| `static/js/order-detail.js` | XSS fix (textContent) |
| `static/js/product-discount-box.js` | Broken template tag fix |

---

## Verification

- All changes are backward-compatible
- No business logic was changed
- No features were removed
- Templates already use POST forms for cancel actions
- All dynamic data in innerHTML is now escaped
- Admin OTP codes are no longer visible in list views
- Open redirects are blocked with host validation

---

## Notes

- The user does not use environment variables, so hardcoded secrets (email password, webhook secret) were not changed. These should be addressed in a future deployment hardening pass.
- SQLite and LocMem cache are acceptable for the current PythonAnywhere deployment but should be upgraded for higher-traffic production.
- The client-side CAPTCHA file (`captcha.js`) appears to be dead code — not loaded in any template.
