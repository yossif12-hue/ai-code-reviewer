from __future__ import annotations

import ast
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


def finding(rule, category, severity, node, title, message, suggestion):
    return RawFinding(rule, category, severity, max(1, getattr(node, "lineno", 1)), max(1, getattr(node, "col_offset", 0) + 1), title, message, suggestion)


def analyze_tree(tree: ast.AST, code: str) -> list[RawFinding]:
    findings: list[RawFinding] = []
    source_lines = code.splitlines()
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            findings.append(finding("PY001", "quality", "medium", node, "استثناء عام جدًا", "التقاط كل الاستثناءات قد يخفي أخطاء غير متوقعة.", "التقط أنواع الاستثناءات المتوقعة وسجّل السياق المناسب."))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "eval":
            findings.append(finding("SEC001", "security", "critical", node, "استخدام eval", "تنفيذ نصوص ديناميكية قد يسمح بحقن كود خطير.", "استبدل eval بمحلل بيانات آمن أو خريطة صريحة للقيم المسموحة."))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "exec":
            findings.append(finding("SEC002", "security", "high", node, "استخدام exec", "تنفيذ كود ديناميكي يصعّب التدقيق وقد يسبب ثغرة.", "أعد تصميم التدفق باستخدام دوال أو أوامر مسموحة صراحة."))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in {"system", "popen"}:
            findings.append(finding("SEC003", "security", "high", node, "استدعاء أوامر النظام", "تمرير مدخلات المستخدم إلى أوامر النظام قد يؤدي إلى command injection.", "استخدم subprocess بقائمة معاملات ثابتة وتحقق من المدخلات."))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in {"execute", "executemany", "executescript"} and node.args:
            query = node.args[0]
            if isinstance(query, (ast.BinOp, ast.JoinedStr, ast.Call)):
                findings.append(finding("SEC005", "security", "high", node, "استعلام SQL ديناميكي", "تركيب استعلام SQL من أجزاء أو قيم ديناميكية قد يسبب SQL injection.", "استخدم parameterized queries أو prepared statements بدل تركيب النص."))
        if isinstance(node, ast.Compare):
            for op in node.ops:
                if isinstance(op, (ast.Is, ast.IsNot)) and any(isinstance(c, ast.Constant) and isinstance(c.value, (str, int, float, bool)) for c in node.comparators):
                    findings.append(finding("PY002", "logic", "medium", node, "مقارنة قيمة باستخدام is", "المعامل is مخصص لمقارنة الهوية وليس القيمة.", "استخدم == أو != لمقارنة القيم."))
        if isinstance(node, ast.For) and isinstance(node.iter, ast.Call) and isinstance(node.iter.func, ast.Name) and node.iter.func.id == "range":
            if len(node.iter.args) == 1 and isinstance(node.iter.args[0], ast.Call):
                findings.append(finding("PERF001", "performance", "low", node, "حساب مكلف داخل range", "التعبير داخل range يعاد حسابه قبل بدء الحلقة.", "احسب القيمة مرة واحدة قبل الحلقة إذا كانت لا تتغير."))
        if isinstance(node, ast.FunctionDef):
            if len(node.args.args) > 8:
                findings.append(finding("QLT001", "quality", "medium", node, "دالة بمعاملات كثيرة", "كثرة المعاملات تزيد صعوبة الاستخدام والاختبار.", "اجمع الإعدادات في كائن أو dataclass واضح."))
            if len(node.body) > 45:
                findings.append(finding("QLT002", "quality", "low", node, "دالة طويلة", "الدالة طويلة نسبيًا وقد تجمع أكثر من مسؤولية.", "قسّمها إلى دوال صغيرة ذات أسماء توضّح مسؤوليتها."))
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            if re.search(r"(password|secret|api[_-]?key|token)", " ".join(getattr(t, "id", "") for t in node.targets), re.I):
                findings.append(finding("SEC004", "security", "high", node, "سر مضمّن في المصدر", "يبدو أن قيمة حساسة محفوظة مباشرة داخل الكود.", "انقل السر إلى متغير بيئي أو مدير أسرار ولا ترفعه إلى Git."))
    for index, line in enumerate(source_lines, 1):
        if len(line) > 120:
            findings.append(RawFinding("QLT003", "quality", "low", index, 121, "سطر طويل", "السطر يتجاوز 120 حرفًا وقد يصعب قراءته.", "قسّم السطر إلى تعبيرات أو معاملات متعددة."))
        if "TODO" in line or "FIXME" in line:
            findings.append(RawFinding("QLT004", "quality", "info", index, max(1, line.find("TODO") + 1 if "TODO" in line else line.find("FIXME") + 1), "مهمة مؤجلة", "توجد ملاحظة TODO/FIXME في المصدر.", "حوّل الملاحظة إلى مهمة واضحة أو نفّذها قبل الإصدار."))
    return findings
