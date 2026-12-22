"""Admin liquid-glass QA: screenshots + layout/behaviour probes.

Usage: DB_ENGINE=sqlite3 python tools/admin_qa.py [--base http://127.0.0.1:8011]
Requires a running dev server (runserver) and an existing superuser named Admin.
"""
import json
import os
import sys
from pathlib import Path

import django

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "Ario_Shop.settings")
django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.contrib.sessions.backends.db import SessionStore  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

BASE = "http://127.0.0.1:8011"
for i, a in enumerate(sys.argv):
    if a == "--base" and i + 1 < len(sys.argv):
        BASE = sys.argv[i + 1]

OUT = ROOT / "_shots" / "admin_qa"
OUT.mkdir(parents=True, exist_ok=True)
EXE = os.path.expanduser("~/AppData/Local/ms-playwright/chromium-1248/chrome-win64/chrome.exe")

from Products_Module.models import Product  # noqa: E402
from AboutUs_Module.models import AboutPage  # noqa: E402
from Cart_Module.models import Order  # noqa: E402

User = get_user_model()
admin = User.objects.filter(is_superuser=True).order_by("id").first()
if admin is None:
    raise SystemExit("No superuser found in local DB")

session = SessionStore()
session["_auth_user_id"] = str(admin.pk)
session["_auth_user_backend"] = "django.contrib.auth.backends.ModelBackend"
session["_auth_user_hash"] = admin.get_session_auth_hash()
session.create()
SESSION_KEY = session.session_key

product = Product.objects.order_by("id").first()
about = AboutPage.objects.order_by("id").first()
order = Order.objects.order_by("-id").first()

PAGES = [
    ("dashboard", "/admin/"),
    ("products", "/admin/Products_Module/product/"),
    ("product_form", f"/admin/Products_Module/product/{product.pk}/change/" if product else "/admin/Products_Module/product/add/"),
    ("about_form", f"/admin/AboutUs_Module/aboutpage/{about.pk}/change/" if about else "/admin/"),
    ("orders", "/admin/Cart_Module/order/"),
    ("login", "/admin/login/"),
]

PROBES = r"""() => {
    const cs = (el, p) => el ? getComputedStyle(el) : null;
    const q = (s) => document.querySelector(s);
    const root = document.documentElement;
    const body = document.body;
    const bnav = q('.adm-bnav');
    const rail = q('.adm-rail');
    const topbar = q('.adm-topbar');
    const ink = q('.adm-bnav__ink');
    const inputs = [...document.querySelectorAll('input[type="text"], input[type="email"], input[type="password"], input[type="number"], input[type="search"], select, textarea')];
    const smallInputs = inputs.filter(i => i.offsetParent && parseFloat(getComputedStyle(i).fontSize) < 16).map(i => i.name || i.id || i.type).slice(0, 6);
    const overflowers = [...document.querySelectorAll('body *')].filter(el => {
        const r = el.getBoundingClientRect();
        if (r.width === 0 || r.height === 0) return false;
        if (cs(el).position === 'fixed') return false;
        return r.right > window.innerWidth + 2 || r.left < -2;
    }).slice(0, 8).map(el => el.tagName + '.' + (el.className && el.className.baseVal === undefined ? String(el.className).split(' ').slice(0, 2).join('.') : '') + ' w=' + Math.round(el.getBoundingClientRect().width));
    return {
        theme: root.getAttribute('data-theme') || 'light',
        coarse: matchMedia('(pointer: coarse)').matches,
        hoverNone: matchMedia('(hover: none)').matches,
        scrollW: root.scrollWidth, innerW: window.innerWidth, bodyScrollW: body.scrollWidth,
        overflowers,
        railDisplay: cs(rail)?.display, railPosition: cs(rail)?.position, railWidth: rail ? Math.round(rail.getBoundingClientRect().width) : null,
        railBlur: cs(rail)?.backdropFilter,
        topbarPosition: cs(topbar)?.position, topbarBlur: cs(topbar)?.backdropFilter, topbarRadius: cs(topbar)?.borderRadius,
        bnavDisplay: cs(bnav)?.display, bnavPosition: cs(bnav)?.position, bnavBottom: cs(bnav)?.bottom, bnavBlur: cs(bnav)?.backdropFilter,
        bnavActive: q('.adm-bnav__item.is-active .adm-bnav__label')?.textContent?.trim() || null,
        bnavIndex: cs(bnav)?.getPropertyValue('--adm-bnav-i')?.trim() || null,
        inkTransform: cs(ink)?.transform || null,
        panelBlur: cs(q('.panel, .module, #content-main .module'))?.backdropFilter || null,
        kpiBlur: cs(q('.kpi'))?.backdropFilter || null,
        kpiCount: document.querySelectorAll('.kpi').length,
        hasGlassCss: !!document.querySelector('link[href*="ario-admin-glass.css"]'),
        bodyClass: body.className,
        smallInputs,
        activeNav: q('.adm-rail a.is-active .adm-nav__label, .adm-rail a.is-active')?.textContent?.trim().slice(0, 30) || null,
        liquid: !!q('#adm-liquid'),
        lens: !!q('.login-brand__lens'),
        filePreviewInit: typeof window.arioAdmin !== 'undefined' || !!q('[data-adm-ready]'),
    };
}"""

REPORT = {"base": BASE, "shots": [], "errors": [], "pages": {}}


def attach(page, bucket):
    page.on("console", lambda m: bucket.append("console:" + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: bucket.append("pageerror:" + str(e)))
    page.on("requestfailed", lambda r: bucket.append("reqfail:" + r.url))


def new_ctx(browser, mobile, theme, auth=True):
    kwargs = dict(
        viewport={"width": 390, "height": 844} if mobile else {"width": 1440, "height": 900},
        device_scale_factor=2 if mobile else 1,
        has_touch=mobile,
        is_mobile=mobile,
        locale="fa-IR",
    )
    ctx = browser.new_context(**kwargs)
    if auth:
        ctx.add_cookies([
            {"name": "sessionid", "value": SESSION_KEY, "url": BASE, "httpOnly": True, "sameSite": "Lax"},
        ])
    ctx.add_init_script(
        "try { localStorage.setItem('ario-admin-theme', %s); } catch(e) {}" % json.dumps(theme)
    )
    return ctx


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=EXE, headless=True)
        for mobile in (False, True):
            for theme in ("light", "dark"):
                tag = ("m" if mobile else "d") + "-" + theme
                ctx = new_ctx(browser, mobile, theme)
                bucket = []
                page = ctx.new_page()
                attach(page, bucket)
                for name, path in PAGES:
                    if name == "login":
                        continue
                    if name in ("product_form", "about_form") and path == "/admin/":
                        continue
                    errs_before = len(bucket)
                    try:
                        resp = page.goto(BASE + path, wait_until="networkidle", timeout=30000)
                        status = resp.status if resp else 0
                    except Exception as exc:  # noqa: BLE001
                        REPORT["pages"].setdefault(tag, {})[name] = {"error": str(exc)}
                        continue
                    page.wait_for_timeout(700)
                    if name == "login":
                        page.evaluate("try { localStorage.removeItem('ario-admin-theme'); } catch(e){}")
                    shot = OUT / f"{tag}-{name}.png"
                    page.screenshot(path=str(shot), full_page=(not mobile and name in ("dashboard", "products", "login")))
                    REPORT["shots"].append(str(shot.relative_to(ROOT)))
                    try:
                        probe = page.evaluate(PROBES)
                    except Exception as exc:  # noqa: BLE001
                        probe = {"probe_error": str(exc)}
                    probe["status"] = status
                    probe["newErrors"] = bucket[errs_before:]
                    REPORT["pages"].setdefault(tag, {})[name] = probe
                REPORT["errors"].extend(bucket)
                ctx.close()
                # anonymous login page (authenticated /admin/login/ redirects to the dashboard)
                actx = new_ctx(browser, mobile, theme, auth=False)
                abucket = []
                apage = actx.new_page()
                attach(apage, abucket)
                resp = apage.goto(BASE + "/admin/login/", wait_until="networkidle", timeout=30000)
                apage.wait_for_timeout(900)
                apage.screenshot(path=str(OUT / f"{tag}-login.png"), full_page=not mobile)
                probe = apage.evaluate(PROBES)
                probe["status"] = resp.status if resp else 0
                probe["newErrors"] = abucket
                REPORT["pages"].setdefault(tag, {})["login"] = probe
                REPORT["errors"].extend(abucket)
                actx.close()
        browser.close()


if __name__ == "__main__":
    run()
    (OUT / "report.json").write_text(json.dumps(REPORT, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(REPORT, ensure_ascii=False, indent=1)[:6000])
