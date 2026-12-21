"""Async load generator for Ario Shop (PostgreSQL benchmark).

Usage:
  python tools/benchmark/loadtest.py --label baseline --base http://127.0.0.1:8001 \
      --levels 10,100,500,2000 --duration 20

Each virtual user (concurrency = concurrent users) loops through a realistic
browsing mix: home (25%), shop list (20%), product detail (20%),
category (10%), search (10%), shop page 2 (5%), product 2 (10%).
"""
import argparse
import asyncio
import json
import random
import statistics
import sys
import threading
import time
from collections import Counter, defaultdict
from pathlib import Path

import aiohttp
import psutil

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "tools" / "benchmark" / "results"

PATHS = {
    "home": ("/", 25),
    "shop": ("/shop/", 20),
    "product": ("/shop/men-cotton-shorts/", 20),
    "category": ("/shop/category/sunglasses/", 10),
    "search": ("/shop/search/?q=shirt", 10),
    "shop_p2": ("/shop/?page=2", 5),
    "product2": ("/shop/printed-maxi-dress/", 10),
}


def pick_path(rng):
    total = sum(w for _, w in PATHS.values())
    r = rng.uniform(0, total)
    acc = 0
    for _, (p, w) in PATHS.items():
        acc += w
        if r <= acc:
            return p
    return "/"


class Sampler(threading.Thread):
    def __init__(self, port, interval=0.5):
        super().__init__(daemon=True)
        self.port = port
        self.interval = interval
        self.stop = threading.Event()
        self.samples = []
        self.pids = self._find_pids()
        self.procs = []
        for pid in self.pids:
            try:
                self.procs.append(psutil.Process(pid))
            except Exception:
                pass

    def _find_pids(self):
        pids = []
        try:
            for c in psutil.net_connections(kind="tcp"):
                if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port == self.port and c.pid:
                    pids.append(c.pid)
        except Exception:
            pass
        if not pids or any(p not in [x.pid for x in psutil.process_iter()] for p in pids):
            pids = []
            for proc in psutil.process_iter(["pid", "name", "cmdline"]):
                try:
                    cl = " ".join(proc.info.get("cmdline") or [])
                    if ("uvicorn" in cl and "asgi_app" in cl) or ("manage.py" in cl and "runserver" in cl) or ("waitress" in cl):
                        pids.append(proc.info["pid"])
                except Exception:
                    continue
        return sorted(set(pids))

    def run(self):
        psutil.cpu_percent(interval=None)
        for p in self.procs:
            try:
                p.cpu_percent(interval=None)
            except Exception:
                pass
        while not self.stop.is_set():
            time.sleep(self.interval)
            s = {"t": round(time.time(), 2), "sys_cpu": psutil.cpu_percent(interval=None), "proc_cpu": 0.0, "rss_mb": 0.0, "threads": 0}
            for p in self.procs:
                try:
                    s["proc_cpu"] += p.cpu_percent(interval=None)
                    s["rss_mb"] += p.memory_info().rss / 1048576
                    s["threads"] = max(s["threads"], p.num_threads())
                except Exception:
                    pass
            self.samples.append(s)


async def one_user(session, base, deadline, rng, lat, statuses, errors, per_path):
    while time.time() < deadline:
        path = pick_path(rng)
        t0 = time.perf_counter()
        try:
            async with session.get(base + path, timeout=aiohttp.ClientTimeout(total=30)) as r:
                body = await r.read()
                dt = (time.perf_counter() - t0) * 1000
                lat.append(dt)
                statuses[r.status] += 1
                per_path[path].append(dt)
                if r.status >= 400:
                    errors[f"HTTP {r.status}"] += 1
        except Exception as e:
            dt = (time.perf_counter() - t0) * 1000
            lat.append(dt)
            errors[type(e).__name__ + ":" + str(e)[:60]] += 1


async def run_level(base, port, concurrency, duration, warmup=3.0):
    rng = random.Random(42)
    connector = aiohttp.TCPConnector(limit=0, force_close=False, ttl_dns_cache=60)
    timeout = aiohttp.ClientTimeout(total=35, connect=10)
    sampler = Sampler(port)
    sampler.start()

    # warmup
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(limit=0), timeout=timeout) as s:
        async def warm():
            end = time.time() + warmup
            while time.time() < end:
                try:
                    async with s.get(base + pick_path(rng)) as r:
                        await r.read()
                except Exception:
                    pass
        await asyncio.gather(*[warm() for _ in range(min(concurrency, 8))])

    lat, statuses, errors = [], Counter(), Counter()
    per_path = defaultdict(list)
    t_start = time.perf_counter()
    deadline = time.time() + duration

    async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
        tasks = [asyncio.create_task(one_user(session, base, deadline, random.Random(1000 + i), lat, statuses, errors, per_path)) for i in range(concurrency)]
        await asyncio.gather(*tasks)

    elapsed = time.perf_counter() - t_start
    sampler.stop.set()
    sampler.join(timeout=2)

    lat_sorted = sorted(lat)

    def pct(p):
        if not lat_sorted:
            return 0
        k = min(len(lat_sorted) - 1, int(round((p / 100) * (len(lat_sorted) - 1))))
        return round(lat_sorted[k], 1)

    total = sum(statuses.values()) + sum(v for k, v in errors.items() if not k.startswith("HTTP"))
    ok = sum(v for k, v in statuses.items() if k < 400)
    samples = sampler.samples or []
    result = {
        "concurrency": concurrency,
        "duration_s": round(elapsed, 1),
        "total_requests": total,
        "success_requests": ok,
        "rps": round(total / elapsed, 1),
        "success_rps": round(ok / elapsed, 1),
        "error_rate_pct": round(100 * (total - ok) / max(total, 1), 2),
        "status_counts": dict(statuses),
        "errors": dict(errors.most_common(12)),
        "latency_ms": {
            "mean": round(statistics.mean(lat), 1) if lat else 0,
            "p50": pct(50), "p75": pct(75), "p90": pct(90), "p95": pct(95), "p99": pct(99),
            "max": round(max(lat), 1) if lat else 0,
        },
        "per_path": {
            k: {"count": len(v), "p50": round(statistics.median(v), 1), "p95": round(sorted(v)[min(len(v) - 1, int(len(v) * 0.95))], 1), "mean": round(statistics.mean(v), 1)}
            for k, v in per_path.items()
        },
        "server": {
            "pids": sampler.pids,
            "avg_proc_cpu_pct": round(statistics.mean([s["proc_cpu"] for s in samples]), 1) if samples else 0,
            "max_proc_cpu_pct": round(max([s["proc_cpu"] for s in samples]), 1) if samples else 0,
            "avg_sys_cpu_pct": round(statistics.mean([s["sys_cpu"] for s in samples]), 1) if samples else 0,
            "max_rss_mb": round(max([s["rss_mb"] for s in samples]), 1) if samples else 0,
            "threads": max([s["threads"] for s in samples]) if samples else 0,
        },
    }
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", default="baseline")
    ap.add_argument("--base", default="http://127.0.0.1:8001")
    ap.add_argument("--port", type=int, default=8001)
    ap.add_argument("--levels", default="10,100,500,2000")
    ap.add_argument("--duration", type=float, default=20)
    ap.add_argument("--only", default="")
    args = ap.parse_args()

    levels = [int(x) for x in args.levels.split(",")]
    if args.only:
        levels = [int(x) for x in args.only.split(",")]
    out = {"label": args.label, "base": args.base, "duration_s": args.duration, "levels": []}
    fp = RES / f"load_{args.label}.json"
    for c in levels:
        print(f"\n>>> concurrency={c} duration={args.duration}s ...", flush=True)
        res = asyncio.run(run_level(args.base, args.port, c, args.duration))
        out["levels"].append(res)
        print(json.dumps({k: res[k] for k in ("concurrency", "total_requests", "rps", "error_rate_pct", "status_counts", "latency_ms", "errors", "server")}, ensure_ascii=False), flush=True)
        fp.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("saved ->", fp)


if __name__ == "__main__":
    main()
