# دليل المساهمة في مشروع مُخطِّط (Contributing Guide)

أهلاً بك! يسعدنا جداً مساهمتك في تطوير **مُخطِّط (FlowChart School)** لمساعدة المزيد من الطلاب والمعلمين في المدارس العربية.

## 1. إعداد بيئة التطوير

```bash
git clone https://github.com/ahmoeali/FlowChart.git
cd FlowChart
pip install -r requirements.txt
pip install pytest
```

## 2. خطوات المساهمة

1. قم بعمل **Fork** للمستودع على GitHub.
2. أنشئ فرعاً جديداً لميزتك أو إصلاحك:
   ```bash
   git checkout -b feature/my-improvement
   ```
3. نفّذ تعديلاتك مع الحفاظ على:
   - بساطة الواجهة ووضوحها لطلاب المرحلة الإعدادية (13–15 عاماً).
   - دعم اللغة العربية واتجاه العرض من اليمين إلى اليسار (**RTL**).
   - إبقاء رابط المستودع الرسمي (`GITHUB_REPO_URL`) ثابتاً في `flowchart_app/constants.py`.
4. تأكد من نجاح جميع الاختبارات الآلية قبل إرسال التعديل:
   ```bash
   pytest -v
   ```
5. ارفع التغييرات وافتح **Pull Request** مع وصف واضح للمشكلة أو الميزة المضافة.

## 3. الإبلاغ عن مشكلة أو اقتراح ميزة

يرجى استخدام قوالب البلاغات والاقتراحات داخل `.github/ISSUE_TEMPLATE/` عند فتح أي Issue جديدة في المستودع.

---

## English Quick Guide

1. Fork `https://github.com/ahmoeali/FlowChart` and clone your fork.
2. Create a feature branch: `git checkout -b feature/short-name`.
3. Install dependencies: `pip install -r requirements.txt pytest`.
4. Make your changes (preserving RTL Arabic UX and the immutable `GITHUB_REPO_URL`).
5. Run `pytest -v` and ensure all tests pass.
6. Open a Pull Request describing your changes clearly.
