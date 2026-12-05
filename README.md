# AI Code Reviewer

أداة ويب لمراجعة الأكواد تساعد المطور على فهم الأخطاء وتحسينها. تحتوي على محلل Python عميق باستخدام AST، ومحلل متعدد اللغات قابل للتوسعة للغات JavaScript وTypeScript وJava وC وC++ وC# وGo وRust وPHP وRuby وKotlin وSwift وBash وSQL. لا ينفّذ التطبيق الكود المرفوع؛ بل يعطي مؤشرات ساكنة واقتراحات قابلة للفهم.

## ماذا يستطيع النظام؟

يمكن للمستخدم اختيار اللغة أو رفع ملف، ثم الحصول على درجة جودة، رقم السطر، شدة المشكلة، تصنيفها، تفسيرها، واقتراح إصلاح. يدعم الإصدار الحالي تحليل الصياغة العامة، الأسرار المضمّنة، `eval/exec`، SQL الديناميكي، سجلات التصحيح، الأقواس غير المتوازنة، الأسطر الطويلة، وTODO/FIXME عبر اللغات. Python لديه قواعد أعمق تشمل AST ومقارنات `is` و`except` العام والدوال الطويلة ومخاطر النظام.

تحليل التعليقات يعمل مع `#` و`//` و`/* */` و`--`، ويعرض عدد التعليقات وTODO/FIXME ومؤشر التوثيق واللغة التقريبية. يمكن استخدام النتائج لمساعدة الشخص في الإصلاح، لكنها لا تدّعي أنها compiler أو linter كامل لكل لغة.

## لقطات شاشة حقيقية

الصور التالية مأخوذة من تشغيل فعلي للواجهة وتحليل كود حقيقي من أمثلة المشروع، وليست صورًا مولّدة أو بيانات وهمية:

![واجهة Signal Console](docs/screenshots/dashboard.webp)

![تقرير التحليل](docs/screenshots/report.webp)

## التشغيل المحلي

يتطلب المشروع Python 3.11 أو أحدث:

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 3000
```

افتح `http://127.0.0.1:3000`. توثيق OpenAPI متاح في `/docs`، وفحص الصحة في `/api/health`، وقائمة اللغات في `/api/languages`.

## Docker

```bash
docker build -t ai-code-reviewer .
docker run --rm -p 3000:3000 ai-code-reviewer
```

## API

`POST /api/analyze` يقبل:

```json
{"code":"const value = eval(input);", "language":"javascript", "filename":"service.js"}
```

الاستجابة تحتوي `score`, `findings`, `comment_insights`, `summary`, و`duration_ms`. الحد الأقصى لحجم الكود 200,000 حرف. اللغات المدعومة موجودة في `GET /api/languages`، ويمكن إرسال aliases مثل `js`, `ts`, `py`, `go`, و`c++`.

## الاختبارات واختبار الضغط

```bash
pytest -q
python scripts/stress_test.py --requests 100 --concurrency 10
python scripts/intensive_test.py
```

الجولة الثقيلة الثانية تستخدم `samples/complex_review.py` و`samples/complex_review.js` وتتحقق من SQL الديناميكي و`eval` والأسرار والتعليقات المتداخلة. اختبار `intensive_test.py` يضيف fuzzing وUnicode وحدود الحجم وجميع اللغات. سجل النتائج الكامل موجود في [TEST_REPORT.md](TEST_REPORT.md). آخر جولة حققت 12 اختبارًا ناجحًا، و300/300 طلب ناجح بضغط متزامن، و100/100 طلب ناجح مع كود Python كبير، و1,020 طلبًا عشوائيًا/قريبًا من الحد بدون فشل غير متوقع. اختبار الضغط محلي ومحدود؛ يقيس استجابة API ولا يمثل قدرة نشر إنتاجية أو حماية من إساءة الاستخدام. قبل النشر الحقيقي أضف rate limiting ومصادقة ومراقبة، وشغّل compiler/linter الأصلي لكل لغة في بيئة معزولة إذا أردت تحققًا نحويًا كاملًا.

## البنية

`app/analyzer/python_analyzer.py` يحتوي قواعد AST، و`app/analyzer/generic_analyzer.py` يحتوي قواعد cross-language، و`app/analyzer/nlp.py` يحلل التعليقات، و`app/analyzer/engine.py` ينسق النتائج. `frontend/` يحتوي واجهة Signal Console، و`samples/` أمثلة، و`tests/` اختبارات الوحدة والـ API واللغات المتعددة.

## الأمان والحدود

لا ينفذ التطبيق الكود المرسل ولا يحتاج إلى مفاتيح خارجية. القواعد heuristic وليست إثباتًا لغياب الثغرات. لا ترفع أسرارًا حقيقية. إضافة دعم لغة جديدة تعني إضافة قواعدها واختباراتها؛ لا توجد أداة ساكنة واحدة تستطيع فهم كل framework أو semantics في كل لغة بنسبة 100% بدون compiler وcontext واختبارات خاصة باللغة.
