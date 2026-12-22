"""
main.py
المشغل الرئيسي لتطبيق "مُخطِّط" (تطبيق سطح مكتب حقيقي بلغة Python و PyQt5).
"""

import sys

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QIcon
from PyQt5.QtWidgets import QApplication

from flowchart_app.constants import get_resource_path
from flowchart_app.main_window import MainWindow


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)
    app.setApplicationName("مُخطِّط — FlowChart School")
    app.setFont(QFont("Segoe UI", 10))

    icon_path = get_resource_path("flowchart_app/assets/icon.ico")
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
