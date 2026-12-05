# AI Code Reviewer

أداة ويب خفيفة لتحليل كود Python واكتشاف مشكلات الصياغة والمنطق والأمان والأداء وجودة الكود، مع اقتراحات عملية وتحليل NLP خفيف للتعليقات وdocstrings. الأداة تعتمد على تحليل ساكن قابل للتفسير؛ لا تعتبر بديلًا عن اختبارات الوحدة أو مراجعة المطور.

## لقطات شاشة

واجهة المحرر والتقرير متاحة في الصور التالية:

![واجهة Signal Console](docs/screenshots/dashboard.webp)

![تقرير التحليل](docs/screenshots/report.webp)

## المزايا

تتضمن الواجهة محررًا للكود، رفع ملفات `.py`، تقرير جودة من 100، تصنيفًا للشدة، أرقام الأسطر، تفسيرًا عربيًا، اقتراحًا للإصلاح، وتحليلًا للتعليقات وTODO/FIXME. الإصدار الأول مخصص لـ Python، والبنية تسمح بإضافة محللات لغات أخرى لاحقًا.

## التشغيل المحلي

يتطلب المشروع Python 3.11 أو أحدث. أنشئ بيئة افتراضية ثم ثبّت المتطلبات:

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 3000
```

افتح `http://127.0.0.1:3000`. توثيق OpenAPI متاح في `/docs`، وفحص الصحة في `/api/health`.

## Docker

```bash
docker build -t ai-code-reviewer .
docker run --rm -p 3000:3000 ai-code-reviewer
```

## API

`POST /api/analyze` يقبل JSON مثل:

```json
{"code":"def add(a,b):\\n return a+b", "language":"python", "filename":"example.py"}
```

تتضمن الاستجابة `score`, `findings`, `comment_insights`, `summary`, و`duration_ms`. الحد الأقصى لحجم الكود 200,000 حرف. الإصدارة الحالية تقبل Python فقط.

## الاختبارات واختبار الضغط

```bash
pytest -q
python scripts/stress_test.py --requests 100 --concurrency 10
```

اختبار الضغط محلي ومحدود؛ يقيس زمن الاستجابة ومعدل النجاح ولا يمثل قدرة نشر إنتاجية أو حماية من إساءة الاستخدام. قبل النشر الحقيقي أضف rate limiting ومصادقة ومراقبة.

## البنية

`app/analyzer/python_analyzer.py` يحتوي قواعد AST، و`app/analyzer/nlp.py` يحلل التعليقات، و`app/analyzer/engine.py` ينسق النتائج، بينما `frontend/` يحتوي واجهة Signal Console. `samples/` أمثلة تحليل و`tests/` اختبارات الوحدة والـ API.

## الأمان والحدود

لا ينفذ التطبيق الكود المرسل؛ يقرأه ويحلله فقط. رغم ذلك، لا ترفع أسرارًا حقيقية إلى أي خدمة. القواعد الحالية heuristic وليست إثباتًا لغياب الثغرات. طبقة LLM اختيارية مستقبلية ويمكن إضافتها خلف provider مع timeouts وredaction.
