"""الثوابت والقيم الافتراضية لتطبيق مُخطِّط."""

import sys
from pathlib import Path

# رابط المستودع الرسمي ثابت وغير قابل للتغيير من قبل أي مستخدم بأي نوع من الصلاحيات
GITHUB_REPO_URL = "https://github.com/ahmoeali/FlowChart"


def get_resource_path(relative_path: str) -> Path:
    """الحصول على مسار الموارد (مثل الأيقونة) سواء أثناء التطوير أو داخل ملف PyInstaller."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / relative_path
    return Path(__file__).resolve().parent.parent / relative_path

DEFAULT_COLORS = {
    "start": "#10b981",
    "end": "#f43f5e",
    "input": "#0ea5e9",
    "process": "#6366f1",
    "decision": "#f59e0b",
    "output": "#14b8a6",
    "connector": "#64748b",
}

DEFAULT_SETTINGS = {
    "theme": "light",  # "light" | "dark" | "projector"
    "gridMode": "both",  # "both" | "show" | "none"
    "fontFamily": "Segoe UI",  # "Segoe UI" | "Tahoma" | "Courier New"
    "fontSize": 13,  # pt: 11, 13, 15, 18
    "shapeTextColor": "#0f172a",
    "colors": dict(DEFAULT_COLORS),
    # إعدادات المعلم الحساسة
    "teacherPassword": "FlowChart",
    "schoolName": "مختبر الحاسوب المدرسي — المرحلة الإعدادية",
    "numeralFormat": "western",  # "western" (123) | "eastern" (١٢٣)
    "maxLoopSteps": 60,
    "lockStudentColors": False,
    "muteAudio": False,
}

COMMON_VARS = ["أ", "ب", "ج", "س", "ص", "مجموع", "عداد"]

OPERATORS = [
    ("+", "➕ جمع (+)", "+"),
    ("-", "➖ طرح (-)", "-"),
    ("*", "✖️ ضرب (×)", "×"),
    ("/", "➗ قسمة (÷)", "÷"),
    ("assign", "🔢 قيمة ثابتة فقط (=)", ""),
]

COMPARATORS = [
    (">", "أكبر من", ">"),
    ("<", "أصغر من", "<"),
    ("==", "يساوي", "="),
    (">=", "أكبر أو يساوي", "≥"),
    ("<=", "أصغر أو يساوي", "≤"),
    ("!=", "لا يساوي", "≠"),
]

STEP_HIGHLIGHT_COLORS = [
    "#fef08a",  # أصفر مشرق
    "#bae6fd",  # سماوي فاتح
    "#ddd6fe",  # بنفسجي فاتح
    "#bbf7d0",  # أخضر نعناعي
    "#fed7aa",  # برتقالي خوخي
    "#fbcfe8",  # وردي ناعم
]

SHAPE_DEFS = [
    ("start", "بداية المخطط", "نقطة انطلاق البرنامج"),
    ("input", "إدخال بيانات 📥", "تحديد أو قراءة قيم المتغيرات"),
    ("process", "عملية حسابية 🧮", "جمع، طرح، ضرب، قسمة"),
    ("decision", "قرار / تحقق 🔀", "مقارنة يتفرع منها (نعم / لا)"),
    ("output", "طباعة ناتج 📤", "إظهار النتيجة مثل (اطبع ج)"),
    ("end", "نهاية المخطط", "إيقاف وإنهاء البرنامج"),
    ("connector", "نقطة ربط ⚪", "لتجميع مسارات الأسهم"),
]

EASTERN_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
WESTERN_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def get_operator_symbol(op: str) -> str:
    for code, _label, sym in OPERATORS:
        if code == op:
            return sym
    return op


def get_comparator_info(cmp_code: str):
    for code, label, sym in COMPARATORS:
        if code == cmp_code:
            return code, label, sym
    return COMPARATORS[0]


def get_decision_visual_glyph(cmp_code: str) -> str:
    """الرمز المرئي عند الرسم من اليسار لليمين: [الطرف الثاني] [الرمز] [الطرف الأول]."""
    mapping = {
        ">": "<",   # الفتحة نحو اليمين (الطرف الأول أكبر)
        "<": ">",   # الفتحة نحو اليسار (الطرف الأول أصغر)
        ">=": "≤",  # الفتحة نحو اليمين
        "<=": "≥",  # الفتحة نحو اليسار
        "==": "=",
        "!=": "≠",
    }
    return mapping.get(cmp_code, "<")
