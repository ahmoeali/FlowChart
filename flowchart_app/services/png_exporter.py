"""خدمة تصدير المخطط الانسيابي والنتائج كصورة PNG عالية الدقة."""

from typing import Any, Callable

from PyQt5.QtCore import QRectF, Qt
from PyQt5.QtGui import QBrush, QColor, QFont, QImage, QPainter, QPen


class PngReportExporter:
    def export(
        self,
        filepath: str,
        scene_render_fn: Callable[[QPainter, QRectF], None],
        settings: dict[str, Any],
        student_info: dict[str, Any],
        exec_state: dict[str, Any],
        fmt_fn: Callable[[Any], str],
    ) -> bool:
        img = QImage(1280, 860, QImage.Format_ARGB32)
        img.fill(QColor("#f8fafc"))
        painter = QPainter(img)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)

        # الترويسة العلوية
        painter.fillRect(0, 0, 1280, 78, QColor("#1e3a8a"))
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 16, QFont.Bold))
        painter.drawText(
            QRectF(28, 10, 1224, 34),
            Qt.AlignRight | Qt.AlignVCenter,
            f"💠 {settings.get('schoolName', '')}",
        )

        painter.setFont(QFont("Segoe UI", 12, QFont.Bold))
        st_line = (
            f"الطالب: {student_info.get('name') or 'غير محدد'}   |   "
            f"الصف: {student_info.get('className') or 'غير محدد'}   |   "
            f"العنوان: {student_info.get('projectTitle') or 'مخطط انسيابي'}"
        )
        painter.drawText(QRectF(28, 44, 1224, 28), Qt.AlignRight | Qt.AlignVCenter, st_line)

        # إطارات اللوحات
        painter.setPen(QPen(QColor("#cbd5e1"), 2))
        painter.setBrush(QBrush(QColor("#ffffff")))
        painter.drawRoundedRect(360, 96, 896, 740, 12, 12)
        painter.drawRoundedRect(24, 96, 316, 740, 12, 12)

        # سجل العمليات والنواتج والقيم الحالية على اليسار
        self._draw_log_section(
            painter,
            title="⚙️ العمليات المنفذة",
            start_y=108,
            lines=[f"{fmt_fn(op['num'])} |  {op['text']}" for op in exec_state.get("operations_log", [])[:7]],
        )
        self._draw_log_section(
            painter,
            title="📈 النواتج",
            start_y=348,
            lines=[f"{fmt_fn(res['num'])} |  {res['text']}" for res in exec_state.get("results_log", [])[:7]],
        )
        self._draw_log_section(
            painter,
            title="📦 القيم النهائية والمخرجات",
            start_y=588,
            lines=[f"{k} = {fmt_fn(v)}" for k, v in exec_state.get("variables", {}).items()],
        )

        # رسم المخطط نفسه في المنطقة اليمنى
        scene_render_fn(painter, QRectF(380, 114, 856, 704))

        painter.end()
        return img.save(filepath, "PNG")

    @staticmethod
    def _draw_log_section(painter: QPainter, title: str, start_y: int, lines: list[str]):
        painter.setPen(QColor("#1e293b"))
        painter.setFont(QFont("Segoe UI", 13, QFont.Bold))
        painter.drawText(QRectF(24, start_y, 316, 30), Qt.AlignCenter, title)
        painter.setFont(QFont("Segoe UI", 11, QFont.Bold))
        y = start_y + 36
        for line in lines:
            painter.drawText(QRectF(40, y, 284, 24), Qt.AlignRight | Qt.AlignVCenter, line)
            y += 26
