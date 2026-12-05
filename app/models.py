from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field, field_validator

Severity = Literal["critical", "high", "medium", "low", "info"]
Category = Literal["syntax", "logic", "security", "performance", "quality", "documentation"]

class AnalyzeRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=200_000)
    language: str = Field(default="python", max_length=30)
    filename: str = Field(default="snippet.py", max_length=255)

    @field_validator("language")
    @classmethod
    def supported_language(cls, value: str) -> str:
        value = value.lower().strip()
        if value not in {"python", "py"}:
            raise ValueError("الإصدار الحالي يدعم Python فقط")
        return "python"

class Finding(BaseModel):
    rule_id: str
    category: Category
    severity: Severity
    line: int = Field(ge=1)
    column: int = Field(default=1, ge=1)
    title: str
    message: str
    suggestion: str

class CommentInsights(BaseModel):
    comments: int
    docstrings: int
    todos: int
    fixmes: int
    average_comment_length: float
    documentation_score: int = Field(ge=0, le=100)
    detected_language: str
    summary: str

class AnalyzeResponse(BaseModel):
    filename: str
    language: str
    score: int = Field(ge=0, le=100)
    lines: int
    findings: list[Finding]
    comment_insights: CommentInsights
    summary: str
    duration_ms: float
