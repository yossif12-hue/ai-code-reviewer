from __future__ import annotations

import ast
import re
import time
from collections import Counter
from .python_analyzer import analyze_tree, RawFinding as PythonFinding
from .generic_analyzer import analyze_generic, RawFinding as GenericFinding
from .nlp import analyze_comments
from ..models import SUPPORTED_LANGUAGES  # noqa: F401  (single source of truth, re-exported)

WEIGHTS = {"critical": 25, "high": 15, "medium": 8, "low": 3, "info": 1}

def _not_code_finding(language: str):
    message = f"The input does not look like valid {language} source code. It may be plain text or an incomplete snippet."
    suggestion = "Select the correct language and provide a complete code snippet with its surrounding context."
    return GenericFinding("GEN000", "quality", "high", 1, 1, "Input is not recognizable as code", message, suggestion)


_PYTHON_HINT = re.compile(
    r"[=()\[\]{}]"
    r"|^\s*(?:def|class)\s+\w+"
    r"|^\s*(?:if|elif|while|for|with|except)\b.*:\s*$"
    r"|^\s*(?:try|else|finally)\s*:"
    r"|^\s*from\s+[\w.]+\s+import\b|^\s*import\s+[\w.]+\s*$",
    re.M,
)


def _python_text_looks_like_code(code: str) -> bool:
    """For text that is *not* valid Python: is it broken code, or just prose?"""
    return bool(_PYTHON_HINT.search(code))


def _looks_like_code(code: str, language: str, tree) -> bool:
    stripped = code.strip()
    if not stripped:
        return False
    if language == "python":
        if tree is None:
            return False
        # A lone identifier or literal is valid Python syntax, but is usually a
        # pasted sentence/word rather than a useful source snippet to review.
        if len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr):
            value = tree.body[0].value
            if isinstance(value, (ast.Name, ast.Constant)):
                return False
        return any(isinstance(node, (ast.Call, ast.Assign, ast.AnnAssign, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom, ast.If, ast.For, ast.While, ast.Return, ast.With, ast.Try, ast.BinOp, ast.Compare)) for node in ast.walk(tree))
    markers = {
        "javascript": r"\b(const|let|var|function|class|import|export|return)\b|=>|[{};]",
        "typescript": r"\b(const|let|var|function|class|interface|type|import|export|return)\b|=>|[{};]",
        "java": r"\b(class|public|private|static|void|import|package|return)\b|[{};]",
        "c": r"#include|\b(int|void|char|struct|return)\b|[{};]",
        "cpp": r"#include|\b(std|class|template|int|void|return)\b|[{};]",
        "csharp": r"\b(namespace|class|public|private|static|using|return)\b|[{};]",
        "go": r"\b(package|func|import|type|struct|return|var)\b|[{}]",
        "rust": r"\b(fn|let|mut|use|struct|impl|pub|match|return)\b|[{};]",
        "php": r"<\?php|\$[A-Za-z_]|\b(function|class|return|echo)\b|[{};]",
        "ruby": r"\b(class|module|def|end|require|do|return)\b|\|[^|]*\|",
        "kotlin": r"\b(fun|class|object|val|var|import|return|when)\b|[{};]",
        "swift": r"\b(func|class|struct|let|var|import|return|guard)\b|[{};]",
        "bash": r"^#!|\b(if|then|fi|for|do|done|case|function|export)\b|\$[A-Za-z_{]",
        "sql": r"\b(select|insert|update|delete|create|alter|drop|with|from|where)\b",
    }
    return bool(re.search(markers.get(language, r"[{}();]"), stripped, re.I | re.M))


def analyze_code(code: str, filename: str = "snippet.py", language: str = "python") -> dict:
    started = time.perf_counter()
    findings = []
    tree = None
    unparsable_prose = False
    if language == "python":
        try:
            tree = ast.parse(code, filename=filename)
        except (SyntaxError, ValueError, RecursionError, MemoryError) as exc:
            if _python_text_looks_like_code(code):
                line = getattr(exc, "lineno", None) or 1
                column = getattr(exc, "offset", None) or 1
                message = getattr(exc, "msg", None) or "خطأ في بناء الصياغة"
                findings.append(PythonFinding("SYN001", "syntax", "critical", line, column, "خطأ في صياغة Python", message, "راجع القوس أو النقطتين أو المسافة البادئة في السطر المشار إليه."))
            else:
                unparsable_prose = True  # prose, not broken code: report GEN000 only
        if tree is not None:
            findings.extend(analyze_tree(tree, code))
    else:
        findings = analyze_generic(code, language)
    broken_python = language == "python" and tree is None and not unparsable_prose  # SYN001 already explains it
    if unparsable_prose or (not broken_python and not _looks_like_code(code, language, tree)):
        findings.insert(0, _not_code_finding(language))
    insights = analyze_comments(code, tree, language)
    penalty = sum(WEIGHTS.get(item.severity, 1) for item in findings)
    score = 0 if any(item.rule_id == "GEN000" for item in findings) else max(0, min(100, 100 - penalty))
    counts = Counter(item.category for item in findings)
    summary = "The input does not look like source code for the selected language. Choose the correct language and provide a complete snippet." if any(item.rule_id == "GEN000" for item in findings) else "لم يتم العثور على مشكلات واضحة بالقواعد الحالية. شغّل compiler/linter واختبارات المشروع أيضًا." if not findings else f"تم العثور على {len(findings)} ملاحظة، وأكثر تصنيف ظاهر هو {counts.most_common(1)[0][0]}. راجع النتائج حسب الشدة قبل الدمج."
    return {"filename": filename, "language": language, "score": score, "lines": len(code.splitlines()),
            "findings": [item.__dict__ for item in findings], "comment_insights": insights,
            "summary": summary, "duration_ms": round((time.perf_counter() - started) * 1000, 2)}


def analyze_python(code: str, filename: str = "snippet.py") -> dict:
    return analyze_code(code, filename, "python")
