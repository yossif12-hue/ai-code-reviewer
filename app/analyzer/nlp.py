from __future__ import annotations

import re
import tokenize
from io import StringIO


def analyze_comments(code: str, tree) -> dict:
    comments: list[str] = []
    todos = fixmes = 0
    try:
        tokens = tokenize.generate_tokens(StringIO(code).readline)
        for token in tokens:
            if token.type == tokenize.COMMENT:
                text = token.string.lstrip("# ").strip()
                comments.append(text)
                todos += int(bool(re.search(r"\bTODO\b", text, re.I)))
                fixmes += int(bool(re.search(r"\bFIXME\b", text, re.I)))
    except (IndentationError, tokenize.TokenError):
        comments = re.findall(r"#([^\n]*)", code)

    docstrings = 0
    for node in __import__("ast").walk(tree) if tree else []:
        if isinstance(node, (getattr(__import__("ast"), "Module"), getattr(__import__("ast"), "FunctionDef"), getattr(__import__("ast"), "AsyncFunctionDef"), getattr(__import__("ast"), "ClassDef"))):
            if __import__("ast").get_docstring(node):
                docstrings += 1

    words = " ".join(comments).lower()
    arabic = len(re.findall(r"[\u0600-\u06ff]", words))
    latin = len(re.findall(r"[a-zA-Z]", words))
    detected_language = "العربية" if arabic > latin else "English" if latin else "غير محددة"
    avg = round(sum(len(item) for item in comments) / len(comments), 1) if comments else 0.0
    code_lines = max(1, len(code.splitlines()))
    score = min(100, int((docstrings * 22) + (min(len(comments), code_lines // 5) * 8) + (20 if avg >= 18 else 0)))
    if not comments and not docstrings:
        summary = "لا توجد تعليقات أو توثيقات كافية؛ أضف شرحًا للأجزاء المعقدة."
    elif todos or fixmes:
        summary = "توجد ملاحظات TODO/FIXME تحتاج إلى متابعة قبل اعتبار الكود مكتملًا."
    else:
        summary = "التعليقات والتوثيقات تساعد على فهم الكود بدرجة مناسبة."
    return {"comments": len(comments), "docstrings": docstrings, "todos": todos, "fixmes": fixmes,
            "average_comment_length": avg, "documentation_score": score,
            "detected_language": detected_language, "summary": summary}
