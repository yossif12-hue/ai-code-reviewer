# AI Code Reviewer — خطة التنفيذ والتصميم

## التنفيذ
- **Backend:** FastAPI مع نقاط `POST /api/analyze` و`GET /api/health` و`GET /api/languages` وواجهة ثابتة من `frontend/`.
- **محلل Python:** `ast` و`tokenize` لاكتشاف أخطاء الصياغة، الأخطاء المنطقية المحتملة، مخاطر الأمان، الأداء وجودة الكود.
- **محلل متعدد اللغات:** قواعد cross-language قابلة للتوسعة للغات JavaScript وTypeScript وJava وC وC++ وC# وGo وRust وPHP وRuby وKotlin وSwift وBash وSQL، تشمل الأقواس غير المتوازنة والأسرار وeval/exec وSQL الديناميكي وTODO والسجلات والأسطر الطويلة.
- **NLP خفيف:** تحليل التعليقات والـ docstrings، اللغة، كثافة التعليقات، TODO/FIXME، ومؤشرات الوضوح.
- **حدود واضحة:** المحلل العام يساعد ويفسر ولا يدّعي استبدال compiler/linter؛ التحقق الكامل لكل لغة يحتاج أدواتها الأصلية وبيئة معزولة واختبارات خاصة.
- **الجودة:** نماذج Pydantic، حد لحجم الكود، اختبارات وحدة وAPI ومتعددة اللغات، وفحص ضغط مضمّن.

## التصميم — Signal Console
- **Design Movement:** لوحات مراقبة الأنظمة + محررات الأكواد الاحترافية.
- **Core Principles:** وضوح بصري عالٍ، مؤشرات دلالية، كثافة معلومات منظمة، واستجابة سريعة.
- **Color Philosophy:** خلفية خضراء-سوداء عميقة للتركيز، كهرماني للتنبيه، سماوي للمعلومات، وألوان نجاح/خطر لا تعتمد على اللون وحده.
- **Layout Paradigm:** شريط علوي مختصر، مساحة عمل مقسمة إلى محرر ونتائج، وتدفق رأسي للتفاصيل بدل شبكة بطاقات متساوية.
- **Signature Elements:** خط مؤشر أخطاء على جانب المحرر، شريط جودة دائري، وبطاقات نتائج ذات شريط تصنيف.
- **Interaction Philosophy:** اختيار اللغة والأمثلة الحقيقية قبل التحليل، وكل نتيجة تعرض رقم السطر والسبب والإصلاح.
- **Animation:** انتقالات قصيرة 160ms، نبض خفيف لمؤشر التحليل، ولا توجد حركة مشتتة.
- **Typography System:** Cairo للعربية وIBM Plex Mono للكود والمؤشرات.
- **Brand Essence:** مراجع كود عملي يساعد المطور على فهم المشكلة وإصلاحها بسرعة. الشخصية: دقيق، هادئ، مفيد.
- **Brand Voice:** العناوين مباشرة مثل «اعرف أين تكمن المشكلة» و«تحليل قابل للتنفيذ، لا ضوضاء».
- **Wordmark & Logo:** قوس AST متصل بعلامة تحقق صغيرة داخل مربع مستدير.
- **Signature Brand Color:** `#F59E0B` كهرماني Signal Amber.

## البنية
```text
app/
  main.py              # FastAPI app and static serving
  models.py            # Request/response contracts and language aliases
  analyzer/
    engine.py          # orchestration by language
    python_analyzer.py # AST/tokenize rules
    generic_analyzer.py# cross-language rules
    nlp.py             # comments/docstrings analysis
frontend/
  index.html app.js styles.css
public/manus-routes.json
samples/
docs/screenshots/
tests/
  test_analyzer.py test_api.py test_multilanguage.py
scripts/stress_test.py
Dockerfile requirements.txt README.md .env.example
```
