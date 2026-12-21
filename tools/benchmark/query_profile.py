"""Measure per-page SQL query count/time and render time (baseline profiling).

Usage: python tools/benchmark/query_profile.py <label>
Runs against the configured DB (PostgreSQL) with DEBUG temporarily on.
"""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "Ario_Shop.settings")

import django  # noqa: E402

django.setup()

from django.db import connection, reset_queries  # noqa: E402
from django.test import Client, override_settings  # noqa: E402

RES = ROOT / "tools" / "benchmark" / "results"
LABEL = sys.argv[1] if len(sys.argv) > 1 else "baseline"

PAGES = {
    "home": "/",
    "shop": "/shop/",
    "shop_page2": "/shop/?page=2",
    "category": "/shop/category/sunglasses/",
    "product": "/shop/men-cotton-shorts/",
    "search": "/shop/search/?q=shirt",
    "suggest": "/shop/suggest/?q=sh",
    "about": "/About_us/",
    "contact": "/Contact_us/",
    "login": "/accounts/login/",
    "cart": "/cart/",
    "sitemap": "/sitemap.xml",
}


def main():
    out = {"label": LABEL, "pages": {}}
    with override_settings(DEBUG=True, ALLOWED_HOSTS=["127.0.0.1", "localhost", "testserver"]):
        c = Client()
        # warm cache once (as a real second visitor would hit)
        for _ in range(2):
            for path in PAGES.values():
                c.get(path)
        for name, path in PAGES.items():
            reset_queries()
            t0 = time.perf_counter()
            r = c.get(path)
            total_ms = (time.perf_counter() - t0) * 1000
            qs = list(connection.queries)
            qtime = sum(float(q["time"]) for q in qs) * 1000
            out["pages"][name] = {
                "path": path,
                "status": r.status_code,
                "bytes": len(r.content),
                "total_ms": round(total_ms, 1),
                "query_count": len(qs),
                "query_time_ms": round(qtime, 1),
                "python_render_ms": round(total_ms - qtime, 1),
                "slowest_queries": sorted(
                    [{"sql": q["sql"][:160], "ms": round(float(q["time"]) * 1000, 1)} for q in qs],
                    key=lambda x: -x["ms"],
                )[:3],
                "duplicate_sql": len(qs) - len({q["sql"] for q in qs}),
            }
    RES.mkdir(parents=True, exist_ok=True)
    fp = RES / f"queries_{LABEL}.json"
    fp.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"== Query profile [{LABEL}] ==")
    for name, p in out["pages"].items():
        print(f"{name:14s} status={p['status']} total={p['total_ms']:7.1f}ms queries={p['query_count']:3d} qtime={p['query_time_ms']:6.1f}ms python={p['python_render_ms']:7.1f}ms bytes={p['bytes']} dup_sql={p['duplicate_sql']}")
        for q in p["slowest_queries"][:2]:
            print("      ", q["ms"], "ms", q["sql"][:130])
    print("saved ->", fp)


if __name__ == "__main__":
    main()
