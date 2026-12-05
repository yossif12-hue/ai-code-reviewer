from __future__ import annotations

import re
from dataclasses import dataclass

@dataclass
class RawFinding:
    rule_id: str
    category: str
    severity: str
    line: int
    column: int
    title: str
    message: str
    suggestion: str


def _finding(rule, category, severity, line, column, title, message, suggestion):
    return RawFinding(rule, category, severity, max(1, line), max(1, column), title, message, suggestion)


def analyze_generic(code: str, language: str) -> list[RawFinding]:
    findings: list[RawFinding] = []
    lines = code.splitlines()
    extension_name = {"javascript":"JavaScript", "typescript":"TypeScript", "java":"Java", "c":"C", "cpp":"C++", "csharp":"C#", "go":"Go", "rust":"Rust", "php":"PHP", "ruby":"Ruby", "kotlin":"Kotlin", "swift":"Swift", "bash":"Bash", "sql":"SQL"}.get(language, language)
    # Balanced delimiters are a useful cross-language syntax smoke test, not a compiler.
    stack = []
    pairs = {')':'(', ']':'[', '}':'{'}
    for line_no, line in enumerate(lines, 1):
        for col, char in enumerate(line, 1):
            if char in '([{': stack.append((char, line_no, col))
            elif char in pairs:
                if not stack or stack[-1][0] != pairs[char]:
                    findings.append(_finding("GEN001", "syntax", "high", line_no, col, "قوس غير متوازن", f"يوجد قوس {char} غير متطابق في كود {extension_name}.", "راجع الأقواس في هذا السطر وقم بتشغيل compiler/linter الخاص باللغة."))
                else: stack.pop()
        if len(line) > 120:
            findings.append(_finding("GEN002", "quality", "low", line_no, 121, "سطر طويل", "السطر يتجاوز 120 حرفًا وقد يصعب قراءته.", "قسّم السطر إلى تعبيرات أصغر أو استخدم formatter اللغة."))
        if re.search(r"\b(TODO|FIXME)\b", line, re.I):
            findings.append(_finding("GEN003", "quality", "info", line_no, 1, "مهمة مؤجلة", "توجد ملاحظة TODO/FIXME في المصدر.", "حوّل الملاحظة إلى مهمة واضحة أو نفّذها قبل الإصدار."))
        if re.search(r"\b(eval|exec)\s*\(", line):
            findings.append(_finding("GEN004", "security", "high", line_no, 1, "تنفيذ ديناميكي", "eval/exec قد يحول مدخلات غير موثوقة إلى كود قابل للتنفيذ.", "استبدله بمحلل آمن أو قائمة عمليات مسموحة صراحة."))
        if re.search(r"(password|api[_-]?key|secret|token)\s*[:=]\s*[\"']", line, re.I):
            findings.append(_finding("GEN005", "security", "high", line_no, 1, "سر مضمّن في المصدر", "يبدو أن قيمة حساسة محفوظة داخل الكود.", "استخدم متغيرات البيئة أو مدير أسرار ولا ترفع القيمة إلى Git."))
        if re.search(r"console\.log\s*\(|print\s*\(|System\.out\.print", line) and language in {"javascript", "typescript", "java"}:
            findings.append(_finding("GEN006", "quality", "low", line_no, 1, "أثر تصحيح متروك", "طباعة السجلات قد تكشف تفاصيل أو تلوث مخرجات الإنتاج.", "استخدم logger مضبوط المستوى واحذف سجلات التصحيح قبل النشر."))
        if language == "sql" and re.search(r"(select|update|delete).*\+|\+.*(select|where)", line, re.I):
            findings.append(_finding("GEN007", "security", "high", line_no, 1, "تركيب SQL ديناميكي", "ضم مدخلات إلى SQL قد يسبب SQL injection.", "استخدم prepared statements أو parameterized queries."))
        if language != "sql" and re.search(r"(?:select|insert|update|delete|from|where)[^\n]*(?:\+|\$\{|\.format\(|concat\s*\()", line, re.I):
            findings.append(_finding("GEN007", "security", "high", line_no, 1, "تركيب SQL ديناميكي", "ضم مدخلات إلى SQL قد يسبب SQL injection.", "استخدم prepared statements أو parameterized queries."))
    if stack:
        char, line, col = stack[-1]
        findings.append(_finding("GEN008", "syntax", "high", line, col, "قوس غير مغلق", f"القوس {char} لم يُغلق.", "أغلق القوس وشغّل compiler/linter الخاص بلغة {extension_name}."))
    return findings
