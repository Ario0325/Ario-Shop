"""HTTP-level audit for Ario Shop (SEO / security headers / assets / links).

Usage: python tools/benchmark/http_audit.py <label>
Writes tools/benchmark/results/http_<label>.json and prints a summary.
"""
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tools" / "benchmark" / "results"
BASE = "http://127.0.0.1:8000"
LABEL = sys.argv[1] if len(sys.argv) > 1 else "baseline"

PAGES = {
    "home": "/",
    "shop": "/shop/",
    "shop_page2": "/shop/?page=2",
    "shop_sort_price": "/shop/?sort=price_low",
    "category": "/shop/category/jewelry/",
    "product": "/shop/men-cotton-shorts/",
    "search": "/shop/search/?q=shirt",
    "suggest": "/shop/suggest/?q=sh",
    "about": "/About_us/",
    "contact": "/Contact_us/",
    "login": "/accounts/login/",
    "cart": "/cart/",
    "robots": "/robots.txt",
    "sitemap": "/sitemap.xml",
    "not_found": "/this-page-does-not-exist-xyz/",
    "manifest": "/manifest.json",
    "sw": "/sw.js",
}

SECURITY_HEADERS = [
    "Content-Security-Policy",
    "X-Frame-Options",
    "X-Content-Type-Options",
    "Referrer-Policy",
    "Permissions-Policy",
    "Strict-Transport-Security",
    "Cross-Origin-Opener-Policy",
    "Cross-Origin-Resource-Policy",
    "X-XSS-Protection",
    "Server",
    "X-Powered-By",
]


def audit_html(html, url):
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(strip=True) if soup.title else ""
    md = soup.find("meta", attrs={"name": "description"})
    meta_desc = md.get("content", "").strip() if md else ""
    robots = soup.find("meta", attrs={"name": "robots"})
    canonical = soup.find("link", rel=lambda v: v and "canonical" in v)
    h1s = [h.get_text(" ", strip=True) for h in soup.find_all("h1")]
    h2s = [h.get_text(" ", strip=True) for h in soup.find_all("h2")]
    imgs = soup.find_all("img")
    imgs_no_alt = [i.get("src", "")[:80] for i in imgs if i.get("alt") is None]
    imgs_empty_alt = [i.get("src", "")[:80] for i in imgs if i.get("alt") == ""]
    imgs_no_dims = [i.get("src", "")[:80] for i in imgs if not (i.get("width") and i.get("height"))]
    imgs_lazy = [i for i in imgs if i.get("loading") == "lazy"]
    links = [a.get("href") for a in soup.find_all("a", href=True)]
    internal = sorted({urljoin(url, h).split("#")[0] for h in links if not h.startswith(("mailto:", "tel:", "javascript:", "#")) and urljoin(url, h).startswith(BASE)})
    external = sorted({h for h in links if h.startswith("http") and not h.startswith(BASE)})
    ld = []
    for s in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(s.string or "")
            if isinstance(data, list):
                ld.extend(d.get("@type") for d in data if isinstance(d, dict))
            else:
                ld.append(data.get("@type"))
        except Exception as e:  # noqa
            ld.append(f"INVALID:{e}")
    og = {m.get("property"): m.get("content", "")[:120] for m in soup.find_all("meta", attrs={"property": re.compile("^og:")})}
    tw = {m.get("name"): m.get("content", "")[:120] for m in soup.find_all("meta", attrs={"name": re.compile("^twitter:")})}
    scripts = soup.find_all("script")
    inline_scripts = [s for s in scripts if not s.get("src") and (s.string or "").strip()]
    inline_styles = soup.find_all("style")
    stylesheets = soup.find_all("link", rel=lambda v: v and "stylesheet" in v)
    preloads = soup.find_all("link", rel=lambda v: v and ("preload" in v or "preconnect" in v or "dns-prefetch" in v))
    html_tag = soup.find("html") or {}
    viewport = soup.find("meta", attrs={"name": "viewport"})
    favicon = soup.find("link", rel=lambda v: v and any(x in v for x in ("icon", "apple-touch-icon")))
    forms = soup.find_all("form")
    inputs_no_label = 0
    for inp in soup.find_all(["input", "select", "textarea"]):
        if inp.get("type") in ("hidden", "submit", "button", "image"):
            continue
        iid = inp.get("id")
        if inp.get("aria-label") or inp.get("aria-labelledby") or inp.get("title"):
            continue
        if iid and soup.find("label", attrs={"for": iid}):
            continue
        if inp.find_parent("label"):
            continue
        inputs_no_label += 1
    buttons_no_name = 0
    for b in soup.find_all("button"):
        if not b.get_text(strip=True) and not b.get("aria-label") and not b.get("title"):
            buttons_no_name += 1
    return {
        "title": title,
        "title_len": len(title),
        "meta_description": meta_desc[:160],
        "meta_description_len": len(meta_desc),
        "robots": robots.get("content") if robots else None,
        "canonical": canonical.get("href") if canonical else None,
        "lang": html_tag.get("lang") if html_tag else None,
        "dir": html_tag.get("dir") if html_tag else None,
        "viewport": viewport.get("content") if viewport else None,
        "h1_count": len(h1s),
        "h1": h1s[:3],
        "h2_count": len(h2s),
        "img_count": len(imgs),
        "img_no_alt": len(imgs_no_alt),
        "img_empty_alt": len(imgs_empty_alt),
        "img_no_dims": len(imgs_no_dims),
        "img_lazy": len(imgs_lazy),
        "img_samples_no_alt": imgs_no_alt[:5],
        "link_count": len(links),
        "internal_links": internal,
        "external_links": external,
        "jsonld_types": ld,
        "og_count": len(og),
        "og_title": og.get("og:title"),
        "og_image": og.get("og:image"),
        "twitter_card": tw.get("twitter:card"),
        "script_count": len(scripts),
        "inline_script_count": len(inline_scripts),
        "inline_script_bytes": sum(len((s.string or "").encode()) for s in inline_scripts),
        "external_scripts": [s.get("src") for s in scripts if s.get("src")],
        "inline_style_count": len(inline_styles),
        "inline_style_bytes": sum(len((s.string or "").encode()) for s in inline_styles),
        "stylesheet_count": len(stylesheets),
        "preload_count": len(preloads),
        "favicon": bool(favicon),
        "form_count": len(forms),
        "inputs_no_label": inputs_no_label,
        "buttons_no_name": buttons_no_name,
        "dom_elements": len(soup.find_all()),
        "html_bytes": len(html.encode()),
    }


def main():
    s = requests.Session()
    s.headers["User-Agent"] = "ArioBenchmark/1.0"
    out = {"label": LABEL, "base": BASE, "pages": {}, "headers": {}, "assets": {}, "links": {}, "security": {}, "seo_files": {}}

    for name, path in PAGES.items():
        url = BASE + path
        try:
            t0 = time.perf_counter()
            r = s.get(url, timeout=30, allow_redirects=True)
            elapsed = time.perf_counter() - t0
            info = {
                "url": url,
                "status": r.status_code,
                "elapsed_ms": round(elapsed * 1000, 1),
                "ttfb_ms": round(r.elapsed.total_seconds() * 1000, 1),
                "bytes": len(r.content),
                "content_type": r.headers.get("Content-Type"),
                "content_encoding": r.headers.get("Content-Encoding"),
                "cache_control": r.headers.get("Cache-Control"),
                "final_url": r.url,
                "redirects": len(r.history),
            }
            if name == "not_found":
                info["is_debug_page"] = ("You’re seeing this error because you have" in r.text) or ("DEBUG = True" in r.text) or ("Using the URLconf defined in" in r.text)
            if "html" in (r.headers.get("Content-Type") or ""):
                info.update(audit_html(r.text, r.url))
            out["pages"][name] = info
        except Exception as e:  # noqa
            out["pages"][name] = {"url": url, "error": str(e)}

    # --- headers on key responses ---
    for name in ("home", "login", "product", "not_found", "static_css", "media_image"):
        if name == "static_css":
            home_html = s.get(BASE + "/", timeout=30).text
            m = re.search(r'href="([^"]+\.css[^"]*)"', home_html)
            url = urljoin(BASE, m.group(1)) if m else None
        elif name == "media_image":
            # first product image
            prod = out["pages"].get("product", {})
            prod_html = s.get(BASE + "/shop/men-cotton-shorts/", timeout=30).text
            m = re.search(r'src="([^"]+/media/[^"]+)"', prod_html)
            url = m.group(1) if m else None
            if url and url.startswith("/"):
                url = BASE + url
        else:
            url = BASE + PAGES[name]
        if not url:
            continue
        try:
            r = s.get(url, timeout=30, headers={"Accept-Encoding": "gzip, deflate, br"})
            out["headers"][name] = {
                "url": url,
                "status": r.status_code,
                "bytes_wire": len(r.content),
                "content_encoding": r.headers.get("Content-Encoding"),
                "cache_control": r.headers.get("Cache-Control"),
                "etag": r.headers.get("ETag"),
                "last_modified": r.headers.get("Last-Modified"),
                "expires": r.headers.get("Expires"),
                "headers": {h: r.headers.get(h) for h in SECURITY_HEADERS if r.headers.get(h) is not None},
                "set_cookie": r.headers.get("Set-Cookie"),
            }
        except Exception as e:  # noqa
            out["headers"][name] = {"url": url, "error": str(e)}

    # --- compression comparison ---
    try:
        raw = s.get(BASE + "/", timeout=30, headers={"Accept-Encoding": "identity"})
        gz = s.get(BASE + "/", timeout=30, headers={"Accept-Encoding": "gzip"})
        out["compression"] = {
            "identity_bytes": len(raw.content),
            "gzip_bytes": len(gz.content),
            "gzip_encoding": gz.headers.get("Content-Encoding"),
            "saved_pct": round((1 - len(gz.content) / max(len(raw.content), 1)) * 100, 1),
        }
    except Exception as e:  # noqa
        out["compression"] = {"error": str(e)}

    # --- internal link crawl (from home, shop, product) ---
    to_check = set()
    for p in ("home", "shop", "product", "category", "about", "contact"):
        to_check.update(out["pages"].get(p, {}).get("internal_links", []))
    to_check = sorted(u for u in to_check if "/cart/add/" not in u and "/accounts/logout" not in u)
    broken, checked = [], 0
    for u in to_check:
        try:
            r = s.get(u, timeout=20, allow_redirects=True)
            checked += 1
            if r.status_code >= 400:
                broken.append({"url": u, "status": r.status_code})
        except Exception as e:  # noqa
            broken.append({"url": u, "error": str(e)})
    out["links"] = {"checked": checked, "broken": broken, "total_internal_unique": len(to_check)}

    # --- sitemap analysis ---
    try:
        sm = s.get(BASE + "/sitemap.xml", timeout=30)
        locs = re.findall(r"<loc>([^<]+)</loc>", sm.text)
        sitemap_status = []
        for loc in locs[:40]:
            try:
                rr = s.get(loc, timeout=15)
                sitemap_status.append({"loc": loc, "status": rr.status_code})
            except Exception as e:  # noqa
                sitemap_status.append({"loc": loc, "error": str(e)})
        out["seo_files"]["sitemap"] = {
            "status": sm.status_code,
            "content_type": sm.headers.get("Content-Type"),
            "url_count": len(locs),
            "sample": locs[:5],
            "has_lastmod": "<lastmod>" in sm.text,
            "has_changefreq": "<changefreq>" in sm.text,
            "has_priority": "<priority>" in sm.text,
            "checked": len(sitemap_status),
            "bad": [x for x in sitemap_status if x.get("status") != 200],
        }
    except Exception as e:  # noqa
        out["seo_files"]["sitemap"] = {"error": str(e)}

    try:
        rb = s.get(BASE + "/robots.txt", timeout=15)
        out["seo_files"]["robots"] = {"status": rb.status_code, "body": rb.text[:800]}
    except Exception as e:  # noqa
        out["seo_files"]["robots"] = {"error": str(e)}

    # --- sensitive files / method checks ---
    sec = {}
    for path in ("/.env", "/db.sqlite3", "/.git/config", "/manage.py", "/Ario_Shop/settings.py", "/admin/", "/accounts/dashboard/", "/cart/checkout/", "/static/../.env"):
        try:
            r = s.get(BASE + path, timeout=20, allow_redirects=False)
            sec[path] = {"status": r.status_code, "location": r.headers.get("Location"), "len": len(r.content), "ctype": r.headers.get("Content-Type")}
        except Exception as e:  # noqa
            sec[path] = {"error": str(e)}
    for method in ("OPTIONS", "TRACE"):
        try:
            r = s.request(method, BASE + "/", timeout=20)
            sec[f"method_{method}"] = {"status": r.status_code, "allow": r.headers.get("Allow")}
        except Exception as e:  # noqa
            sec[f"method_{method}"] = {"error": str(e)}
    out["security"] = sec

    OUT.mkdir(parents=True, exist_ok=True)
    fp = OUT / f"http_{LABEL}.json"
    fp.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---- summary ----
    print(f"== HTTP audit [{LABEL}] ==")
    for name, p in out["pages"].items():
        if "error" in p:
            print(f"{name:16s} ERROR {p['error']}")
            continue
        extra = ""
        if "title_len" in p:
            extra = f"title={p['title_len']} desc={p['meta_description_len']} h1={p['h1_count']} img={p['img_count']}(noalt={p['img_no_alt']},nodims={p['img_no_dims']}) ld={p['jsonld_types']} dom={p['dom_elements']}"
        print(f"{name:16s} {p['status']} {p['ttfb_ms']:7.1f}ms ttfb {p['bytes']:7d}B {p.get('content_encoding') or '-':5s} {extra}")
    print("compression:", out.get("compression"))
    print("broken links:", out["links"])
    print("sitemap:", {k: v for k, v in out["seo_files"].get("sitemap", {}).items() if k != "sample"})
    print("security:", json.dumps(out["security"], ensure_ascii=False))
    print("headers home:", out["headers"].get("home", {}).get("headers"))
    print("saved ->", fp)


if __name__ == "__main__":
    main()
