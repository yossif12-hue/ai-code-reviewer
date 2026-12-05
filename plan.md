# AI Code Reviewer — خطة التنفيذ والتصميم

## التنفيذ
- **Backend:** FastAPI مع نقطة `POST /api/analyze` لتحليل Python، ونقطة صحة `GET /api/health`، وواجهة ثابتة من `frontend/`.
- **محرك التحليل:** `ast` و`tokenize` و`py_compile` لاكتشاف أخطاء الصياغة، الأخطاء المنطقية المحتملة، مخاطر الأمان، مشاكل الأداء وجودة الكود.
- **NLP خفيف:** تحليل التعليقات والـ docstrings، اللغة، كثافة التعليقات، TODO/FIXME، ومؤشرات الوضوح.
- **قابلية التوسع:** طبقة محللات قابلة للإضافة حسب اللغة، مع إبقاء Python هو المحلل الكامل في الإصدار الأول.
- **الجودة:** نماذج Pydantic، حدود لحجم الكود، اختبارات وحدة وAPI، واختبار ضغط مضمّن.

## التصميم — Signal Console
- **Design Movement:** لوحات مراقبة الأنظمة + محررات الأكواد الاحترافية.
- **Core Principles:** وضوح بصري عالٍ، مؤشرات دلالية، كثافة معلومات منظمة، واستجابة سريعة.
- **Color Philosophy:** خلفية خضراء-سوداء عميقة للتركيز، كهرماني للتنبيه، سماوي للمعلومات، وألوان نجاح/خطر لا تعتمد على اللون وحده.
- **Layout Paradigm:** شريط علوي مختصر، مساحة عمل مقسمة إلى محرر ونتائج، وتدفق رأسي للتفاصيل بدل شبكة بطاقات متساوية.
- **Signature Elements:** خط مؤشر أخطاء على جانب المحرر، شريط جودة دائري، وبطاقات نتائج ذات شريط تصنيف.
- **Interaction Philosophy:** كل نتيجة قابلة للانتقال إلى السطر المتأثر، وكل إجراء يعرض حالة واضحة بدون مفاجآت.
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
  models.py            # Request/response contracts
  analyzer/
    engine.py          # orchestration
    python_analyzer.py # AST/tokenize rules
    nlp.py             # comments/docstrings analysis
frontend/
  index.html app.js styles.css
public/manus-routes.json
samples/
tests/
  test_analyzer.py test_api.py
scripts/stress_test.py
Dockerfile requirements.txt README.md .env.example
```
