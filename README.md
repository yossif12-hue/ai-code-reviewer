# AI Code Reviewer

AI Code Reviewer is a practical static code analysis tool that helps developers understand problems in their source code. It includes a deep Python analyzer and a cross-language analyzer for JavaScript, TypeScript, Java, C, C++, C#, Go, Rust, PHP, Ruby, Kotlin, Swift, Bash, and SQL.

## Six-line project description

1. Analyze source code and explain common problems in simple language.
2. Detect security, syntax, quality, performance, and documentation issues.
3. Show the exact line, severity, reason, and a suggested improvement.
4. Review Python deeply with AST-based rules and review other languages with portable rules.
5. Analyze comments, docstrings, TODO items, and FIXME items.
6. Provide a simple bilingual web interface, API, tests, screenshots, and Docker support.

## Main features

- Python AST analysis for deeper Python-specific findings.
- Multi-language selection from the web interface.
- File upload for common source-code extensions.
- Security checks for `eval`, `exec`, embedded secrets, command execution, and dynamic SQL patterns.
- Quality checks for long lines, debug logs, broad exception handling, TODO/FIXME notes, and large functions.
- Comment and documentation insights for `#`, `//`, `/* */`, and `--` comments.
- Quality score from 0 to 100.
- Input validation rejects empty, plain-text, and incomplete snippets with finding `GEN000` and score `0` instead of reporting them as perfect code.
- A lightweight scanner (`app/analyzer/scanner.py`) separates code from strings, comments and JS regex literals, so brackets or keywords inside them no longer cause false positives.
- Extra Python security rules: `shell=True` (`SEC006`), unsafe deserialization such as `pickle` / `yaml.load` (`SEC007`), weak hashes (`SEC008`), disabled TLS verification (`SEC009`), mutable default arguments (`PY003`); secrets are also found in dicts, attributes and keyword arguments, and `async def` is analyzed like `def`.
- Extra cross-language rules: unsafe HTML sinks in JS/TS (`GEN009`) and shell execution in PHP/C/C++/Ruby (`GEN010`).
- A genuine Python syntax error is reported as `SYN001` with a real score; only prose / non-code text gets `GEN000` and score `0`.
- Clear findings with category, severity, line number, explanation, and suggested fix.
- FastAPI backend with OpenAPI documentation.
- Automated tests, fuzz tests, boundary tests, load tests, and real screenshots.

## Simple computer installation

### Step 1: Install Python

Install Python 3.11 or newer from [python.org](https://www.python.org/downloads/). During Windows installation, enable **Add Python to PATH**.

### Step 2: Install Git

Install Git from [git-scm.com](https://git-scm.com/downloads).

### Step 3: Download the project

Open Terminal on macOS/Linux or PowerShell on Windows and run:

```bash
git clone https://github.com/yossif12-hue/ai-code-reviewer.git
cd ai-code-reviewer
```

### Step 4: Create a virtual environment

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
```

### Step 5: Install the requirements

```bash
python -m pip install -r requirements.txt
```

### Step 6: Start the application

```bash
uvicorn app.main:app --reload --port 3000
```

Open this address in your browser:

```text
http://127.0.0.1:3000
```

Keep the terminal open while using the application. Press `Ctrl+C` to stop the server.

## API and documentation

- Web application: `http://127.0.0.1:3000`
- API documentation: `http://127.0.0.1:3000/docs`
- Health check: `http://127.0.0.1:3000/api/health`
- Supported languages: `http://127.0.0.1:3000/api/languages`
- Analysis endpoint: `POST /api/analyze`

Example request:

```json
{
  "code": "const value = eval(input);",
  "language": "javascript",
  "filename": "service.js"
}
```

## Run the tests

```bash
pytest -q
python scripts/intensive_test.py
python scripts/stress_test.py --requests 100 --concurrency 10
```

The project has been tested with unit tests, API tests, heavy code fixtures, fuzzing, Unicode input, boundary sizes, concurrent requests, and post-load health checks. The full report is available in [TEST_REPORT.md](TEST_REPORT.md).

If the submitted content is an Arabic sentence, ordinary prose, a lone word such as `hello`, or another snippet that does not resemble the selected language, the analyzer reports `GEN000` and score `0`. Valid snippets such as `print("hello")`, assignments, functions, and SQL statements remain analyzable.

## Docker

If Docker is installed on your computer:

```bash
docker build -t ai-code-reviewer .
docker run --rm -p 3000:3000 ai-code-reviewer
```

## Important limitations

This tool does not execute uploaded code. It uses safe static analysis and does not replace a compiler, language-specific linter, security scanner, or automated tests. The Python analyzer has the deepest language-specific rules. Other languages use portable rules that are useful for common issues, but complete understanding of every framework and language feature requires the original compiler, linter, project context, and tests.

## Screenshots

These screenshots were taken from a real running version of the application while analyzing the real `app/main.py` source file:

![AI Code Reviewer dashboard](docs/screenshots/dashboard.webp)

![AI Code Reviewer report](docs/screenshots/report.webp)

## Project structure

```text
app/                  FastAPI application and analysis engine
app/analyzer/         Python and cross-language analyzers
frontend/             Web interface
samples/              Realistic review fixtures
tests/                Unit, API, and multi-language tests
scripts/              Stress and intensive test tools
docs/screenshots/     Real interface screenshots
```

## Contributors

- yossif12-hue

## Configuration (environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `CORS_ORIGINS` | empty (same-origin only) | Comma-separated origins allowed to call the API, or `*`. |
| `RATE_LIMIT_PER_MINUTE` | `0` (off) | Per-IP limit for `POST /api/analyze`; over the limit returns HTTP 429. |

Rule-based static analysis is not a compiler or a security audit: keep running your language's linter and tests.
