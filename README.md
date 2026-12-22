<div align="center">

# 💠 مُخطِّط — FlowChart School

**تطبيق سطح مكتب تعليمي تفاعلي ومفتوح المصدر لتعلّم المخططات الانسيابية باللغة العربية لطلاب المرحلة الإعدادية (13–15 عاماً)**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PyQt5](https://img.shields.io/badge/GUI-PyQt5-41CD52?logo=qt&logoColor=white)](https://www.riverbankcomputing.com/software/pyqt/)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?logo=windows&logoColor=white)](https://github.com/ahmoeali/FlowChart/releases)
[![RTL](https://img.shields.io/badge/Language-Arabic%20(RTL)-0ea5e9)](https://github.com/ahmoeali/FlowChart)
[![License: MIT](https://img.shields.io/badge/License-MIT-f59e0b.svg)](LICENSE)

<br />

[![تحميل البرنامج لنظام Windows](https://img.shields.io/badge/⬇️_تحميل_البرنامج_مباشرة-FlowChart__School.exe_(Windows)-10b981?style=for-the-badge)](https://github.com/ahmoeali/FlowChart/releases/latest)

</div>

---

## ⬇️ التحميل المباشر للمدارس والمعلمين (بدون تثبيت Python)

1. افتح صفحة **[آخر إصدار (Releases)](https://github.com/ahmoeali/FlowChart/releases/latest)**.
2. حمّل الملف **`FlowChart_School.exe`** من قسم **Assets**.
3. شغّل الملف بنقرتين مباشرة على حاسوب المدرسة (يعمل دون إنترنت أو أي متطلبات إضافية).

---

## ✨ نظرة عامة

يهدف **مُخطِّط (FlowChart School)** إلى سد الفجوة في مختبرات الحاسوب بالمدارس الإعدادية عبر توفير أداة عملية بسيطة، حديثة، وممتعة تدعم اللغة العربية بالكامل (**RTL**) دون تعقيدات البرامج الهندسية أو الحاجة للاتصال بالإنترنت.

يعمل التطبيق كبرنامج سطح مكتب أصلي (**Native Desktop Application**) مبني بلغة **Python + PyQt5**، ويمكن توزيعه كملف تنفيذي واحد مستقل (`FlowChart_School.exe`).

---

## 📸 لقطات من التطبيق

### النافذة الرئيسية وتنفيذ حلقة تكرارية خطوة بخطوة
![النافذة الرئيسية وتنفيذ الحلقة التكرارية](docs/screenshots/main_window.png)

<p align="center">
  <img src="docs/screenshots/smart_editor.png" alt="المحرر المرئي الذكي" width="48%" />
  &nbsp;
  <img src="docs/screenshots/teacher_settings.png" alt="لوحة إعدادات المعلم المحمية" width="48%" />
</p>

---

## 🚀 أبرز المميزات

- **واجهة عربية أصلية (RTL) مصممة للطلاب (13–15 عاماً):**
  - لوحة أشكال هندسية ملونة على اليمين (البداية، الإدخال، العملية الحسابية، القرار/الشرط، الطباعة، النهاية، ونقطة الربط) مع السحب والإفلات أو الإضافة بنقرة واحدة.
  - مساحة رسم تفاعلية (`QGraphicsView`) تدعم توصيل الأسهم المغناطيسية الذكية وتوجيه الحلقات التكرارية (`نعم` / `لا`)، بالإضافة للتكبير/التصغير والتراجع/الإعادة (`Ctrl+Z` / `Ctrl+Y`).
  - لوحة متابعة حية على اليسار تعرض **العمليات المنفذة**، **النواتج خطوة بخطوة**، **القيم الحالية في الذاكرة**، **شاشة الطباعة**، وتبويب **الخوارزمية النصية** المتولدة تلقائياً.
- **المحرر المرئي الذكي (Smart Block Editor):**
  - اختيار المتغيرات (`أ`، `ب`، `ج`، `س`، `ص`، `مجموع`، `عداد`) والعمليات الحسابية (`+`، `-`، `×`، `÷`) والشروط (`>`، `<`، `=`، `≥`، `≤`، `≠`) بأزرار واضحة تمنع الأخطاء الإملائية ومشكلة انعكاس رموز المقارنة مع العربية.
- **التنفيذ المرئي البطيء والخطوي:**
  - تشغيل تلقائي مع شريط للتحكم بالسرعة (`🐢 بطيء — سريع 🚀`) أو تنفيذ **خطوة بخطوة (`⏭️`)** مناسب جداً لشرح المعلم على السبورة.
  - نقطة مضيئة متحركة على الأسهم وتلوين كل خطوة بلون مميز أثناء التنفيذ، مع حماية ذكية من الحلقات اللانهائية واكتشاف الأخطاء بالعربية.
- **حفظ المشاريع وتصدير الواجبات:**
  - حفظ واسترجاع مشاريع الطلاب بصيغة `.flow` مع **الحفظ التلقائي الفوري (Auto-Save)**.
  - تصدير المخطط وسجل العمليات والنواتج كصورة `PNG` عالية الدقة تحمل اسم المدرسة واسم الطالب والصف.
- **ثلاث سمات عرض مريحة:**
  - الوضع النهاري المريح، الوضع الليلي الداكن (**Dark Mode**)، و**وضع السبورة الذكية / البروجكتور** عالي التباين.
- **لوحة إعدادات المعلم المحمية بكلمة سر (`🔒`):**
  - كلمة السر الافتراضية للمعلم: **`FlowChart`** (ويمكن تغييرها من داخل اللوحة).
  - تعديل اسم المدرسة/المعمل، اختيار شكل الأرقام (`1, 2, 3` أو `١، ٢، ٣`)، قفل الألوان والخطوط الافتراضية للطلاب، كتم الأصوات في المعمل، وإضافة تمارين جديدة إلى مكتبة الأمثلة الجاهزة.

---

## 📁 هيكل المشروع

```text
FlowChart/
├── flowchart_app/              # حزمة التطبيق الرئيسية (Python + PyQt5)
│   ├── domain/                 # منطق النطاق النقي (بدون أي اعتماد على PyQt5)
│   │   ├── expressions.py          # تقييم المعادلات والمقارنات والتحقق والخوارزمية
│   │   ├── interpreter.py          # محرك التنفيذ النقي (FlowInterpreter + InputProvider)
│   │   └── models.py               # نماذج البيانات (Dataclasses)
│   ├── services/               # طبقة الخدمات والإدخال/الإخراج
│   │   ├── flow_repository.py      # حفظ/فتح ملفات .flow والحفظ التلقائي
│   │   ├── history.py              # سجل التراجع والإعادة (HistoryStack)
│   │   ├── png_exporter.py         # تصدير تقارير PNG عالية الدقة
│   │   └── sound_service.py        # خدمة المؤثرات الصوتية القابلة للاستبدال
│   ├── widgets/                # مكونات الواجهة المعزولة
│   │   ├── monitor_panel.py        # لوحة العمليات والنواتج والذاكرة والخوارزمية
│   │   ├── shapes_palette.py       # لوحة الأشكال القابلة للسحب والإضافة
│   │   └── toast_overlay.py        # شريط الإشعارات العائم
│   ├── dialogs/                # النوافذ المنبثقة
│   │   ├── examples_dialog.py      # نافذة الأمثلة الجاهزة
│   │   ├── node_editor_dialog.py   # المحرر المرئي الذكي للأشكال
│   │   ├── settings_dialog.py      # إعدادات المظهر ولوحة المعلم
│   │   └── student_info_dialog.py  # بيانات الطالب والإدخال التفاعلي
│   ├── canvas_widget.py        # مساحة الرسم التفاعلية (QGraphicsView)
│   ├── constants.py            # الثوابت ورابط المستودع الرسمي
│   ├── examples_manager.py     # إدارة أمثلة المنهج وتمارين المعلم
│   ├── executor.py             # منسّق التنفيذ والرسوم المتحركة (Qt Orchestrator)
│   ├── graphics_items.py       # الأشكال الهندسية والأسهم الذكية (بإشارات Qt)
│   ├── main_window.py          # نقطة التجميع (Composition Root)
│   ├── settings_manager.py     # إدارة الإعدادات وبيانات الطالب
│   └── styles.py               # أنماط QSS (نهاري / ليلي / بروجكتور)
├── docs/screenshots/           # لقطات شاشة التطبيق
├── tests/                      # الاختبارات الآلية (pytest)
│   ├── test_app.py                 # اختبارات الواجهة والتكامل
│   └── test_domain.py              # اختبارات الوحدة النقية (بدون Qt)
├── .github/ISSUE_TEMPLATE/     # قوالب البلاغات والاقتراحات
├── main.py                     # نقطة تشغيل التطبيق
├── build_exe.py                # سكربت بناء الملف التنفيذي (PyInstaller)
├── requirements.txt            # الاعتماديات البرمجية
├── CHANGELOG.md                # سجل التغييرات والإصدارات
├── CONTRIBUTING.md             # دليل المساهمة في المشروع
└── LICENSE                     # رخصة MIT
```

---

## 🛠️ التشغيل والتطوير

### 1. تثبيت المتطلبات
```bash
git clone https://github.com/ahmoeali/FlowChart.git
cd FlowChart
pip install -r requirements.txt
```

### 2. تشغيل التطبيق من المصدر
```bash
python main.py
```

### 3. تشغيل الاختبارات الآلية
```bash
pytest -v
```

### 4. بناء الملف التنفيذي المستقل (`FlowChart_School.exe`)
```bash
python build_exe.py
```
> يقوم السكربت ببناء ملف `FlowChart_School.exe` مستقل يعمل مباشرة على أجهزة Windows في مختبر المدرسة بدون الحاجة لتثبيت Python أو اتصال بالإنترنت.

---

## 🤝 المساهمة والترخيص

نرحب بمساهمات المعلمين والمطورين! يمكنك الاطلاع على [CONTRIBUTING.md](CONTRIBUTING.md) لطريقة المشاركة، أو فتح Issue عبر قوالب المستودع.

هذا المشروع مفتوح المصدر ومرخص بموجب رخصة [MIT](LICENSE).

---

## 🇬🇧 English Summary

**FlowChart School (`مُخطِّط`)** is an open-source **Python + PyQt5** native desktop application built specifically for middle-school students (ages 13–15) to learn flowcharts in **Arabic (RTL)** offline in school computer labs.

- **Features:** Drag-and-drop magnetic flowchart canvas, smart visual block editor (no RTL comparison symbol flipping), slow/step-by-step animated execution with live Operations/Results/Memory trace panels, automatic Arabic pseudocode generation, `.flow` project save/load with auto-save, high-resolution `PNG` report export, Light/Dark/Projector themes, and a password-protected Teacher Panel (default password: `FlowChart`).
- **Quick Start:** `pip install -r requirements.txt && python main.py`
- **Build Standalone EXE:** `python build_exe.py`
- **Repository:** https://github.com/ahmoeali/FlowChart
