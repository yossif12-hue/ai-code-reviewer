from __future__ import annotations

import ast
import time
from collections import Counter
from .python_analyzer import analyze_tree, RawFinding as PythonFinding
from .generic_analyzer import analyze_generic, RawFinding as GenericFinding
from .nlp import analyze_comments

WEIGHTS = {"critical": 25, "high": 15, "medium": 8, "low": 3, "info": 1}
SUPPORTED_LANGUAGES = {"python", "javascript", "typescript", "java", "c", "cpp", "csharp", "go", "rust", "php", "ruby", "kotlin", "swift", "bash", "sql"}


def analyze_code(code: str, filename: str = "snippet.py", language: str = "python") -> dict:
    started = time.perf_counter()
    findings = []
    tree = None
    if language == "python":
        try:
            tree = ast.parse(code, filename=filename)
        except SyntaxError as exc:
            findings.append(PythonFinding("SYN001", "syntax", "critical", exc.lineno or 1, exc.offset or 1, "خطأ في صياغة Python", exc.msg or "خطأ في بناء الصياغة", "راجع القوس أو النقطتين أو المسافة البادئة في السطر المشار إليه."))
        if tree is not None:
            findings.extend(analyze_tree(tree, code))
    else:
        findings = analyze_generic(code, language)
    insights = analyze_comments(code, tree, language)
    penalty = sum(WEIGHTS.get(item.severity, 1) for item in findings)
    score = max(0, min(100, 100 - penalty))
    counts = Counter(item.category for item in findings)
    summary = "لم يتم العثور على مشكلات واضحة بالقواعد الحالية. شغّل compiler/linter واختبارات المشروع أيضًا." if not findings else f"تم العثور على {len(findings)} ملاحظة، وأكثر تصنيف ظاهر هو {counts.most_common(1)[0][0]}. راجع النتائج حسب الشدة قبل الدمج."
    return {"filename": filename, "language": language, "score": score, "lines": len(code.splitlines()),
            "findings": [item.__dict__ for item in findings], "comment_insights": insights,
            "summary": summary, "duration_ms": round((time.perf_counter() - started) * 1000, 2)}


def analyze_python(code: str, filename: str = "snippet.py") -> dict:
    return analyze_code(code, filename, "python")
