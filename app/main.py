from __future__ import annotations

import logging
import os
import time
from collections import deque
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .analyzer.engine import analyze_code
from .models import AnalyzeRequest, AnalyzeResponse, SUPPORTED_LANGUAGES

BASE_DIR = Path(__file__).resolve().parent.parent
logging.basicConfig(level=logging.INFO)
app = FastAPI(title="AI Code Reviewer", version="1.2.0", description="Multi-language static code review with practical findings and comment insights.")

# The bundled web UI is served from the same origin, so CORS is off by default.
# To let another site call the API, set CORS_ORIGINS="https://a.example,https://b.example" (or "*").
_origins = [item.strip() for item in os.getenv("CORS_ORIGINS", "").split(",") if item.strip()]
if _origins:
    app.add_middleware(CORSMiddleware, allow_origins=_origins, allow_methods=["GET", "POST"], allow_headers=["*"])

app.mount("/assets", StaticFiles(directory=BASE_DIR / "frontend"), name="assets")

# Optional per-IP rate limit for /api/analyze: RATE_LIMIT_PER_MINUTE=60. 0 / unset disables it.
_hits: dict[str, deque[float]] = {}


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    try:
        limit = int(os.getenv("RATE_LIMIT_PER_MINUTE", "0") or 0)
    except ValueError:
        limit = 0
    if limit > 0 and request.url.path == "/api/analyze":
        client = request.client.host if request.client else "unknown"
        now = time.monotonic()
        window = _hits.setdefault(client, deque())
        while window and now - window[0] > 60:
            window.popleft()
        if len(window) >= limit:
            return JSONResponse({"detail": "عدد الطلبات كبير، حاول بعد دقيقة."}, status_code=429, headers={"Retry-After": "60"})
        window.append(now)
        if len(_hits) > 10_000:  # keep memory bounded
            for key in [k for k, v in _hits.items() if not v or now - v[-1] > 60]:
                del _hits[key]
    return await call_next(request)


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "ai-code-reviewer", "version": app.version, "languages": len(SUPPORTED_LANGUAGES)}


@app.get("/api/languages")
def languages():
    return {"languages": sorted(SUPPORTED_LANGUAGES)}


@app.post("/api/analyze", response_model=AnalyzeResponse)
def analyze(request: AnalyzeRequest):
    return analyze_code(request.code, request.filename, request.language)


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(BASE_DIR / "frontend" / "index.html")
