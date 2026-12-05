# Final and Intensive Test Report

## Heavy regression pass

The project was tested with two realistic service-style fixtures: `samples/complex_review.py` and `samples/complex_review.js`. They include multiple functions, database access, JSON handling, embedded secrets, dynamic SQL, `eval`, debug logs, TODO/FIXME comments, and nested exception handling.

The first heavy pass found that dynamic SQL was detected in standalone SQL input but not consistently when it appeared inside Python or JavaScript. This was fixed by adding `SEC005` for dynamic SQL passed to Python `execute`, `executemany`, and `executescript` calls, and by extending `GEN007` to detect dynamic SQL patterns in JavaScript, TypeScript, and other supported languages.

After the fix:

- `complex_review.py`: 5 findings, including `SEC001`, `SEC004`, `SEC005`, and `QLT004`.
- `complex_review.js`: 5 findings, including `GEN003`, `GEN005`, `GEN006`, and `GEN007`.
- Automated tests: **12 passed**.
- Python compilation and JavaScript syntax checks: passed.
- Empty input, unsupported language, and oversized input: correctly return HTTP 422.
- 300 concurrent requests: **300 successful, 0 failed**.
- 100 requests containing large Python code: **100 successful, 0 failed**.

## Very intensive test

The `scripts/intensive_test.py` tool tests all 15 supported languages, empty and unsupported input, the 200,000-character boundary, Arabic and emoji Unicode, 1,000-level nested delimiters, and 500 random fuzz payloads. The result was **0 failures**, with a P50 of about 84ms and a P95 of about 139ms.

A deeper run sent 1,020 requests: 1,000 random payloads up to 10,000 characters and 20 payloads close to the maximum input size. The result was **1,020/1,020 expected responses, 0 unexpected failures, about 163 requests per second, P50 229ms, P95 857ms, and a maximum latency of 985ms**.

After the load tests, `/api/health`, `/api/languages`, the home page, and `/docs` continued to return HTTP 200.

`pip check` passed. Docker CLI was not installed in the test environment, so `docker build` could not be executed there. The Dockerfile is included and can be tested on a computer or CI runner with Docker installed.
