from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field, field_validator

Severity = Literal["critical", "high", "medium", "low", "info"]
Category = Literal["syntax", "logic", "security", "performance", "quality", "documentation"]
SUPPORTED_LANGUAGES = {"python", "javascript", "typescript", "java", "c", "cpp", "csharp", "go", "rust", "php", "ruby", "kotlin", "swift", "bash", "sql"}
ALIASES = {"py":"python", "js":"javascript", "ts":"typescript", "c++":"cpp", "cc":"cpp", "cs":"csharp", "golang":"go", "sh":"bash"}

class AnalyzeRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=200_000)
    language: str = Field(default="python", max_length=30)
    filename: str = Field(default="snippet.py", max_length=255)

    @field_validator("language")
    @classmethod
    def supported_language(cls, value: str) -> str:
        value = ALIASES.get(value.lower().strip(), value.lower().strip())
        if value not in SUPPORTED_LANGUAGES:
            raise ValueError(f"اللغة غير مدعومة حاليًا. اللغات المتاحة: {', '.join(sorted(SUPPORTED_LANGUAGES))}")
        return value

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
