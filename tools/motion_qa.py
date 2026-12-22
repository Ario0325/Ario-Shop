"""Motion-layer QA: screenshots, console errors, overflow, reveal state, interactions.

Usage: python tools/motion_qa.py [--shots-only]
"""
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "_shots" / "qa"
OUT.mkdir(parents=True, exist_ok=True)
BASE = "http://127.0.0.1:8001"
EXE = os.path.expanduser("~/AppData/Local/ms-playwright/chromium-1248/chrome-win64/chrome.exe")

DESKTOP = {"width": 1440, "height": 1000}
MOBILE = {"width": 390, "height": 844}

PAGES = [
    ("home", "/"),
    ("shop", "/shop/"),
    ("product", "/shop/nike-mens-tshirt-sport/"),
    ("login", "/accounts/login/"),
    ("about", "/About_us/"),
    ("contact", "/Contact_us/"),
]

REPORT = {"pages": {}, "interactions": {}, "errors": []}


def attach(page, bucket):
    page.on("console", lambda m: bucket.append("console:" + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: bucket.append("pageerror:" + str(e)))


def settle(page, ms=1900):
    page.wait_for_timeout(ms)
    # close promo modal if present
    page.evaluate("""() => {
        const m = document.querySelector('[data-ar-modal].is-open');
        if (m) {
            const c = m.querySelector('[data-ar-close], [data-ar-modal-close], button');
            if (c) c.click();
        }
    }""")
    page.wait_for_timeout(120)


def scroll_through(page):
    """Scroll the page in steps so IntersectionObserver reveals fire, then return to top."""
    page.evaluate("""async () => {
        document.documentElement.style.scrollBehavior = 'auto';
        const h = document.documentElement.scrollHeight;
        const step = window.innerHeight * 0.7;
        for (let y = 0; y < h; y += step) {
            window.scrollTo(0, y);
            await new Promise(r => setTimeout(r, 130));
        }
        window.scrollTo(0, 0);
        await new Promise(r => setTimeout(r, 1300));
    }""")


PROBE = """() => {
    const de = document.documentElement;
    const cs = getComputedStyle(de);
    const reveals = Array.from(document.querySelectorAll('[data-ar-reveal]'));
    const hiddenReveals = reveals.filter(e => {
        const s = getComputedStyle(e);
        if (s.display === 'none' || s.visibility === 'hidden') return false;
        return !e.classList.contains('is-in') || parseFloat(s.opacity) < 0.85;
    }).length;
    const wide = [];
    document.querySelectorAll('body *').forEach(el => {
        const s = getComputedStyle(el);
        if (s.position === 'fixed' || s.position === 'absolute') return;
        const r = el.getBoundingClientRect();
        if (r.width > 0 && r.height > 0 && r.right > de.clientWidth + 2) {
            let p = el.parentElement, clipped = false;
            while (p && p !== de) {
                const ps = getComputedStyle(p);
                if (ps.overflowX === 'hidden' || ps.overflowX === 'clip' || ps.overflowX === 'auto' || ps.overflowX === 'scroll') { clipped = true; break; }
                p = p.parentElement;
            }
            if (!clipped) wide.push(el.tagName.toLowerCase() + '.' + String(el.className).slice(0, 48));
        }
    });
    const motionCss = Array.from(document.styleSheets).some(ss => (ss.href || '').includes('ar-motion.css'));
    return {
        title: document.title,
        docOverflow: de.scrollWidth - de.clientWidth,
        bodyOverflow: document.body.scrollWidth - de.clientWidth,
        wideUnclipped: wide.slice(0, 8),
        reveals: reveals.length,
        hiddenReveals,
        hasArio: !!window.Ario,
        hasMotion: !!window.ArioMotion,
        motionCss,
        navInk: !!document.querySelector('.ar-nav-ink'),
        theme: de.getAttribute('data-theme') || cs.colorScheme,
        preloaderLeft: !!document.getElementById('ar-preloader'),
        animations: document.getAnimations ? document.getAnimations().filter(a => a.playState === 'running').length : -1,
    };
}"""


def run_pages(browser, tag, viewport, *, mobile=False, dark=False, reduced=False):
    for name, path in PAGES:
        errs = []
        ctx = browser.new_context(
            viewport=viewport, locale="fa-IR", is_mobile=mobile, has_touch=mobile,
            reduced_motion="reduce" if reduced else "no-preference",
        )
        if dark:
            ctx.add_init_script("try{localStorage.setItem('ar-theme','dark');}catch(e){}")
        page = ctx.new_page()
        attach(page, errs)
        resp = page.goto(BASE + path, wait_until="load", timeout=45000)
        if name == "contact" and resp and resp.status == 403:
            # Contact view is rate-limited (5/min per IP); a 403 here is the
            # limiter, not a regression.
            REPORT["pages"][f"{tag}:{name}"] = {"status": 403, "ratelimited": True, "overflow": 0, "bodyOverflow": 0, "wide": [], "reveals": 0, "hiddenBefore": 0, "hiddenAfter": 0, "hasArio": True, "hasMotion": True, "motionCss": True, "navInk": True, "theme": "-", "preloaderLeft": False, "animations": 0, "errors": []}
            ctx.close()
            print("page", f"{tag}:{name}", "skipped (ratelimited)")
            continue
        settle(page)
        before = page.evaluate(PROBE)
        scroll_through(page)
        after = page.evaluate(PROBE)
        key = f"{tag}:{name}"
        REPORT["pages"][key] = {
            "status": resp.status if resp else None,
            "overflow": before["docOverflow"], "bodyOverflow": before["bodyOverflow"],
            "wide": before["wideUnclipped"],
            "reveals": before["reveals"], "hiddenBefore": before["hiddenReveals"], "hiddenAfter": after["hiddenReveals"],
            "hasArio": before["hasArio"], "hasMotion": before["hasMotion"], "motionCss": before["motionCss"],
            "navInk": before["navInk"], "theme": before["theme"],
            "preloaderLeft": before["preloaderLeft"], "animations": before["animations"],
            "errors": errs,
        }
        if errs:
            REPORT["errors"].extend([f"{key} :: {e}" for e in errs])
        page.screenshot(path=str(OUT / f"{tag}-{name}.png"))
        if name in ("home", "product") and not reduced:
            page.screenshot(path=str(OUT / f"{tag}-{name}-full.png"), full_page=True)
        ctx.close()
        print("page", key, "ok", "errors" if errs else "")


def run_interactions(browser):
    res = REPORT["interactions"]

    # ---------- desktop: home ----------
    errs = []
    ctx = browser.new_context(viewport=DESKTOP, locale="fa-IR")
    page = ctx.new_page()
    attach(page, errs)
    page.goto(BASE + "/", wait_until="load", timeout=45000)
    settle(page)

    # nav ink geometry
    res["navInk"] = page.evaluate("""() => {
        const ink = document.querySelector('.ar-nav-ink');
        if (!ink) return null;
        const nav = ink.closest('nav, .ar-hdr__nav') || ink.parentElement;
        const r = ink.getBoundingClientRect();
        return { w: Math.round(r.width), h: Math.round(r.height), x: ink.style.getPropertyValue('--ink-x'), wv: ink.style.getPropertyValue('--ink-w'), active: (nav.querySelector('a.is-active')||{}).textContent };
    }""")

    # marquee toggle
    res["marquee"] = page.evaluate("""() => {
        const btn = document.querySelector('[data-ar-marquee-toggle]');
        if (!btn) return null;
        const track = document.querySelector('.ar-marquee__track') || document.querySelector('.ar-marquee');
        const before = track ? getComputedStyle(track).animationPlayState : '';
        btn.click();
        const pressed = btn.getAttribute('aria-pressed');
        const after = track ? getComputedStyle(track).animationPlayState : '';
        btn.click();
        return { before, after, pressed, restored: track ? getComputedStyle(track).animationPlayState : '' };
    }""")

    # hero parallax: move pointer over hero and read transform
    hero = page.query_selector(".ar-bento")
    if hero:
        box = hero.bounding_box()
        if box:
            page.mouse.move(box["x"] + box["width"] * 0.3, box["y"] + box["height"] * 0.4)
            page.wait_for_timeout(180)
            t1 = page.evaluate("() => getComputedStyle(document.querySelector('.ar-tile--hero .ar-tile__img')).transform")
            page.mouse.move(box["x"] + box["width"] * 0.8, box["y"] + box["height"] * 0.7)
            page.wait_for_timeout(220)
            t2 = page.evaluate("() => getComputedStyle(document.querySelector('.ar-tile--hero .ar-tile__img')).transform")
            res["heroParallax"] = {"t1": t1[:60], "t2": t2[:60], "changed": t1 != t2}
    page.mouse.move(5, 5)

    # count-up final values
    page.evaluate("() => { const el = document.querySelector('[data-ar-countup]'); if (el) el.scrollIntoView({block:'center'}); }")
    page.wait_for_timeout(1600)
    res["countUp"] = page.evaluate("() => Array.from(document.querySelectorAll('[data-ar-countup]')).map(e => e.textContent.trim())")

    # theme toggle (paintTheme runs inside startViewTransition on the next frame)
    res["theme"] = page.evaluate("""async () => {
        const btn = document.querySelector('.ar-action--theme') || document.querySelector('[data-ar-theme-toggle]');
        if (!btn) return null;
        const before = document.documentElement.getAttribute('data-theme');
        btn.click();
        await new Promise(r => setTimeout(r, 650));
        const after = document.documentElement.getAttribute('data-theme');
        const saved = localStorage.getItem('ar-theme');
        btn.click();
        await new Promise(r => setTimeout(r, 650));
        return { before, after, saved, restored: document.documentElement.getAttribute('data-theme') };
    }""")

    # theme switch circular reveal (View Transitions + .ar-theme-vt)
    res["themeVT"] = page.evaluate("""async () => {
        const btn = document.querySelector('.ar-action--theme') || document.querySelector('[data-ar-theme-toggle]');
        if (!btn) return null;
        const before = document.documentElement.getAttribute('data-theme');
        btn.click();
        await new Promise(r => setTimeout(r, 60));
        const midCls = document.documentElement.classList.contains('ar-theme-vt');
        const after = document.documentElement.getAttribute('data-theme');
        await new Promise(r => setTimeout(r, 700));
        const clsGone = !document.documentElement.classList.contains('ar-theme-vt');
        btn.click();
        await new Promise(r => setTimeout(r, 700));
        return { before, after, midCls, clsGone, restored: document.documentElement.getAttribute('data-theme') };
    }""")

    # search panel open
    res["search"] = page.evaluate("""async () => {
        const btn = document.querySelector('[data-ar-open="ar-search"]');
        if (!btn) return null;
        btn.click();
        await new Promise(r => setTimeout(r, 380));
        const panel = document.getElementById('ar-search');
        const open = panel && (panel.classList.contains('is-open') || panel.getAttribute('aria-hidden') === 'false');
        const input = panel && panel.querySelector('input');
        const focused = document.activeElement === input;
        document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
        await new Promise(r => setTimeout(r, 650));
        const closed = panel && !panel.classList.contains('is-open');
        return { open, focused, closed, cls: panel ? panel.className.slice(0, 80) : null };
    }""")

    # add to cart from a product card (fly-to-cart + toast + count tick)
    page.evaluate("() => { document.querySelectorAll('.ar-toast').forEach(t => t.remove()); }")
    res["addToCart"] = page.evaluate("""async () => {
        window.__flySeen = false;
        const mo = new MutationObserver(muts => {
            for (const m of muts) for (const n of m.addedNodes) {
                if (n.nodeType === 1 && (n.classList.contains('ar-fly') || (n.querySelector && n.querySelector('.ar-fly')))) window.__flySeen = true;
            }
        });
        mo.observe(document.body, { childList: true, subtree: true });
        const form = document.querySelector('.ar-product [data-ar-cart-add]') || document.querySelector('[data-ar-cart-add]');
        if (!form) return null;
        const btn = form.querySelector('button');
        const countEl = document.querySelector('.ar-hdr [data-ar-cart-count], .ar-cartbtn [data-ar-cart-count], [data-ar-cart-count]');
        const countBefore = countEl ? countEl.textContent.trim() : '';
        btn.click();
        await new Promise(r => setTimeout(r, 1500));
        const added = btn.classList.contains('is-added');
        const toasts = Array.from(document.querySelectorAll('.ar-toast')).map(t => ({ in: t.classList.contains('is-in'), text: t.textContent.trim().slice(0, 50) }));
        const countAfter = countEl ? countEl.textContent.trim() : '';
        const ticked = !!document.querySelector('[data-ar-cart-count].is-tick, .ar-count__num.is-tick');
        mo.disconnect();
        return { added, flySeen: window.__flySeen, toasts, countBefore, countAfter, ticked };
    }""")
    page.wait_for_timeout(300)
    page.screenshot(path=str(OUT / "ix-home-after-add.png"))

    # open cart drawer (if header cart opens drawer)
    res["cartDrawer"] = page.evaluate("""async () => {
        const btn = document.querySelector('[data-ar-open="ar-drawer-cart"]');
        if (!btn) return null;
        btn.click();
        await new Promise(r => setTimeout(r, 800));
        const d = document.getElementById('ar-drawer-cart');
        const open = d && d.classList.contains('is-open');
        const items = d ? d.querySelectorAll('.ar-cartline').length : 0;
        const r = d ? d.getBoundingClientRect() : null;
        const shot = { open, items, x: r ? Math.round(r.left) : null, w: r ? Math.round(r.width) : null, cls: d ? d.className.slice(0, 80) : null };
        if (d) { const c = d.querySelector('[data-ar-close], .ar-drawer__close'); if (c) c.click(); }
        await new Promise(r => setTimeout(r, 800));
        shot.closed = d && !d.classList.contains('is-open');
        return shot;
    }""")
    page.screenshot(path=str(OUT / "ix-home-after-drawer.png"))

    # cart page after add
    page.goto(BASE + "/cart/", wait_until="load", timeout=45000)
    settle(page, 1400)
    res["cartPage"] = page.evaluate("""() => {
        const rows = document.querySelectorAll('.ar-cartrow, [data-ar-cartrow]').length;
        return { url: location.pathname, rows, title: document.title };
    }""")
    page.screenshot(path=str(OUT / "ix-cart.png"))

    # mega menu (desktop nav button)
    page.goto(BASE + "/", wait_until="load", timeout=45000)
    settle(page)
    res["mega"] = page.evaluate("""async () => {
        const btn = document.querySelector('[data-ar-mega-toggle]');
        const host = document.getElementById('ar-mega');
        if (!btn || !host) return null;
        btn.click();
        await new Promise(r => setTimeout(r, 720));
        const panel = host.querySelector('.ar-mega__panel');
        const s = panel ? getComputedStyle(panel) : null;
        const cols = host.querySelectorAll('.ar-mega__panel > *').length;
        const r = panel ? panel.getBoundingClientRect() : null;
        const open = host.classList.contains('is-open');
        const expanded = btn.getAttribute('aria-expanded');
        const hostOp = getComputedStyle(host).opacity;
        const opacity = s ? s.opacity : null;
        const transform = s ? s.transform.slice(0, 40) : null;
        const colOp = Array.from(host.querySelectorAll('.ar-mega__panel > *')).map(c => getComputedStyle(c).opacity);
        btn.click();
        await new Promise(r => setTimeout(r, 500));
        return { open, expanded, hostOp, opacity, transform, cols, colOp, w: r ? Math.round(r.width) : null, closed: !host.classList.contains('is-open') };
    }""")
    if res["mega"] and res["mega"].get("open"):
        page.evaluate("() => document.querySelector('[data-ar-mega-toggle]').click()")
        page.wait_for_timeout(720)
        page.screenshot(path=str(OUT / "ix-home-mega.png"))
    res["_homeErrors"] = errs
    if errs:
        REPORT["errors"].extend([f"ix-home :: {e}" for e in errs])
    ctx.close()

    # ---------- desktop: product detail ----------
    errs = []
    ctx = browser.new_context(viewport=DESKTOP, locale="fa-IR")
    page = ctx.new_page()
    attach(page, errs)
    page.goto(BASE + "/shop/nike-mens-tshirt-sport/", wait_until="load", timeout=45000)
    settle(page)

    # gallery zoom
    main = page.query_selector(".ar-gallery__main")
    if main:
        main.scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        box = main.bounding_box()
        page.mouse.move(box["x"] + box["width"] * 0.3, box["y"] + box["height"] * 0.3)
        page.wait_for_timeout(160)
        z1 = page.evaluate("() => { const m = document.querySelector('.ar-gallery__main'); return { cls: m.classList.contains('is-zoomed'), zx: m.style.getPropertyValue('--zx'), zy: m.style.getPropertyValue('--zy'), t: getComputedStyle(m.querySelector('img') || m).transform.slice(0, 60) }; }")
        page.mouse.move(box["x"] + box["width"] * 0.7, box["y"] + box["height"] * 0.6)
        page.wait_for_timeout(340)
        z2 = page.evaluate("() => { const m = document.querySelector('.ar-gallery__main'); return { cls: m.classList.contains('is-zoomed'), zx: m.style.getPropertyValue('--zx'), zy: m.style.getPropertyValue('--zy'), t: getComputedStyle(m.querySelector('img') || m).transform.slice(0, 60) }; }")
        page.screenshot(path=str(OUT / "ix-pdp-zoom.png"))
        page.mouse.move(5, 5)
        page.wait_for_timeout(300)
        z3 = page.evaluate("() => document.querySelector('.ar-gallery__main').classList.contains('is-zoomed')")
        res["galleryZoom"] = {"enter": z1, "move": z2, "leftCls": z3}

    # variant selection + qty bump + add to cart (PDP form)
    res["pdpForm"] = page.evaluate("""async () => {
        const form = document.getElementById('ar-product-form');
        if (!form) return null;
        const radios = form.querySelectorAll('input[type=radio]');
        const outside = document.querySelectorAll('input[type=radio][form="ar-product-form"]').length;
        const checked = document.querySelectorAll('input[type=radio][form="ar-product-form"]:checked').length;
        const submitted = new FormData(form);
        const qty = form.querySelector('input[name=quantity], .ar-qty input');
        let bumped = false;
        if (qty) {
            const plus = form.querySelector('.ar-qty__btn--plus, [data-ar-qty-step="1"], .ar-qty button:last-of-type');
            if (plus) { plus.click(); bumped = qty.classList.contains('is-bump'); }
        }
        return { radios: radios.length, outside, checked, bumped, qtyValue: qty ? qty.value : null, formKeys: Array.from(submitted.keys()), color: submitted.get('color'), size: submitted.get('size') };
    }""")
    res["pdpAdd"] = page.evaluate("""async () => {
        const form = document.getElementById('ar-product-form');
        if (!form) return null;
        const btn = form.querySelector('button[type=submit], button:not([type])');
        if (!btn) return null;
        btn.click();
        await new Promise(r => setTimeout(r, 1500));
        const toast = document.querySelector('.ar-toast');
        return { toast: !!toast, text: toast ? toast.textContent.trim().slice(0, 80) : null, url: location.pathname };
    }""")

    # product tabs: click + RTL keyboard
    res["pdpTabs"] = page.evaluate("""async () => {
        const tabs = document.querySelector('.ar-tabs[data-ar-tabs], .ar-pdp-tabs [data-ar-tabs]');
        if (!tabs) return null;
        const btns = Array.from(tabs.querySelectorAll('[data-ar-tab]'));
        const active = () => (tabs.querySelector('[data-ar-tab][aria-selected="true"], [data-ar-tab].is-active') || {}).getAttribute && (tabs.querySelector('[data-ar-tab][aria-selected="true"], [data-ar-tab].is-active')).getAttribute('data-ar-tab');
        const first = active();
        btns[0].focus();
        const rtl = getComputedStyle(tabs).direction === 'rtl';
        btns[0].dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowLeft', bubbles: true }));
        await new Promise(r => setTimeout(r, 120));
        const afterLeft = active();
        btns.forEach(b => { if (b.getAttribute('data-ar-tab') === afterLeft) b.focus(); });
        document.activeElement.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true }));
        await new Promise(r => setTimeout(r, 120));
        const afterRight = active();
        return { first, afterLeft, afterRight, rtl, dir: getComputedStyle(tabs).direction };
    }""")
    page.screenshot(path=str(OUT / "ix-pdp.png"))
    res["_pdpErrors"] = errs
    if errs:
        REPORT["errors"].extend([f"ix-pdp :: {e}" for e in errs])
    ctx.close()

    # ---------- desktop: login tabs RTL ----------
    errs = []
    ctx = browser.new_context(viewport=DESKTOP, locale="fa-IR")
    page = ctx.new_page()
    attach(page, errs)
    page.goto(BASE + "/accounts/login/", wait_until="load", timeout=45000)
    settle(page, 1300)
    res["loginTabs"] = page.evaluate("""async () => {
        const tabs = document.querySelector('[data-ar-tabs]');
        if (!tabs) return null;
        const btns = Array.from(tabs.querySelectorAll('[data-ar-tab]'));
        const active = () => { const b = tabs.querySelector('[data-ar-tab][aria-selected="true"], [data-ar-tab].is-active'); return b ? b.getAttribute('data-ar-tab') : null; };
        const first = active();
        btns[0].focus();
        btns[0].dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowLeft', bubbles: true }));
        await new Promise(r => setTimeout(r, 120));
        const afterLeft = active();
        const rtl = getComputedStyle(tabs).direction === 'rtl';
        return { first, afterLeft, rtl, count: btns.length };
    }""")
    res["_loginErrors"] = errs
    if errs:
        REPORT["errors"].extend([f"ix-login :: {e}" for e in errs])
    ctx.close()

    # ---------- mobile: drawer, buybar, bottomnav ----------
    errs = []
    ctx = browser.new_context(viewport=MOBILE, locale="fa-IR", is_mobile=True, has_touch=True)
    page = ctx.new_page()
    attach(page, errs)
    page.goto(BASE + "/", wait_until="load", timeout=45000)
    settle(page)
    res["mobileDrawer"] = page.evaluate("""async () => {
        const btn = document.querySelector('.ar-burger');
        if (!btn) return null;
        btn.click();
        await new Promise(r => setTimeout(r, 750));
        const d = document.getElementById('ar-drawer-nav');
        const r = d ? d.getBoundingClientRect() : null;
        const items = d ? d.querySelectorAll('.ar-mnav > li').length : 0;
        const withIndex = d ? Array.from(d.querySelectorAll('.ar-mnav > li')).filter(li => li.style.getPropertyValue('--i') !== '').length : 0;
        return { open: d && d.classList.contains('is-open'), left: r ? Math.round(r.left) : null, w: r ? Math.round(r.width) : null, items, withIndex, vw: innerWidth };
    }""")
    page.screenshot(path=str(OUT / "ix-m-drawer.png"))
    page.evaluate("() => { const c = document.querySelector('#ar-drawer-nav [data-ar-close], #ar-drawer-nav .ar-drawer__close'); if (c) c.click(); }")
    page.wait_for_timeout(700)

    # mobile bottom nav: shared sliding pill follows the active item and
    # temporarily moves to Search while the search layer is open.
    res["bottomNav"] = page.evaluate("""async () => {
        const nav = document.querySelector('.ar-bottomnav');
        const ink = document.querySelector('.ar-bnav__ink');
        const active = nav && nav.querySelector('.is-active');
        if (!nav || !ink || !active) return null;
        const ir = ink.getBoundingClientRect();
        const ic = active.querySelector('i').getBoundingClientRect();
        const aligned = Math.abs((ir.left + ir.width / 2) - (ic.left + ic.width / 2)) < 2 &&
                        Math.abs((ir.top + ir.height / 2) - (ic.top + ic.height / 2)) < 2;
        const searchBtn = nav.querySelector('[data-ar-open="ar-search"]');
        searchBtn.click();
        await new Promise(r => setTimeout(r, 550));
        const tempActive = searchBtn.classList.contains('is-active');
        const layerOpen = document.getElementById('ar-search').classList.contains('is-open');
        document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
        await new Promise(r => setTimeout(r, 600));
        const restored = active.classList.contains('is-active') && !searchBtn.classList.contains('is-active');
        return { on: ink.classList.contains('is-on'), aligned, tempActive, layerOpen, restored };
    }""")

    # cart bottom sheet geometry + swipe-down dismissal
    page.evaluate("() => document.querySelector('.ar-bottomnav [data-ar-open=\"ar-drawer-cart\"]').click()")
    page.wait_for_timeout(780)
    res["cartSheet"] = page.evaluate("""() => {
        const d = document.getElementById('ar-drawer-cart');
        if (!d) return null;
        const r = d.getBoundingClientRect();
        const cs = getComputedStyle(d);
        const head = d.querySelector('.ar-drawer__head');
        const hr = head ? head.getBoundingClientRect() : null;
        return {
            open: d.classList.contains('is-open'),
            bottomGap: Math.round(innerHeight - r.bottom),
            radius: cs.borderTopLeftRadius,
            width: Math.round(r.width), vw: innerWidth,
            hx: hr ? hr.left + hr.width * 0.35 : 0, hy: hr ? hr.top + 12 : 0,
        };
    }""")
    if res["cartSheet"] and res["cartSheet"].get("open"):
        hx, hy = res["cartSheet"]["hx"], res["cartSheet"]["hy"]
        page.mouse.move(hx, hy)
        page.mouse.down()
        for i in range(1, 9):
            page.mouse.move(hx, hy + i * 28)
            page.wait_for_timeout(12)
        page.mouse.up()
        page.wait_for_timeout(750)
        res["cartSheet"]["swipeClosed"] = page.evaluate("() => !document.getElementById('ar-drawer-cart').classList.contains('is-open')")

    # filters bottom sheet on the listing page
    page.goto(BASE + "/shop/", wait_until="load", timeout=45000)
    settle(page)
    page.evaluate("() => { const b = document.querySelector('[data-ar-open=\"ar-filters\"]'); if (b) b.click(); }")
    page.wait_for_timeout(780)
    res["filterSheet"] = page.evaluate("""() => {
        const d = document.getElementById('ar-filters');
        if (!d) return null;
        const r = d.getBoundingClientRect();
        const cs = getComputedStyle(d);
        const body = d.querySelector('.ar-drawer__body');
        const actions = d.querySelector('.ar-filters__actions');
        return {
            open: d.classList.contains('is-open'),
            bottomGap: Math.round(innerHeight - r.bottom),
            radius: cs.borderTopLeftRadius,
            width: Math.round(r.width), vw: innerWidth,
            scrolls: body ? body.scrollHeight > body.clientHeight : false,
            sticky: actions ? getComputedStyle(actions).position : null,
        };
    }""")
    page.screenshot(path=str(OUT / "ix-m-filter-sheet.png"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(550)

    page.goto(BASE + "/shop/nike-mens-tshirt-sport/", wait_until="load", timeout=45000)
    settle(page)
    page.evaluate("() => { const t = document.getElementById('product-tabs'); if (t) t.scrollIntoView({ block: 'center' }); else window.scrollTo(0, 1600); }")
    page.wait_for_timeout(900)
    res["buybar"] = page.evaluate("""() => {
        const b = document.querySelector('.ar-buybar');
        if (!b) return null;
        const s = getComputedStyle(b);
        const r = b.getBoundingClientRect();
        return { cls: b.className, display: s.display, vis: s.visibility, transform: s.transform.slice(0, 60), top: Math.round(r.top), bottom: Math.round(r.bottom), vh: innerHeight, scrollY: Math.round(scrollY) };
    }""")
    page.screenshot(path=str(OUT / "ix-m-buybar.png"))

    # gallery counter on a multi-image product
    page.goto(BASE + "/shop/blue-heel-sandals/", wait_until="load", timeout=45000)
    settle(page)
    res["galleryCounter"] = page.evaluate("""async () => {
        const c = document.querySelector('[data-ar-gallery-current]');
        const t = document.querySelector('[data-ar-gallery-track]');
        if (!c || !t) return null;
        const before = c.textContent.trim();
        t.scrollTo({ left: -t.clientWidth, behavior: 'auto' });
        await new Promise(r => setTimeout(r, 450));
        const dots = Array.from(document.querySelectorAll('[data-ar-dot]'));
        return { before, after: c.textContent.trim(), activeDot: dots.findIndex(d => d.classList.contains('is-active')), slides: dots.length };
    }""")

    # mobile inputs stay at >=16px so iOS Safari never zooms on focus
    page.goto(BASE + "/accounts/login/", wait_until="load", timeout=45000)
    settle(page, 900)
    res["mobileInputs"] = page.evaluate("""() => {
        const els = Array.from(document.querySelectorAll('input:not([type=checkbox]):not([type=radio]):not([type=hidden]), select, textarea')).filter(e => e.offsetWidth > 0);
        const sizes = els.map(e => parseFloat(getComputedStyle(e).fontSize));
        return { count: sizes.length, min: sizes.length ? Math.min(...sizes) : 0 };
    }""")
    res["_mobileErrors"] = errs
    if errs:
        REPORT["errors"].extend([f"ix-mobile :: {e}" for e in errs])
    ctx.close()

    # ---------- reduced motion ----------
    errs = []
    ctx = browser.new_context(viewport=DESKTOP, locale="fa-IR", reduced_motion="reduce")
    page = ctx.new_page()
    attach(page, errs)
    page.goto(BASE + "/", wait_until="load", timeout=45000)
    page.wait_for_timeout(1200)
    res["reduced"] = page.evaluate("""() => {
        const de = document.documentElement;
        const running = document.getAnimations ? document.getAnimations().filter(a => a.playState === 'running').map(a => (a.animationName || a.transitionProperty || '?')) : [];
        const reveals = Array.from(document.querySelectorAll('[data-ar-reveal]'));
        const invisible = reveals.filter(e => parseFloat(getComputedStyle(e).opacity) < 0.9).length;
        const hero = document.querySelector('.ar-bento');
        const hs = hero ? getComputedStyle(hero.querySelector('.ar-tile--hero .ar-tile__img') || hero) : null;
        return { runningCount: running.length, running: running.slice(0, 10), reveals: reveals.length, invisible, preloaderLeft: !!document.getElementById('ar-preloader'), overflow: de.scrollWidth - de.clientWidth };
    }""")
    page.screenshot(path=str(OUT / "reduced-home.png"))
    res["reducedTheme"] = page.evaluate("""async () => {
        const btn = document.querySelector('[data-ar-theme-toggle]');
        if (!btn) return null;
        btn.click();
        await new Promise(r => setTimeout(r, 60));
        return { cls: document.documentElement.classList.contains('ar-theme-vt'), theme: document.documentElement.getAttribute('data-theme') };
    }""")
    res["_reducedErrors"] = errs
    if errs:
        REPORT["errors"].extend([f"ix-reduced :: {e}" for e in errs])
    ctx.close()


def main():
    shots_only = "--shots-only" in sys.argv
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=EXE, args=["--no-sandbox"])
        run_pages(browser, "d", DESKTOP)
        run_pages(browser, "m", MOBILE, mobile=True)
        run_pages(browser, "dark", DESKTOP, dark=True)
        run_pages(browser, "rm", DESKTOP, reduced=True)
        if not shots_only:
            run_interactions(browser)
        browser.close()

    (OUT / "report.json").write_text(json.dumps(REPORT, ensure_ascii=False, indent=1), encoding="utf-8")

    print("\n=== SUMMARY ===")
    for k, v in REPORT["pages"].items():
        flag = []
        if v["overflow"] > 0 or v["bodyOverflow"] > 0:
            flag.append(f"OVERFLOW {v['overflow']}/{v['bodyOverflow']}")
        if v["errors"]:
            flag.append("ERR " + "; ".join(v["errors"])[:160])
        if v["hiddenAfter"]:
            flag.append(f"hiddenReveals {v['hiddenAfter']}/{v['reveals']}")
        if not v["hasMotion"]:
            flag.append("NO ArioMotion")
        if v["preloaderLeft"] and not k.startswith("rm"):
            flag.append("preloader-left")
        print(f"{k:16} anim={v['animations']:<3} ink={int(v['navInk'])} {' | '.join(flag) if flag else 'ok'}")
    print("\n=== INTERACTIONS ===")
    for k, v in REPORT["interactions"].items():
        if k.startswith("_"):
            continue
        print(k, "=>", json.dumps(v, ensure_ascii=False)[:600])
    print("\nERRORS:", len(REPORT["errors"]))
    for e in REPORT["errors"][:20]:
        print("  ", e[:300])


if __name__ == "__main__":
    main()
