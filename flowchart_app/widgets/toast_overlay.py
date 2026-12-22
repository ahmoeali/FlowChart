"""شريط الإشعارات العائم (Toast Overlay)."""

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import QLabel


class ToastOverlay(QLabel):
    def __init__(self, parent_window):
        super().__init__(parent_window)
        self._parent_window = parent_window
        self.setAlignment(Qt.AlignCenter)
        self.setVisible(False)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(lambda: self.setVisible(False))

    def show_message(self, message: str, kind: str = "info", duration_ms: int = 3400):
        border_col = {"success": "#10b981", "error": "#ef4444"}.get(kind, "#f59e0b")
        icon = {"success": "🎉", "error": "⚠️"}.get(kind, "💡")
        self.setText(f"{icon}  {message}")
        self.setStyleSheet(
            f"background-color: #1e293b; color: #ffffff; padding: 10px 20px; border-radius: 12px;"
            f"font-size: 10pt; font-weight: 800; border-right: 6px solid {border_col};"
        )
        self.adjustSize()
        x = (self._parent_window.width() - self.width()) // 2
        y = self._parent_window.height() - self.height() - 24
        self.move(max(12, x), max(12, y))
        self.setVisible(True)
        self.raise_()
        self._timer.start(duration_ms)
