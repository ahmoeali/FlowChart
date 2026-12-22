"""إدارة إعدادات البرنامج وبيانات الطالب (بدون خلط الصوت أو الواجهة)."""

import copy
import json
import os
import sys
from pathlib import Path
from typing import Optional

from PyQt5.QtCore import QObject, pyqtSignal

from .constants import DEFAULT_COLORS, DEFAULT_SETTINGS, EASTERN_DIGITS
from .services.sound_service import SoundService, WindowsBeepSoundService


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
    except OSError:
        fallback = Path(os.environ.get("APPDATA", str(Path.home()))) / "FlowChart_School"
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback


class SettingsManager(QObject):
    settingsChanged = pyqtSignal()
    studentInfoChanged = pyqtSignal()

    def __init__(self, parent=None, sound_service: Optional[SoundService] = None):
        super().__init__(parent)
        self.data_dir = get_data_dir()
        self.config_file = self.data_dir / "school_config.json"
        self.student_file = self.data_dir / "student_info.json"
        self.teacher_unlocked_session = False
        self.settings = self._load_settings()
        self.student_info = self._load_student_info()
        self.sound_service: SoundService = sound_service or WindowsBeepSoundService(
            lambda: bool(self.settings.get("muteAudio"))
        )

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
                    if isinstance(data.get("fontSize"), str):
                        digits = "".join(ch for ch in data["fontSize"] if ch.isdigit())
                        px = int(digits) if digits else 16
                        data["fontSize"] = max(10, min(20, round(px * 0.8)))
            except (OSError, ValueError, TypeError):
                pass
        data.pop("githubUrl", None)
        return data

    def update_settings(self, updates: dict):
        """تحديث الإعدادات بشكل منضبط وحفظها وإطلاق إشعار التغيير."""
        sanitized = copy.deepcopy(updates)
        sanitized.pop("githubUrl", None)
        if "colors" in sanitized and isinstance(sanitized["colors"], dict):
            merged_colors = copy.deepcopy(self.settings.get("colors", DEFAULT_COLORS))
            merged_colors.update(sanitized["colors"])
            sanitized["colors"] = merged_colors
        self.settings.update(sanitized)
        self.save_settings()

    def save_settings(self):
        self.settings.pop("githubUrl", None)
        try:
            self.config_file.write_text(
                json.dumps(self.settings, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass
        self.settingsChanged.emit()

    def _load_student_info(self) -> dict:
        default = {"name": "", "className": "", "projectTitle": "مخطط انسيابي"}
        if self.student_file.exists():
            try:
                raw = json.loads(self.student_file.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    default.update(raw)
            except (OSError, ValueError, TypeError):
                pass
        return default

    def set_student_info(self, info: dict):
        self.student_info.update(info)
        try:
            self.student_file.write_text(
                json.dumps(self.student_info, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError:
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
        self.sound_service.play(kind)
