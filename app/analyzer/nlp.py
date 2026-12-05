from __future__ import annotations

import ast
import re
import tokenize
from io import StringIO


def analyze_comments(code: str, tree=None, language: str = "python") -> dict:
    comments: list[str] = []
    todos = fixmes = 0
    if language in {"python", "ruby", "bash", "yaml"}:
        try:
            for token in tokenize.generate_tokens(StringIO(code).readline):
                if token.type == tokenize.COMMENT:
                    comments.append(token.string.lstrip("# ").strip())
        except (IndentationError, tokenize.TokenError):
            comments = re.findall(r"#([^\n]*)", code)
    else:
        comments = [x.strip() for x in re.findall(r"//([^\n]*)|/\*([\s\S]*?)\*/", code) for x in x if x.strip()]
        if language == "sql":
            comments += [x.strip() for x in re.findall(r"--([^\n]*)", code)]
    todos = sum(bool(re.search(r"\bTODO\b", item, re.I)) for item in comments)
    fixmes = sum(bool(re.search(r"\bFIXME\b", item, re.I)) for item in comments)
    docstrings = 0
    if tree is not None:
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and ast.get_docstring(node):
                docstrings += 1
    words = " ".join(comments).lower()
    arabic = len(re.findall(r"[\u0600-\u06ff]", words))
    latin = len(re.findall(r"[a-zA-Z]", words))
    detected_language = "العربية" if arabic > latin else "English" if latin else "غير محددة"
    avg = round(sum(len(item) for item in comments) / len(comments), 1) if comments else 0.0
    code_lines = max(1, len(code.splitlines()))
    score = min(100, int((docstrings * 22) + (min(len(comments), max(1, code_lines // 5)) * 8) + (20 if avg >= 18 else 0)))
    if not comments and not docstrings:
        summary = "لا توجد تعليقات أو توثيقات كافية؛ أضف شرحًا للأجزاء المعقدة."
    elif todos or fixmes:
        summary = "توجد ملاحظات TODO/FIXME تحتاج إلى متابعة قبل اعتبار الكود مكتملًا."
    else:
        summary = "التعليقات والتوثيقات تساعد على فهم الكود بدرجة مناسبة."
    return {"comments": len(comments), "docstrings": docstrings, "todos": todos, "fixmes": fixmes,
            "average_comment_length": avg, "documentation_score": score,
            "detected_language": detected_language, "summary": summary}
