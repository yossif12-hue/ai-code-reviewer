from __future__ import annotations

import logging
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .models import AnalyzeRequest, AnalyzeResponse, SUPPORTED_LANGUAGES
from .analyzer.engine import analyze_code

BASE_DIR = Path(__file__).resolve().parent.parent
logging.basicConfig(level=logging.INFO)
app = FastAPI(title="AI Code Reviewer", version="1.1.0", description="Multi-language static code review with practical findings and comment insights.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"], allow_headers=["*"])
app.mount("/assets", StaticFiles(directory=BASE_DIR / "frontend"), name="assets")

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

@app.get("/manus-routes.json", include_in_schema=False)
def routes():
    return {"routes": [{"path": "/", "title": "AI Code Reviewer"}]}
