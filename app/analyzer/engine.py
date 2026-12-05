from __future__ import annotations

import ast
import time
import traceback
from collections import Counter
from .python_analyzer import analyze_tree, RawFinding
from .nlp import analyze_comments

WEIGHTS = {"critical": 25, "high": 15, "medium": 8, "low": 3, "info": 1}


def analyze_python(code: str, filename: str = "snippet.py") -> dict:
    started = time.perf_counter()
    findings: list[RawFinding] = []
    tree = None
    try:
        tree = ast.parse(code, filename=filename)
    except SyntaxError as exc:
        line = exc.lineno or 1
        col = exc.offset or 1
        message = exc.msg or "خطأ في بناء الصياغة"
        findings.append(RawFinding("SYN001", "syntax", "critical", line, col, "خطأ في صياغة Python", message, "راجع القوس أو النقطتين أو المسافة البادئة في السطر المشار إليه."))
    except (IndentationError, TabError) as exc:
        findings.append(RawFinding("SYN002", "syntax", "critical", exc.lineno or 1, exc.offset or 1, "مسافة بادئة غير صحيحة", str(exc), "استخدم مسافات متسقة وتجنب خلط tabs مع spaces."))
    if tree is not None:
        findings.extend(analyze_tree(tree, code))
    insights = analyze_comments(code, tree)
    penalty = sum(WEIGHTS.get(item.severity, 1) for item in findings)
    score = max(0, min(100, 100 - penalty))
    counts = Counter(item.category for item in findings)
    if not findings:
        summary = "لم يتم العثور على مشكلات واضحة بالقواعد الحالية. شغّل الاختبارات وراجع المتطلبات الوظيفية أيضًا."
    else:
        top = counts.most_common(1)[0][0]
        summary = f"تم العثور على {len(findings)} ملاحظة، وأكثر تصنيف ظاهر هو {top}. راجع النتائج حسب الشدة قبل الدمج."
    return {"filename": filename, "language": "python", "score": score,
            "lines": len(code.splitlines()), "findings": [item.__dict__ for item in findings],
            "comment_insights": insights, "summary": summary,
            "duration_ms": round((time.perf_counter() - started) * 1000, 2)}
