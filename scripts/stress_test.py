"""Small local load test. Start uvicorn first, then run this script."""
from __future__ import annotations
import argparse, concurrent.futures, statistics, time
import urllib.request, json


def one(url: str, payload: dict):
    started = time.perf_counter()
    request = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            response.read()
            return response.status, (time.perf_counter() - started) * 1000
    except Exception as exc:
        return str(exc), (time.perf_counter() - started) * 1000


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:3000/api/analyze")
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=10)
    args = parser.parse_args()
    payload = {"code": "def add(a, b):\n    return a + b\n\n# TODO: add tests\n", "language": "python", "filename": "load.py"}
    started = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        results = list(pool.map(lambda _: one(args.url, payload), range(args.requests)))
    elapsed = time.perf_counter() - started
    ok = [latency for status, latency in results if status == 200]
    print({"requests": args.requests, "concurrency": args.concurrency, "success": len(ok), "failed": len(results)-len(ok), "elapsed_s": round(elapsed, 3), "rps": round(len(results)/elapsed, 2), "p50_ms": round(statistics.median(ok), 2) if ok else None, "p95_ms": round(sorted(ok)[max(0, int(len(ok)*.95)-1)], 2) if ok else None})
    raise SystemExit(0 if len(ok) == len(results) else 1)

if __name__ == "__main__":
    main()
