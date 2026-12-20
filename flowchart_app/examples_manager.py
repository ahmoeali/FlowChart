"""إدارة الأمثلة والتمارين الجاهزة من المنهج وتمارين المعلم المخصصة."""

import copy
import json
import time

from .settings_manager import get_data_dir

BUILTIN_EXAMPLES = [
    {
        "id": "ex_sum_two",
        "title": "1. جمع عددين وطباعة الناتج",
        "badge": "مثال أساسي (متسلسل)",
        "description": "إدخال قيمتين (أ = 2، ب = 3)، ثم حساب المجموع (ج = أ + ب) وطباعة الناتج (ج).",
        "graph": {
            "nodes": [
                {"id": "n_start", "type": "start", "x": 290, "y": 40, "data": {"label": "بداية"}},
                {
                    "id": "n_input",
                    "type": "input",
                    "x": 290,
                    "y": 155,
                    "data": {
                        "vars": [
                            {"name": "أ", "mode": "fixed", "value": 2},
                            {"name": "ب", "mode": "fixed", "value": 3},
                        ]
                    },
                },
                {
                    "id": "n_proc",
                    "type": "process",
                    "x": 290,
                    "y": 270,
                    "data": {"targetVar": "ج", "leftOperand": "أ", "operator": "+", "rightOperand": "ب"},
                },
                {
                    "id": "n_out",
                    "type": "output",
                    "x": 290,
                    "y": 385,
                    "data": {"outputType": "var", "varName": "ج", "customText": ""},
                },
                {"id": "n_end", "type": "end", "x": 290, "y": 500, "data": {"label": "نهاية"}},
            ],
            "connections": [
                {"id": "c1", "from": "n_start", "fromPort": "out", "to": "n_input"},
                {"id": "c2", "from": "n_input", "fromPort": "out", "to": "n_proc"},
                {"id": "c3", "from": "n_proc", "fromPort": "out", "to": "n_out"},
                {"id": "c4", "from": "n_out", "fromPort": "out", "to": "n_end"},
            ],
        },
    },
    {
        "id": "ex_loop_double",
        "title": "2. حلقة مضاعفة العدد حتى يتجاوز 10",
        "badge": "مثال الحلقة التكرارية 🔁",
        "description": "يحسب (ج = أ + ب)، ثم يتحقق هل (ج > 10)؟ إذا كان (لا) يضاعف قيمة أ (أ = أ × 2) ويعيد الحساب.",
        "graph": {
            "nodes": [
                {"id": "n_start", "type": "start", "x": 345, "y": 35, "data": {"label": "بداية"}},
                {
                    "id": "n_input",
                    "type": "input",
                    "x": 345,
                    "y": 145,
                    "data": {
                        "vars": [
                            {"name": "أ", "mode": "fixed", "value": 2},
                            {"name": "ب", "mode": "fixed", "value": 3},
                        ]
                    },
                },
                {
                    "id": "n_sum",
                    "type": "process",
                    "x": 345,
                    "y": 255,
                    "data": {"targetVar": "ج", "leftOperand": "أ", "operator": "+", "rightOperand": "ب"},
                },
                {
                    "id": "n_check",
                    "type": "decision",
                    "x": 340,
                    "y": 368,
                    "data": {"leftOperand": "ج", "comparator": ">", "rightOperand": "10"},
                },
                {
                    "id": "n_double",
                    "type": "process",
                    "x": 80,
                    "y": 380,
                    "data": {"targetVar": "أ", "leftOperand": "أ", "operator": "*", "rightOperand": "2"},
                },
                {
                    "id": "n_print",
                    "type": "output",
                    "x": 345,
                    "y": 510,
                    "data": {"outputType": "var", "varName": "ج", "customText": ""},
                },
                {"id": "n_end", "type": "end", "x": 345, "y": 620, "data": {"label": "نهاية"}},
            ],
            "connections": [
                {"id": "c1", "from": "n_start", "fromPort": "out", "to": "n_input"},
                {"id": "c2", "from": "n_input", "fromPort": "out", "to": "n_sum"},
                {"id": "c3", "from": "n_sum", "fromPort": "out", "to": "n_check"},
                {"id": "c4", "from": "n_check", "fromPort": "no", "to": "n_double"},
                {"id": "c5", "from": "n_double", "fromPort": "out", "to": "n_sum"},
                {"id": "c6", "from": "n_check", "fromPort": "yes", "to": "n_print"},
                {"id": "c7", "from": "n_print", "fromPort": "out", "to": "n_end"},
            ],
        },
    },
    {
        "id": "ex_compare_two",
        "title": "3. المقارنة بين عددين وطباعة الأكبر",
        "badge": "مثال التفرع الشرطي 🔀",
        "description": "إدخال عددين (أ = 8، ب = 5) والتحقق من الشرط (هل أ > ب؟) لطباعة العدد الأكبر بينهما.",
        "graph": {
            "nodes": [
                {"id": "n_start", "type": "start", "x": 345, "y": 40, "data": {"label": "بداية"}},
                {
                    "id": "n_input",
                    "type": "input",
                    "x": 345,
                    "y": 155,
                    "data": {
                        "vars": [
                            {"name": "أ", "mode": "fixed", "value": 8},
                            {"name": "ب", "mode": "fixed", "value": 5},
                        ]
                    },
                },
                {
                    "id": "n_dec",
                    "type": "decision",
                    "x": 340,
                    "y": 275,
                    "data": {"leftOperand": "أ", "comparator": ">", "rightOperand": "ب"},
                },
                {
                    "id": "n_out_a",
                    "type": "output",
                    "x": 345,
                    "y": 425,
                    "data": {"outputType": "var", "varName": "أ", "customText": ""},
                },
                {
                    "id": "n_out_b",
                    "type": "output",
                    "x": 95,
                    "y": 425,
                    "data": {"outputType": "var", "varName": "ب", "customText": ""},
                },
                {"id": "n_end", "type": "end", "x": 345, "y": 565, "data": {"label": "نهاية"}},
            ],
            "connections": [
                {"id": "c1", "from": "n_start", "fromPort": "out", "to": "n_input"},
                {"id": "c2", "from": "n_input", "fromPort": "out", "to": "n_dec"},
                {"id": "c3", "from": "n_dec", "fromPort": "yes", "to": "n_out_a"},
                {"id": "c4", "from": "n_dec", "fromPort": "no", "to": "n_out_b"},
                {"id": "c5", "from": "n_out_a", "fromPort": "out", "to": "n_end"},
                {"id": "c6", "from": "n_out_b", "fromPort": "out", "to": "n_end"},
            ],
        },
    },
    {
        "id": "ex_rect_area",
        "title": "4. حساب مساحة المستطيل (الطول × العرض)",
        "badge": "تطبيق رياضي 📐",
        "description": "إدخال الطول (س = 6) والعرض (ص = 4) وحساب المساحة (ج = س × ص) ثم طباعتها.",
        "graph": {
            "nodes": [
                {"id": "n_start", "type": "start", "x": 290, "y": 40, "data": {"label": "بداية"}},
                {
                    "id": "n_input",
                    "type": "input",
                    "x": 290,
                    "y": 155,
                    "data": {
                        "vars": [
                            {"name": "س", "mode": "fixed", "value": 6},
                            {"name": "ص", "mode": "fixed", "value": 4},
                        ]
                    },
                },
                {
                    "id": "n_proc",
                    "type": "process",
                    "x": 290,
                    "y": 270,
                    "data": {"targetVar": "ج", "leftOperand": "س", "operator": "*", "rightOperand": "ص"},
                },
                {
                    "id": "n_out",
                    "type": "output",
                    "x": 290,
                    "y": 385,
                    "data": {"outputType": "var", "varName": "ج", "customText": ""},
                },
                {"id": "n_end", "type": "end", "x": 290, "y": 500, "data": {"label": "نهاية"}},
            ],
            "connections": [
                {"id": "c1", "from": "n_start", "fromPort": "out", "to": "n_input"},
                {"id": "c2", "from": "n_input", "fromPort": "out", "to": "n_proc"},
                {"id": "c3", "from": "n_proc", "fromPort": "out", "to": "n_out"},
                {"id": "c4", "from": "n_out", "fromPort": "out", "to": "n_end"},
            ],
        },
    },
]


class ExamplesManager:
    def __init__(self):
        self.custom_file = get_data_dir() / "teacher_examples.json"

    def load_teacher_examples(self) -> list:
        if not self.custom_file.exists():
            return []
        try:
            data = json.loads(self.custom_file.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _save_teacher_examples(self, items: list):
        try:
            self.custom_file.write_text(
                json.dumps(items, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass

    def add_teacher_example(self, title: str, graph_data: dict):
        items = self.load_teacher_examples()
        items.append(
            {
                "id": f"teacher_{int(time.time() * 1000)}",
                "title": title,
                "badge": "تمرين المعلم 👨‍🏫",
                "description": "مخطط مضاف بواسطة معلم المادة للتدريب العملي.",
                "graph": copy.deepcopy(graph_data),
                "isCustom": True,
            }
        )
        self._save_teacher_examples(items)

    def delete_teacher_example(self, ex_id: str):
        items = [x for x in self.load_teacher_examples() if x.get("id") != ex_id]
        self._save_teacher_examples(items)

    def get_all_examples(self) -> list:
        return copy.deepcopy(BUILTIN_EXAMPLES) + self.load_teacher_examples()
