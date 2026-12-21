"""Browser-level audit (accessibility via axe-core, UI/UX, Core Web Vitals).

Usage: python tools/benchmark/browser_audit.py <label> [--shots]
Requires: playwright + chromium, tools/benchmark/vendor/axe.min.js
"""
import json
import os
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "tools" / "benchmark" / "results"
SHOTS = ROOT / "tools" / "benchmark" / "shots"
AXE = (ROOT / "tools" / "benchmark" / "vendor" / "axe.min.js").read_text(encoding="utf-8")
BASE = os.environ.get("AUDIT_BASE", "http://127.0.0.1:8000")
LABEL = sys.argv[1] if len(sys.argv) > 1 else "baseline"
DO_SHOTS = "--shots" in sys.argv

PAGES = {
    "home": "/",
    "shop": "/shop/",
    "product": "/shop/men-cotton-shorts/",
    "category": "/shop/category/sunglasses/",
    "login": "/accounts/login/",
    "cart": "/cart/",
    "about": "/About_us/",
    "contact": "/Contact_us/",
}
VIEWPORTS = {
    "desktop": {"width": 1440, "height": 900},
    "mobile": {"width": 390, "height": 844},
}

INIT_SCRIPT = """
window.__perf = {lcp: 0, cls: 0, longtasks: [], shifts: []};
try {
  new PerformanceObserver((l) => {
    for (const e of l.getEntries()) { window.__perf.lcp = e.startTime; window.__perf.lcpEl = (e.element && e.element.tagName) || ''; }
  }).observe({type: 'largest-contentful-paint', buffered: true});
} catch (e) {}
try {
  new PerformanceObserver((l) => {
    for (const e of l.getEntries()) {
      if (!e.hadRecentInput) { window.__perf.cls += e.value; window.__perf.shifts.push({v: e.value, t: e.startTime}); }
    }
  }).observe({type: 'layout-shift', buffered: true});
} catch (e) {}
try {
  new PerformanceObserver((l) => {
    for (const e of l.getEntries()) { window.__perf.longtasks.push({start: e.startTime, dur: e.duration}); }
  }).observe({type: 'longtask', buffered: true});
} catch (e) {}
"""

COLLECT_JS = r"""
() => {
  const perf = window.__perf || {};
  const nav = performance.getEntriesByType('navigation')[0] || {};
  const res = performance.getEntriesByType('resource');
  const byType = {};
  let transfer = 0;
  for (const r of res) {
    let t = r.initiatorType || 'other';
    if (/\.(css)(\?|$)/.test(r.name)) t = 'css';
    else if (/\.(js)(\?|$)/.test(r.name)) t = 'js';
    else if (/\.(png|jpe?g|webp|gif|svg|avif|ico)(\?|$)/.test(r.name)) t = 'img';
    else if (/\.(woff2?|ttf|otf|eot)(\?|$)/.test(r.name)) t = 'font';
    byType[t] = byType[t] || {count: 0, transfer: 0, decoded: 0};
    byType[t].count++;
    byType[t].transfer += r.transferSize || 0;
    byType[t].decoded += r.decodedBodySize || 0;
    transfer += r.transferSize || 0;
  }
  const imgs = Array.from(document.images);
  const brokenImgs = imgs.filter(i => i.complete && i.naturalWidth === 0).map(i => i.currentSrc || i.src);
  const imgsNoAlt = imgs.filter(i => !i.hasAttribute('alt')).map(i => (i.currentSrc || i.src).slice(-60));
  const docW = document.documentElement.scrollWidth;
  const winW = window.innerWidth;
  const overflowing = [];
  if (docW > winW + 1) {
    for (const el of document.querySelectorAll('body *')) {
      const r = el.getBoundingClientRect();
      if (r.width > 0 && r.right > winW + 2 && getComputedStyle(el).position !== 'fixed') {
        overflowing.push({tag: el.tagName, cls: (el.className && el.className.toString ? el.className.toString() : '').slice(0, 60), right: Math.round(r.right), w: Math.round(r.width)});
        if (overflowing.length >= 12) break;
      }
    }
  }
  const smallTap = [];
  for (const el of document.querySelectorAll('a[href], button, input[type=submit], [role=button]')) {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    if (r.width === 0 || r.height === 0 || cs.visibility === 'hidden' || cs.display === 'none') continue;
    if (r.width < 32 || r.height < 32) {
      smallTap.push({tag: el.tagName, text: (el.innerText || el.getAttribute('aria-label') || '').trim().slice(0, 30), w: Math.round(r.width), h: Math.round(r.height)});
    }
  }
  const tinyText = [];
  for (const el of document.querySelectorAll('p, span, a, li, div')) {
    if (!el.childNodes.length || !Array.from(el.childNodes).some(n => n.nodeType === 3 && n.textContent.trim())) continue;
    const cs = getComputedStyle(el);
    const fs = parseFloat(cs.fontSize);
    const r = el.getBoundingClientRect();
    if (r.width > 0 && r.height > 0 && fs < 11) {
      tinyText.push({text: el.textContent.trim().slice(0, 30), fs: fs});
      if (tinyText.length >= 10) break;
    }
  }
  return {
    ttfb: Math.round(nav.responseStart || 0),
    domContentLoaded: Math.round(nav.domContentLoadedEventEnd || 0),
    load: Math.round(nav.loadEventEnd || 0),
    lcp: Math.round(perf.lcp || 0),
    lcpEl: perf.lcpEl || '',
    cls: Math.round((perf.cls || 0) * 10000) / 10000,
    longTasks: (perf.longtasks || []).length,
    longTaskTotal: Math.round((perf.longtasks || []).reduce((a, b) => a + b.dur, 0)),
    resourceCount: res.length,
    transferBytes: transfer,
    byType,
    domNodes: document.getElementsByTagName('*').length,
    docWidth: docW,
    winWidth: winW,
    horizontalOverflow: docW > winW + 1,
    overflowing: overflowing,
    brokenImages: brokenImgs,
    imagesNoAlt: imgsNoAlt,
    imagesTotal: imgs.length,
    smallTapCount: smallTap.length,
    smallTapSamples: smallTap.slice(0, 8),
    tinyTextCount: tinyText.length,
    tinyTextSamples: tinyText.slice(0, 5),
    htmlBytes: document.documentElement.outerHTML.length,
    h1Count: document.querySelectorAll('h1').length,
    title: document.title,
    hasSkipLink: !!document.querySelector('a[href="#main"], .ar-skip'),
  };
}
"""


def run_axe(page):
    try:
        # Inline script injection is blocked by the site's own CSP on the main
        # page, so axe runs on a separate CSP-bypassed page with the same URL.
        url = page.url
        actx = page.context.browser.new_context(viewport=page.viewport_size, bypass_csp=True, locale="fa-IR")
        apage = actx.new_page()
        apage.goto(url, wait_until="load", timeout=60000)
        apage.wait_for_timeout(2200)
        apage.add_script_tag(content=AXE)
        res = apage.evaluate("""async () => {
            const r = await axe.run(document, {resultTypes: ['violations']});
            return r.violations.map(v => ({
                id: v.id, impact: v.impact, help: v.help, helpUrl: v.helpUrl,
                nodes: v.nodes.length,
                targets: v.nodes.slice(0, 5).map(n => (n.target || []).join(' ')),
                summaries: v.nodes.slice(0, 3).map(n => (n.failureSummary || '').slice(0, 200)),
            }));
        }""")
        actx.close()
        return res
    except Exception as e:  # noqa
        try:
            actx.close()
        except Exception:
            pass
        return [{"id": "axe-error", "impact": "error", "help": str(e)[:200], "nodes": 0, "targets": [], "summaries": []}]


def main():
    RES.mkdir(parents=True, exist_ok=True)
    shot_dir = SHOTS / LABEL
    if DO_SHOTS:
        shot_dir.mkdir(parents=True, exist_ok=True)
    out = {"label": LABEL, "base": BASE, "pages": {}, "summary": {}}

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, channel="chrome")
        for vp_name, vp in VIEWPORTS.items():
            ctx = browser.new_context(viewport=vp, device_scale_factor=1, locale="fa-IR", ignore_https_errors=True)
            ctx.add_init_script(INIT_SCRIPT)
            for name, path in PAGES.items():
                page = ctx.new_page()
                try:
                    cdp = ctx.new_cdp_session(page)
                    cdp.send("Network.enable")
                    cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
                except Exception:
                    pass
                console_errors, page_errors, failed_reqs, bad_responses = [], [], [], []
                page.on("console", lambda m: console_errors.append(m.text[:200]) if m.type == "error" else None)
                page.on("pageerror", lambda e: page_errors.append(str(e)[:200]))
                page.on("requestfailed", lambda r: failed_reqs.append({"url": r.url[:120], "err": r.failure}))
                page.on("response", lambda r: bad_responses.append({"url": r.url[:120], "status": r.status}) if r.status >= 400 else None)
                url = BASE + path
                try:
                    page.goto(url, wait_until="load", timeout=60000)
                    page.wait_for_timeout(2500)
                    # settle: wait for preloader to be gone if any
                    try:
                        page.wait_for_function("() => !document.documentElement.classList.contains('is-preloading')", timeout=7000)
                    except Exception:
                        pass
                    page.wait_for_timeout(400)
                    metrics = page.evaluate(COLLECT_JS)
                    axe = run_axe(page)
                    # focus visibility: tab through first 6 focusable elements
                    focus_info = []
                    try:
                        page.keyboard.press("Tab")
                        for _ in range(6):
                            focused = page.evaluate("""() => { const a = document.activeElement; if (!a) return null; const cs = getComputedStyle(a); return {tag: a.tagName, text: (a.innerText || a.getAttribute('aria-label') || a.id || '').trim().slice(0, 30), outline: cs.outlineStyle + ' ' + cs.outlineWidth, boxShadow: cs.boxShadow !== 'none'}; }""")
                            if focused:
                                focus_info.append(focused)
                            page.keyboard.press("Tab")
                    except Exception:
                        pass
                    if DO_SHOTS and name in ("home", "shop", "product", "login", "cart", "category", "contact", "about"):
                        page.evaluate("window.scrollTo(0, 0)")
                        page.wait_for_timeout(300)
                        page.screenshot(path=str(shot_dir / f"{name}_{vp_name}.png"), full_page=(vp_name == "desktop" and name in ("home", "product")))
                    out["pages"][f"{name}__{vp_name}"] = {
                        "url": url,
                        "metrics": metrics,
                        "axe": axe,
                        "console_errors": console_errors[:10],
                        "page_errors": page_errors[:10],
                        "failed_requests": failed_reqs[:10],
                        "bad_responses": bad_responses[:10],
                        "focus_samples": focus_info,
                    }
                except Exception as e:  # noqa
                    out["pages"][f"{name}__{vp_name}"] = {"url": url, "error": str(e)[:300]}
                finally:
                    page.close()
            ctx.close()
        browser.close()

    # summary
    all_axe = {}
    for key, p in out["pages"].items():
        for v in p.get("axe", []):
            k = (v["id"], v["impact"])
            all_axe.setdefault(k, {"id": v["id"], "impact": v["impact"], "help": v["help"], "pages": [], "nodes": 0})
            all_axe[k]["pages"].append(key)
            all_axe[k]["nodes"] += v.get("nodes", 0)
    out["summary"] = {
        "axe_violations": sorted(all_axe.values(), key=lambda x: {"critical": 0, "serious": 1, "moderate": 2, "minor": 3}.get(x["impact"], 9)),
        "console_error_pages": [k for k, p in out["pages"].items() if p.get("console_errors") or p.get("page_errors")],
        "failed_request_pages": [k for k, p in out["pages"].items() if p.get("failed_requests") or p.get("bad_responses")],
        "overflow_pages": [k for k, p in out["pages"].items() if p.get("metrics", {}).get("horizontalOverflow")],
        "broken_image_pages": [k for k, p in out["pages"].items() if p.get("metrics", {}).get("brokenImages")],
    }
    fp = RES / f"browser_{LABEL}.json"
    fp.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"== Browser audit [{LABEL}] ==")
    for key, p in out["pages"].items():
        if "error" in p:
            print(f"{key:22s} ERROR {p['error']}")
            continue
        m = p["metrics"]
        ax = p["axe"]
        print(f"{key:22s} lcp={m['lcp']:5d} cls={m['cls']:.3f} load={m['load']:5d} ttfb={m['ttfb']:4d} req={m['resourceCount']:3d} xfer={m['transferBytes']/1024:6.0f}KB dom={m['domNodes']:4d} axe={len(ax)}({sum(a['nodes'] for a in ax)}) err={len(p['console_errors'])}/{len(p['page_errors'])} bad={len(p['failed_requests'])}/{len(p['bad_responses'])} overflow={m['horizontalOverflow']} smallTap={m['smallTapCount']} tinyTxt={m['tinyTextCount']} brokenImg={len(m['brokenImages'])}")
    print("\n-- axe violations (unique) --")
    for v in out["summary"]["axe_violations"]:
        print(f"  [{v['impact']}] {v['id']}: {v['help']} (nodes={v['nodes']}, pages={len(v['pages'])})")
    print("\nconsole error pages:", out["summary"]["console_error_pages"])
    print("failed request pages:", out["summary"]["failed_request_pages"])
    print("overflow pages:", out["summary"]["overflow_pages"])
    print("broken image pages:", out["summary"]["broken_image_pages"])
    print("saved ->", fp)


if __name__ == "__main__":
    main()
