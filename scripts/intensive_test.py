"""Intensive local regression/load test for AI Code Reviewer.
Run with the Webdev server listening on port 3000.
"""
from __future__ import annotations

import concurrent.futures
import json
import random
import statistics
import string
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:3000"
LANGUAGES = ["python", "javascript", "typescript", "java", "c", "cpp", "csharp", "go", "rust", "php", "ruby", "kotlin", "swift", "bash", "sql"]
SNIPPETS = {
    "python": "def add(a, b):\n    return a + b\n# TODO: add tests\n",
    "javascript": "const value = input + 1;\nconsole.log(value);\n",
    "typescript": "type User = { id: string };\nexport const id = (user: User) => user.id;\n",
    "java": "class Main { public static void main(String[] args) { System.out.println(1); } }\n",
    "c": "#include <stdio.h>\nint main(void) { printf(\"ok\\n\"); return 0; }\n",
    "cpp": "#include <vector>\nint size(const std::vector<int>& v) { return (int)v.size(); }\n",
    "csharp": "class Program { static void Main() { System.Console.WriteLine(\"ok\"); } }\n",
    "go": "package main\nfunc main() {}\n",
    "rust": "fn main() { println!(\"ok\"); }\n",
    "php": "<?php echo htmlspecialchars($title, ENT_QUOTES, 'UTF-8');\n",
    "ruby": "class User; def initialize(id); @id = id; end; end\n",
    "kotlin": "fun add(a: Int, b: Int): Int = a + b\n",
    "swift": "func add(_ a: Int, _ b: Int) -> Int { return a + b }\n",
    "bash": "#!/usr/bin/env bash\nset -euo pipefail\nprintf '%s\\n' \"${APP_ENV:-dev}\"\n",
    "sql": "SELECT id, email FROM users WHERE active = true;\n",
}


def request(path: str, payload: dict | None = None, timeout: float = 10):
    data = None if payload is None else json.dumps(payload).encode()
    headers = {"Content-Type": "application/json"} if data else {}
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method="POST" if data else "GET")
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            body = response.read()
            return response.status, json.loads(body) if body else {}, (time.perf_counter() - started) * 1000
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode(errors="replace"), (time.perf_counter() - started) * 1000


def main():
    failures = []
    status, health, _ = request("/api/health")
    if status != 200 or not isinstance(health, dict) or health.get("status") != "ok": failures.append(("health", status, health))
    status, data, _ = request("/api/languages")
    if status != 200 or not isinstance(data, dict) or set(LANGUAGES) - set(data.get("languages", [])): failures.append(("languages", status, data))

    for language in LANGUAGES:
        status, body, _ = request("/api/analyze", {"code": SNIPPETS[language], "language": language, "filename": f"fixture.{language}"})
        if status != 200 or not isinstance(body, dict) or body.get("language") != language: failures.append((f"language:{language}", status, body))

    boundary_cases = [
        ("empty", {"code": "", "language": "python"}, 422),
        ("unknown", {"code": "hello", "language": "brainfuck"}, 422),
        ("over_limit", {"code": "x" * 200001, "language": "python"}, 422),
        ("at_limit", {"code": "#" + "a" * 199998, "language": "python"}, 200),
        ("unicode", {"code": "# تعليق عربي 🚀\ndef سلام(اسم):\n    return f'مرحبًا {اسم}'\n", "language": "python"}, 200),
        ("deep_delimiters", {"code": "{" * 1000 + "}" * 1000, "language": "javascript"}, 200),
    ]
    for name, payload, expected in boundary_cases:
        status, body, _ = request("/api/analyze", payload, timeout=20)
        if status != expected: failures.append((f"boundary:{name}", status, body))

    random.seed(42)
    fuzz_payloads = []
    alphabet = string.ascii_letters + string.digits + "_{}[]()'\";:#@$%+*/\\\n\t \u0600\U0001f680"
    for index in range(500):
        language = random.choice(LANGUAGES)
        size = random.randint(1, 3000)
        code = "".join(random.choice(alphabet) for _ in range(size))
        fuzz_payloads.append({"code": code, "language": language, "filename": f"fuzz_{index}.{language}"})

    def fuzz_one(payload):
        try:
            status, body, latency = request("/api/analyze", payload, timeout=20)
            return status in (200, 422), status, latency, body
        except Exception as exc:
            return False, "exception", 0, repr(exc)

    started = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=40) as pool:
        fuzz_results = list(pool.map(fuzz_one, fuzz_payloads))
    latencies = [item[2] for item in fuzz_results if item[0]]
    bad = [item for item in fuzz_results if not item[0]]
    if bad: failures.append(("fuzz", len(bad), bad[:3]))

    print({"languages": len(LANGUAGES), "boundary_cases": len(boundary_cases), "fuzz_requests": len(fuzz_payloads), "fuzz_bad": len(bad), "fuzz_elapsed_s": round(time.perf_counter() - started, 3), "fuzz_p50_ms": round(statistics.median(latencies), 2) if latencies else None, "fuzz_p95_ms": round(sorted(latencies)[int(len(latencies) * .95) - 1], 2) if latencies else None, "failures": len(failures)})
    if failures:
        for item in failures[:10]: print("FAIL", item)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
