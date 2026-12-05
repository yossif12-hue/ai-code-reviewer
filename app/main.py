from __future__ import annotations

import logging
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .models import AnalyzeRequest, AnalyzeResponse
from .analyzer.engine import analyze_python

BASE_DIR = Path(__file__).resolve().parent.parent
logging.basicConfig(level=logging.INFO)
app = FastAPI(title="AI Code Reviewer", version="1.0.0", description="Static Python code review with practical findings and comment insights.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"], allow_headers=["*"])
app.mount("/assets", StaticFiles(directory=BASE_DIR / "frontend"), name="assets")

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "ai-code-reviewer", "version": app.version}

@app.post("/api/analyze", response_model=AnalyzeResponse)
def analyze(request: AnalyzeRequest):
    if request.language != "python":
        raise HTTPException(status_code=422, detail="الإصدار الحالي يدعم Python فقط")
    return analyze_python(request.code, request.filename)

@app.get("/", include_in_schema=False)
def index():
    return FileResponse(BASE_DIR / "frontend" / "index.html")

@app.get("/manus-routes.json", include_in_schema=False)
def routes():
    return {"routes": [{"path": "/", "title": "AI Code Reviewer"}]}
