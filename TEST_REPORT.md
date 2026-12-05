# Final and Intensive Test Report

## Input validation regression pass

The previous false-positive behavior was fixed: plain text, Arabic prose, lone words such as `hello`, and generic-language prose are now rejected with `GEN000`, an explicit non-code explanation, and score `0`. Valid snippets such as `print('hello')`, assignments, functions, and SQL statements are still accepted. The new regression tests cover these cases.

- Automated tests: **16 passed**.
- Direct API checks: Arabic prose and `hello` returned score `0`; valid Python and SQL snippets remained analyzable.

## Heavy regression pass

The project was tested with two realistic service-style fixtures: `samples/complex_review.py` and `samples/complex_review.js`. They include multiple functions, database access, JSON handling, embedded secrets, dynamic SQL, `eval`, debug logs, TODO/FIXME comments, and nested exception handling.

The first heavy pass found that dynamic SQL was detected in standalone SQL input but not consistently when it appeared inside Python or JavaScript. This was fixed by adding `SEC005` for dynamic SQL passed to Python `execute`, `executemany`, and `executescript` calls, and by extending `GEN007` to detect dynamic SQL patterns in JavaScript, TypeScript, and other supported languages.

After the fix:

- `complex_review.py`: 5 findings, including `SEC001`, `SEC004`, `SEC005`, and `QLT004`.
- `complex_review.js`: 5 findings, including `GEN003`, `GEN005`, `GEN006`, and `GEN007`.
- Automated tests in the earlier heavy pass: **12 passed**; the complete suite now has **16 passed** including input-validation regressions.
- Python compilation and JavaScript syntax checks: passed.
- Empty input, unsupported language, and oversized input: correctly return HTTP 422.
- 300 concurrent requests: **300 successful, 0 failed**.
- 100 requests containing large Python code: **100 successful, 0 failed**.

## Very intensive test

The `scripts/intensive_test.py` tool tests all 15 supported languages, empty and unsupported input, the 200,000-character boundary, Arabic and emoji Unicode, 1,000-level nested delimiters, and 500 random fuzz payloads. The result was **0 failures**, with a P50 of about 84ms and a P95 of about 139ms.

A deeper run sent 1,020 requests: 1,000 random payloads up to 10,000 characters and 20 payloads close to the maximum input size. The result was **1,020/1,020 expected responses, 0 unexpected failures, about 163 requests per second, P50 229ms, P95 857ms, and a maximum latency of 985ms**.

After the load tests, `/api/health`, `/api/languages`, the home page, and `/docs` continued to return HTTP 200. The final 500-request/50-concurrency run completed with **500 successful and 0 failed**, at about **373 requests per second**.

## Final real-source analysis and screenshots

The final verification analyzed real files from this project through the running API: `app/main.py` returned a score of 94 with 2 quality findings, `app/analyzer/generic_analyzer.py` returned 14 findings, `frontend/app.js` returned 31 findings, and `scripts/intensive_test.py` returned 8 findings. A new dashboard screenshot and a new report screenshot were captured from the running interface while analyzing the real `app/main.py` file, then saved over the previous images in `docs/screenshots/`.

`pip check` passed. Docker CLI was not installed in the test environment, so `docker build` could not be executed there. The Dockerfile is included and can be tested on a computer or CI runner with Docker installed.

## Code-review fix pass

A review found false positives (brackets/keywords inside strings, comments and regex literals), a misleading `GEN000` on real Python syntax errors, missing security rules and a pathological slowdown of Python's `tokenize` on adversarial input. These were fixed in `scanner.py`, `generic_analyzer.py`, `python_analyzer.py`, `nlp.py` and `engine.py`. CORS is now opt-in, optional rate limiting was added, and the leftover `/manus-routes.json`, `public/` and `app.config.ts` were removed.

- `tests/test_review_fixes.py` and `tests/test_scanner.py` add 112 regression tests (scanner invariants on random input for all 15 languages, adversarial 200k-character inputs in 5 languages, rule precision/recall); the first group fails on the previous version.
- Full suite: **128 passed**.
- `scripts/intensive_test.py` (15 languages, boundaries, 500 fuzz payloads): **0 failures**, P95 about 110 ms.
- `scripts/stress_test.py`: **100/100 successful**.
