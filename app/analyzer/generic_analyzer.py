from __future__ import annotations

import re
from dataclasses import dataclass

from .scanner import scan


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


LANGUAGE_NAMES = {"javascript": "JavaScript", "typescript": "TypeScript", "java": "Java", "c": "C", "cpp": "C++",
                  "csharp": "C#", "go": "Go", "rust": "Rust", "php": "PHP", "ruby": "Ruby", "kotlin": "Kotlin",
                  "swift": "Swift", "bash": "Bash", "sql": "SQL"}

PAIRS = {")": "(", "]": "[", "}": "{"}

# eval/exec style dynamic execution. `.exec(` is RegExp#exec in JS/TS, so it is excluded there.
_DYNAMIC_EXEC = {
    "javascript": re.compile(r"(?<![.\w])eval\s*\(|\bnew\s+Function\s*\("),
    "typescript": re.compile(r"(?<![.\w])eval\s*\(|\bnew\s+Function\s*\("),
    "bash": re.compile(r"(?:^|[;&|(])\s*eval\s"),
}
_DEFAULT_DYNAMIC_EXEC = re.compile(r"\b(?:eval|exec)\s*\(")

_SHELL_EXEC = {
    "php": re.compile(r"\b(?:system|shell_exec|passthru|popen|proc_open)\s*\("),
    "c": re.compile(r"\b(?:system|popen)\s*\("),
    "cpp": re.compile(r"\b(?:system|popen)\s*\("),
    "ruby": re.compile(r"\bsystem\s*\(|%x[({\[]|\bIO\.popen\b|\bKernel\.system\b"),
}

_DEBUG_OUTPUT = {
    "javascript": re.compile(r"\bconsole\.(?:log|debug)\s*\("),
    "typescript": re.compile(r"\bconsole\.(?:log|debug)\s*\("),
    "java": re.compile(r"\bSystem\.(?:out|err)\.print"),
    "rust": re.compile(r"\bdbg!\s*[(\[{]"),
    "php": re.compile(r"\b(?:var_dump|print_r)\s*\("),
}

_UNSAFE_HTML = re.compile(r"\.(?:inner|outer)HTML\s*\+?=(?!=)|\bdocument\.write(?:ln)?\s*\(|\bdangerouslySetInnerHTML\b|\.insertAdjacentHTML\s*\(")

_SECRET = re.compile(r"""(?:password|passwd|api[_-]?key|secret|token)["']?\s*(?:=>|[:=])\s*["'][^"'\s][^"']*["']""", re.I)

# A line that really looks like an SQL statement (not just a stray "from"/"where" word).
_SQL_SHAPE = re.compile(r"\bselect\b.+\bfrom\b|\binsert\s+into\b|\bupdate\b.+\bset\b|\bdelete\s+from\b", re.I)
_SQL_DYNAMIC = re.compile(
    r"\+|\$\{|\.format\s*\(|\bconcat\s*\("      # concatenation / templates / format()
    r"|\"\s*\.\s*\$|\$[A-Za-z_]\w*\s*\.\s*\""     # PHP: "..." . $id
    r"|\"[^\"]*\$[A-Za-z_]\w*[^\"]*\""                # "...$id..." interpolation ($1 placeholders are fine)
    r"|#\{",                                        # Ruby interpolation
    re.I,
)


def _dynamic_sql(line: str, language: str) -> bool:
    if not _SQL_SHAPE.search(line):
        return False
    if language == "sql":
        return "+" in line
    return bool(_SQL_DYNAMIC.search(line))


def analyze_generic(code: str, language: str) -> list[RawFinding]:
    findings: list[RawFinding] = []
    name = LANGUAGE_NAMES.get(language, language)
    scanned = scan(code, language)
    original = code.split("\n")
    no_comments = scanned.no_comments.split("\n")
    no_strings = scanned.no_strings.split("\n")

    exec_pattern = _DYNAMIC_EXEC.get(language, _DEFAULT_DYNAMIC_EXEC)
    shell_pattern = _SHELL_EXEC.get(language)
    debug_pattern = _DEBUG_OUTPUT.get(language)

    # Balanced delimiters are a useful cross-language syntax smoke test, not a compiler.
    # Strings, comments and regex literals are blanked first so they cannot unbalance it.
    stack: list[tuple[str, int, int]] = []
    for line_no, line in enumerate(no_strings, 1):
        for col, char in enumerate(line, 1):
            if char in "([{":
                stack.append((char, line_no, col))
            elif char in PAIRS:
                if stack and stack[-1][0] == PAIRS[char]:
                    stack.pop()
                elif language == "bash" and char == ")":
                    continue  # `case x in a) ... ;;` uses unmatched `)`
                else:
                    findings.append(_finding("GEN001", "syntax", "high", line_no, col, "قوس غير متوازن",
                                             f"يوجد قوس {char} غير متطابق في كود {name}.",
                                             "راجع الأقواس في هذا السطر وقم بتشغيل compiler/linter الخاص باللغة."))

    for line_no, text in enumerate(original, 1):
        code_line = no_strings[line_no - 1] if line_no <= len(no_strings) else ""
        literal_line = no_comments[line_no - 1] if line_no <= len(no_comments) else ""
        if len(text.rstrip("\r")) > 120:
            findings.append(_finding("GEN002", "quality", "low", line_no, 121, "سطر طويل",
                                     "السطر يتجاوز 120 حرفًا وقد يصعب قراءته.",
                                     "قسّم السطر إلى تعبيرات أصغر أو استخدم formatter اللغة."))
        if exec_pattern.search(code_line):
            findings.append(_finding("GEN004", "security", "high", line_no, 1, "تنفيذ ديناميكي",
                                     "eval/exec قد يحول مدخلات غير موثوقة إلى كود قابل للتنفيذ.",
                                     "استبدله بمحلل آمن أو قائمة عمليات مسموحة صراحة."))
        if shell_pattern and shell_pattern.search(code_line):
            findings.append(_finding("GEN010", "security", "high", line_no, 1, "استدعاء أوامر النظام",
                                     "تمرير مدخلات غير موثوقة إلى أمر نظام قد يؤدي إلى command injection.",
                                     "استخدم واجهات تمرر المعاملات كقائمة، وتحقق من المدخلات أو استخدم قائمة أوامر مسموحة."))
        if language in {"javascript", "typescript"} and _UNSAFE_HTML.search(code_line):
            findings.append(_finding("GEN009", "security", "medium", line_no, 1, "إدراج HTML مباشر",
                                     "إسناد نص إلى innerHTML أو document.write قد يسمح بـ XSS إذا كان يحتوي مدخلات مستخدم.",
                                     "استخدم textContent أو أنشئ العناصر عبر DOM، أو نظّف المحتوى بمكتبة مثل DOMPurify."))
        if _SECRET.search(literal_line):
            findings.append(_finding("GEN005", "security", "high", line_no, 1, "سر مضمّن في المصدر",
                                     "يبدو أن قيمة حساسة محفوظة داخل الكود.",
                                     "استخدم متغيرات البيئة أو مدير أسرار ولا ترفع القيمة إلى Git."))
        if debug_pattern and debug_pattern.search(code_line):
            findings.append(_finding("GEN006", "quality", "low", line_no, 1, "أثر تصحيح متروك",
                                     "طباعة السجلات قد تكشف تفاصيل أو تلوث مخرجات الإنتاج.",
                                     "استخدم logger مضبوط المستوى واحذف سجلات التصحيح قبل النشر."))
        if _dynamic_sql(literal_line, language):
            findings.append(_finding("GEN007", "security", "high", line_no, 1, "تركيب SQL ديناميكي",
                                     "ضم مدخلات إلى SQL قد يسبب SQL injection.",
                                     "استخدم prepared statements أو parameterized queries."))

    # TODO/FIXME are only reported when they appear inside comments.
    for start_line, text in scanned.comments:
        for offset, part in enumerate(text.split("\n")):
            if re.search(r"\b(TODO|FIXME)\b", part, re.I):
                findings.append(_finding("GEN003", "quality", "info", start_line + offset, 1, "مهمة مؤجلة",
                                         "توجد ملاحظة TODO/FIXME في المصدر.",
                                         "حوّل الملاحظة إلى مهمة واضحة أو نفّذها قبل الإصدار."))

    if stack:
        char, line, col = stack[-1]
        findings.append(_finding("GEN008", "syntax", "high", line, col, "قوس غير مغلق", f"القوس {char} لم يُغلق.",
                                 f"أغلق القوس وشغّل compiler/linter الخاص بلغة {name}."))
    findings.sort(key=lambda item: (item.line, item.column))
    return findings
