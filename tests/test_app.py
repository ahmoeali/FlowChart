"""الاختبارات الآلية لتطبيق مُخطِّط (FlowChart School)."""

import os
from pathlib import Path

import pytest
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import QApplication

import flowchart_app.examples_manager as examples_mod
import flowchart_app.settings_manager as settings_mod
from flowchart_app.constants import GITHUB_REPO_URL
from flowchart_app.dialogs.settings_dialog import SettingsDialog
from flowchart_app.examples_manager import BUILTIN_EXAMPLES
from flowchart_app.main_window import MainWindow


@pytest.fixture(scope="session")
def qapp():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
        app.setLayoutDirection(Qt.RightToLeft)
        app.setFont(QFont("Segoe UI", 10))
    return app


@pytest.fixture()
def window(qapp, tmp_path: Path, monkeypatch):
    """إنشاء نافذة رئيسية معزولة بحيث لا تكتب أي ملفات مؤقتة داخل مجلد المشروع."""
    monkeypatch.setattr(settings_mod, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(examples_mod, "get_data_dir", lambda: tmp_path)
    win = MainWindow()
    yield win
    win.close()


def test_github_repo_url_is_hardcoded():
    assert GITHUB_REPO_URL == "https://github.com/ahmoeali/FlowChart"


def test_example_sum_execution(window):
    window.canvas.load_graph_data(BUILTIN_EXAMPLES[0]["graph"], push_history=True)
    window.executor.run_all_fast()
    state = window.executor.get_state_snapshot()

    assert state["status"] == "completed"
    assert state["variables"] == {"أ": 2, "ب": 3, "ج": 5}
    assert [r["text"] for r in state["results_log"]] == ["ج = 5"]
    assert state["printed_lines"] == ["ج = 5"]


def test_example_loop_execution(window):
    window.canvas.load_graph_data(BUILTIN_EXAMPLES[1]["graph"], push_history=True)
    window.executor.run_all_fast()
    state = window.executor.get_state_snapshot()

    assert state["status"] == "completed"
    assert len(state["operations_log"]) == 5
    assert [r["text"] for r in state["results_log"]] == [
        "ج = 5",
        "أ = 4",
        "ج = 7",
        "أ = 8",
        "ج = 11",
    ]
    assert state["variables"] == {"أ": 8, "ب": 3, "ج": 11}
    assert state["printed_lines"] == ["ج = 11"]


def test_flow_save_load_and_png_export(window, tmp_path: Path):
    graph = BUILTIN_EXAMPLES[1]["graph"]
    window.canvas.load_graph_data(graph, push_history=True)
    window.executor.run_all_fast()
    state = window.executor.get_state_snapshot()

    flow_path = tmp_path / "project.flow"
    png_path = tmp_path / "report.png"

    window.canvas.save_flow_file(str(flow_path))
    assert flow_path.exists()

    window.canvas.load_graph_data({"nodes": [], "connections": []}, push_history=False)
    assert len(window.canvas.node_items) == 0

    window.canvas.open_flow_file(str(flow_path))
    assert len(window.canvas.node_items) == len(graph["nodes"])
    assert len(window.canvas.conn_items) == len(graph["connections"])

    assert window.canvas.export_png(str(png_path), state) is True
    assert png_path.exists()
    assert png_path.stat().st_size > 10_000


def test_teacher_panel_password_protection(window):
    dlg = SettingsDialog(
        window.settings_manager,
        window.examples_manager,
        window.canvas,
        window.show_toast,
        window,
    )
    assert dlg.unlock_teacher_programmatically("wrong_password") is False
    assert dlg.unlock_teacher_programmatically("FlowChart") is True
    dlg.close()


def test_deleting_node_resets_execution_state(window):
    window.canvas.load_graph_data(BUILTIN_EXAMPLES[0]["graph"], push_history=True)
    window.executor.run_all_fast()
    assert window.executor.status == "completed"

    window.canvas.delete_node("n_proc")
    assert window.executor.status == "idle"
    assert window.executor.operations_log == []
    assert window.executor.variables == {}
