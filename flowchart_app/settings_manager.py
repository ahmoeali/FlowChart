"""إدارة إعدادات البرنامج وبيانات الطالب والأصوات."""

import copy
import json
import os
import sys
import threading
from pathlib import Path

from PyQt5.QtCore import QObject, pyqtSignal

from .constants import DEFAULT_COLORS, DEFAULT_SETTINGS, EASTERN_DIGITS


def get_data_dir() -> Path:
    """مسار قابل للكتابة لحفظ إعدادات المعلم والتمارين والحفظ التلقائي."""
    if getattr(sys, "frozen", False):
        base_dir = Path(sys.executable).resolve().parent
    else:
        base_dir = Path(__file__).resolve().parent.parent

    test_file = base_dir / ".write_test"
    try:
        test_file.write_text("ok", encoding="utf-8")
        test_file.unlink()
        return base_dir
    except Exception:
        fallback = Path(os.environ.get("APPDATA", str(Path.home()))) / "FlowChart_School"
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback


class SettingsManager(QObject):
    settingsChanged = pyqtSignal()
    studentInfoChanged = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.data_dir = get_data_dir()
        self.config_file = self.data_dir / "school_config.json"
        self.student_file = self.data_dir / "student_info.json"
        self.teacher_unlocked_session = False
        self.settings = self._load_settings()
        self.student_info = self._load_student_info()

    def _load_settings(self) -> dict:
        data = copy.deepcopy(DEFAULT_SETTINGS)
        if self.config_file.exists():
            try:
                raw = json.loads(self.config_file.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    raw.pop("githubUrl", None)  # تجاهل أي رابط GitHub قديم تماماً
                    colors = dict(DEFAULT_COLORS)
                    if isinstance(raw.get("colors"), dict):
                        colors.update(raw["colors"])
                    data.update(raw)
                    data["colors"] = colors
                    # تحويل أحجام الخطوط النصية القديمة (مثل "16px") إن وجدت إلى أرقام نقاط
                    if isinstance(data.get("fontSize"), str):
                        digits = "".join(ch for ch in data["fontSize"] if ch.isdigit())
                        px = int(digits) if digits else 16
                        data["fontSize"] = max(10, min(20, round(px * 0.8)))
            except Exception:
                pass
        data.pop("githubUrl", None)
        return data

    def save_settings(self):
        self.settings.pop("githubUrl", None)
        try:
            self.config_file.write_text(
                json.dumps(self.settings, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass
        self.settingsChanged.emit()

    def _load_student_info(self) -> dict:
        default = {"name": "", "className": "", "projectTitle": "مخطط انسيابي"}
        if self.student_file.exists():
            try:
                raw = json.loads(self.student_file.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    default.update(raw)
            except Exception:
                pass
        return default

    def set_student_info(self, info: dict):
        self.student_info.update(info)
        try:
            self.student_file.write_text(
                json.dumps(self.student_info, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass
        self.studentInfoChanged.emit()

    def format_num(self, val) -> str:
        if val is None:
            return ""
        text = str(val)
        if isinstance(val, float) and val.is_integer():
            text = str(int(val))
        if self.settings.get("numeralFormat") == "eastern":
            return text.translate(EASTERN_DIGITS)
        return text

    def play_sound(self, kind: str):
        if self.settings.get("muteAudio"):
            return

        def _beep():
            try:
                import winsound

                if kind == "step":
                    winsound.Beep(560, 70)
                elif kind == "pop":
                    winsound.Beep(460, 50)
                elif kind == "success":
                    winsound.Beep(523, 90)
                    winsound.Beep(659, 90)
                    winsound.Beep(784, 150)
                elif kind == "error":
                    winsound.Beep(240, 140)
                    winsound.Beep(190, 180)
            except Exception:
                pass

        threading.Thread(target=_beep, daemon=True).start()
