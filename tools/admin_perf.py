"""Admin render-cost probe: blur layers, filters, animations, scroll frame timing.

Usage: DB_ENGINE=sqlite3 python tools/admin_perf.py [--label before]
Needs a local server on :8011 and a superuser named Admin.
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
from Products_Module.models import Product  # noqa: E402

BASE = "http://127.0.0.1:8011"
LABEL = "run"
for i, a in enumerate(sys.argv):
    if a == "--label" and i + 1 < len(sys.argv):
        LABEL = sys.argv[i + 1]

EXE = os.path.expanduser("~/AppData/Local/ms-playwright/chromium-1248/chrome-win64/chrome.exe")
OUT = ROOT / "_shots" / "admin_perf"
OUT.mkdir(parents=True, exist_ok=True)

admin = get_user_model().objects.filter(is_superuser=True).order_by("id").first()
session = SessionStore()
session["_auth_user_id"] = str(admin.pk)
session["_auth_user_backend"] = "django.contrib.auth.backends.ModelBackend"
session["_auth_user_hash"] = admin.get_session_auth_hash()
session.create()
SESSION_KEY = session.session_key
pid = Product.objects.order_by("id").first().pk

PAGES = [
    ("dashboard", "/admin/"),
    ("products", "/admin/Products_Module/product/"),
    ("product_form", f"/admin/Products_Module/product/{pid}/change/"),
]

PROBE = r"""() => {
    const vis = (el) => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'; };
    let blurred = 0, blurArea = 0, filtered = 0, shadows = 0, masks = 0, blends = 0;
    const blurSel = {};
    for (const el of document.querySelectorAll('body *')) {
        const cs = getComputedStyle(el);
        if (!vis(el)) continue;
        const bf = cs.backdropFilter || cs.webkitBackdropFilter;
        if (bf && bf !== 'none') {
            blurred++;
            const r = el.getBoundingClientRect();
            blurArea += r.width * r.height;
            const key = el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).slice(0, 2).join('.') : '');
            blurSel[key] = (blurSel[key] || 0) + 1;
        }
        if (cs.filter && cs.filter !== 'none') filtered++;
        if (cs.boxShadow && cs.boxShadow !== 'none') shadows++;
        if (cs.maskImage && cs.maskImage !== 'none') masks++;
        if (cs.mixBlendMode && cs.mixBlendMode !== 'normal') blends++;
    }
    const anims = document.getAnimations().filter(a => a.playState === 'running');
    return {
        nodes: document.querySelectorAll('body *').length,
        blurred, blurAreaMP: +(blurArea / 1e6).toFixed(1), blurTop: Object.entries(blurSel).sort((a, b) => b[1] - a[1]).slice(0, 12),
        filtered, shadows, masks, blends,
        runningAnims: anims.length,
        animNames: [...new Set(anims.map(a => (a.animationName || a.transitionProperty || '?')))].slice(0, 12),
        docHeight: document.documentElement.scrollHeight,
    };
}"""

SCROLL = r"""async () => {
    const doc = document.scrollingElement || document.documentElement;
    const max = Math.max(0, doc.scrollHeight - window.innerHeight);
    doc.scrollTop = 0;
    await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
    const deltas = [];
    const start = performance.now();
    let last = start;
    const dur = 2200;
    await new Promise(resolve => {
        function step(now) {
            const t = Math.min(1, (now - start) / dur);
            // ease in-out
            const e = t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
            doc.scrollTop = Math.round(max * e);
            deltas.push(now - last);
            last = now;
            if (t < 1) requestAnimationFrame(step); else resolve();
        }
        requestAnimationFrame(step);
    });
    deltas.shift(); deltas.shift();
    const sorted = [...deltas].sort((a, b) => a - b);
    const avg = deltas.reduce((a, b) => a + b, 0) / Math.max(1, deltas.length);
    const p95 = sorted[Math.floor(sorted.length * 0.95)] || 0;
    const dropped = deltas.filter(d => d > 25).length;
    const long = deltas.filter(d => d > 50).length;
    return { frames: deltas.length, fps: +(1000 / avg).toFixed(1), avgMs: +avg.toFixed(1), p95Ms: +p95.toFixed(1), dropped, long, maxMs: +Math.max(...deltas).toFixed(1) };
}"""

REPORT = {"label": LABEL, "pages": {}}


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=EXE, headless=True)
        for mobile in (False, True):
            for theme in ("light", "dark"):
                tag = ("m" if mobile else "d") + "-" + theme
                ctx = browser.new_context(
                    viewport={"width": 390, "height": 844} if mobile else {"width": 1440, "height": 900},
                    device_scale_factor=2 if mobile else 1,
                    has_touch=mobile,
                    is_mobile=mobile,
                    locale="fa-IR",
                )
                ctx.add_cookies([{"name": "sessionid", "value": SESSION_KEY, "url": BASE, "httpOnly": True, "sameSite": "Lax"}])
                ctx.add_init_script("try { localStorage.setItem('ario-admin-theme', %s); } catch(e) {}" % json.dumps(theme))
                page = ctx.new_page()
                cdp = ctx.new_cdp_session(page)
                cdp.send("Performance.enable")
                for name, path in PAGES:
                    page.goto(BASE + path, wait_until="networkidle", timeout=30000)
                    page.wait_for_timeout(600)
                    probe = page.evaluate(PROBE)
                    # scroll frame timing (desktop + mobile)
                    cdp.send("Performance.getMetrics")
                    scroll = page.evaluate(SCROLL)
                    metrics = {m["name"]: m["value"] for m in cdp.send("Performance.getMetrics")["metrics"]}
                    page.wait_for_timeout(120)
                    metrics2 = {m["name"]: m["value"] for m in cdp.send("Performance.getMetrics")["metrics"]}
                    scroll["taskMs"] = round((metrics2.get("TaskDuration", 0) - metrics.get("TaskDuration", 0)) * 1000)
                    scroll["layoutCount"] = int(metrics2.get("LayoutCount", 0) - metrics.get("LayoutCount", 0))
                    scroll["styleRecalc"] = int(metrics2.get("RecalcStyleCount", 0) - metrics.get("RecalcStyleCount", 0))
                    REPORT["pages"].setdefault(tag, {})[name] = {"probe": probe, "scroll": scroll}
                ctx.close()
        browser.close()


if __name__ == "__main__":
    run()
    (OUT / f"{LABEL}.json").write_text(json.dumps(REPORT, ensure_ascii=False, indent=1), encoding="utf-8")
    for tag, pages in REPORT["pages"].items():
        print("==", tag)
        for name, d in pages.items():
            pr, sc = d["probe"], d["scroll"]
            print(f"  {name:12s} nodes={pr['nodes']:4d} blurred={pr['blurred']:3d} ({pr['blurAreaMP']:6.1f} Mpx) filtered={pr['filtered']:2d} shadows={pr['shadows']:3d} masks={pr['masks']:3d} anims={pr['runningAnims']:2d} | fps={sc['fps']:5.1f} avg={sc['avgMs']:5.1f}ms p95={sc['p95Ms']:6.1f} dropped={sc['dropped']:2d} long={sc['long']:2d} task={sc['taskMs']:4d}ms")
            if name == "dashboard" or name == "product_form":
                print("      blurTop:", pr["blurTop"][:6], "anims:", pr["animNames"][:6])
