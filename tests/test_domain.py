"""اختبارات الوحدة النقية (بدون PyQt5) لطبقة النطاق وخدمات التخزين والتراجع."""

import json
from pathlib import Path

import pytest

from flowchart_app.domain.expressions import (
    evaluate_arithmetic,
    evaluate_comparison,
    evaluate_operand,
    generate_pseudocode,
    next_comparator,
    next_operator,
    validate_graph,
)
from flowchart_app.domain.interpreter import FixedDefaultInputProvider, FlowInterpreter
from flowchart_app.services.flow_repository import FlowRepository
from flowchart_app.services.history import HistoryStack


class _StubInputProvider:
    def __init__(self, value):
        self._value = value

    def request_value(self, var_name: str, default: float):
        return self._value


def test_arithmetic_operators_and_rounding():
    assert evaluate_arithmetic("+", 2, 3) == (True, 5)
    assert evaluate_arithmetic("-", 7, 3) == (True, 4)
    assert evaluate_arithmetic("*", 4, 2) == (True, 8)
    assert evaluate_arithmetic("/", 1, 3) == (True, 0.33)
    assert evaluate_arithmetic("assign", 9.0, 999) == (True, 9)

    ok, err = evaluate_arithmetic("/", 5, 0)
    assert ok is False
    assert "صفر" in err


def test_all_comparators():
    assert evaluate_comparison(">", 10, 5) is True
    assert evaluate_comparison(">", 5, 10) is False
    assert evaluate_comparison("<", 5, 10) is True
    assert evaluate_comparison("==", 5, 5) is True
    assert evaluate_comparison(">=", 5, 5) is True
    assert evaluate_comparison("<=", 4, 5) is True
    assert evaluate_comparison("!=", 4, 5) is True
    assert evaluate_comparison("!=", 5, 5) is False


def test_operand_supports_eastern_arabic_digits_and_variables():
    assert evaluate_operand("١٠", {}) == (True, 10.0)
    assert evaluate_operand("أ", {"أ": 7}) == (True, 7.0)
    ok, msg = evaluate_operand("س", {})
    assert ok is False
    assert "س" in msg


def test_operator_and_comparator_cycling():
    assert next_operator("+") == "-"
    assert next_operator("/") == "+"
    assert next_comparator(">") == "<"
    assert next_comparator("!=") == ">"


def test_graph_validation_rules():
    assert validate_graph({"nodes": [], "connections": []}).ok is False
    assert (
        validate_graph(
            {
                "nodes": [
                    {"id": "s1", "type": "start"},
                    {"id": "s2", "type": "start"},
                    {"id": "e1", "type": "end"},
                ],
                "connections": [],
            }
        ).ok
        is False
    )
    assert validate_graph({"nodes": [{"id": "s1", "type": "start"}], "connections": []}).ok is False
    assert (
        validate_graph(
            {
                "nodes": [{"id": "s1", "type": "start"}, {"id": "e1", "type": "end"}],
                "connections": [],
            }
        ).ok
        is False
    )
    assert (
        validate_graph(
            {
                "nodes": [{"id": "s1", "type": "start"}, {"id": "e1", "type": "end"}],
                "connections": [{"id": "c1", "from": "s1", "fromPort": "out", "to": "e1"}],
            }
        ).ok
        is True
    )


def test_interpreter_prompt_input_and_cancel_pauses():
    node = {"id": "inp", "type": "input", "data": {"vars": [{"name": "أ", "mode": "prompt", "value": 1}]}}

    interp = FlowInterpreter()
    interp.status = "running"
    res = interp.execute_arrival(node, _StubInputProvider(42), str)
    assert res.ok is True
    assert res.keep_running is True
    assert interp.variables["أ"] == 42

    interp2 = FlowInterpreter()
    interp2.status = "running"
    cancelled = interp2.execute_arrival(node, _StubInputProvider(None), str)
    assert cancelled.paused_by_cancel is True
    assert cancelled.keep_running is False
    assert interp2.status == "paused"
    assert "أ" not in interp2.variables


def test_interpreter_respects_max_steps_above_100():
    # حلقة لا نهائية للتأكد من تطبيق max_steps=120 كما هو دون سقف 100 الثابت القديم
    graph = {
        "nodes": [
            {"id": "s", "type": "start", "x": 0, "y": 0, "data": {}},
            {"id": "p", "type": "process", "x": 0, "y": 100, "data": {"targetVar": "أ", "leftOperand": "1", "operator": "assign"}},
            {"id": "e", "type": "end", "x": 0, "y": 200, "data": {}},
        ],
        "connections": [
            {"id": "c1", "from": "s", "fromPort": "out", "to": "p"},
            {"id": "c2", "from": "p", "fromPort": "out", "to": "p"},
        ],
    }
    interp = FlowInterpreter()
    interp.status = "running"
    steps = 0
    while interp.status == "running" and steps < 200:
        trans = interp.prepare_next_transition(graph, max_steps=120, fmt_fn=str)
        if not trans.ok:
            break
        if trans.chosen_connection is None:
            continue
        interp.execute_arrival(trans.target_node, FixedDefaultInputProvider(), str)
        steps += 1

    assert interp.status == "error"
    assert interp.transition_count > 120


def test_history_stack_cap_and_branch_truncation():
    h = HistoryStack(max_size=50)
    for i in range(60):
        assert h.push({"v": i}) is True
    assert h.push({"v": 59}) is False  # duplicate ignored

    undone = h.undo()
    assert undone == {"v": 58}
    h.push({"v": 999})
    assert h.can_redo is False
    assert h.undo() == {"v": 58}

    count = 1  # already at 58
    while h.can_undo:
        h.undo()
        count += 1
    assert count == 49  # total stored snapshots == 50


def test_flow_repository_roundtrip_and_invalid_file(tmp_path: Path):
    repo = FlowRepository(tmp_path)
    graph = {
        "nodes": [{"id": "s", "type": "start", "x": 10, "y": 20, "data": {"label": "بداية"}}],
        "connections": [],
    }
    out_file = tmp_path / "sample.flow"
    repo.save_flow(str(out_file), graph, {"name": "علي", "className": "2-أ", "projectTitle": "تجربة"})

    loaded_graph, student = repo.load_flow(str(out_file))
    assert loaded_graph == graph
    assert student["name"] == "علي"

    # Legacy raw graph format (without envelope)
    raw_file = tmp_path / "legacy.flow"
    raw_file.write_text(json.dumps(graph), encoding="utf-8")
    loaded_raw, raw_student = repo.load_flow(str(raw_file))
    assert loaded_raw == graph
    assert raw_student is None

    # Invalid file raises ValueError
    bad_file = tmp_path / "bad.flow"
    bad_file.write_text('{"oops": true}', encoding="utf-8")
    with pytest.raises(ValueError):
        repo.load_flow(str(bad_file))


def test_generate_pseudocode():
    graph = {
        "nodes": [
            {"id": "e", "type": "end", "y": 300, "data": {}},
            {"id": "s", "type": "start", "y": 0, "data": {}},
            {"id": "p", "type": "process", "y": 100, "data": {"targetVar": "ج", "leftOperand": "أ", "operator": "+", "rightOperand": "ب"}},
        ]
    }
    steps = generate_pseudocode(graph, str)
    assert steps == [
        "1. البداية",
        "2. احسب العملية: ج = أ + ب",
        "3. النهاية",
    ]
