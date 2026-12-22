"""خدمة حفظ وفتح ملفات المشاريع (.flow) والحفظ التلقائي (Auto-Save)."""

import copy
import json
import time
from pathlib import Path
from typing import Any, Optional

from ..domain.models import FlowGraph


class FlowRepository:
    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)
        self.autosave_file = self.data_dir / "autosave.flow"

    def save_flow(self, filepath: str, graph: dict[str, Any], student_info: dict[str, Any]):
        normalized = FlowGraph.from_dict(graph).to_dict()
        payload = {
            "app": "FlowChart_School_v1",
            "savedAt": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "studentInfo": copy.deepcopy(student_info),
            "graph": normalized,
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    def load_flow(self, filepath: str) -> tuple[dict[str, Any], Optional[dict[str, Any]]]:
        with open(filepath, "r", encoding="utf-8") as f:
            parsed = json.load(f)
        if not isinstance(parsed, dict):
            raise ValueError("Invalid .flow file")
        graph_raw = parsed.get("graph", parsed)
        if not isinstance(graph_raw, dict) or not isinstance(graph_raw.get("nodes"), list):
            raise ValueError("Invalid .flow file")
        graph_dict = FlowGraph.from_dict(graph_raw).to_dict()
        student_info = parsed.get("studentInfo") if isinstance(parsed.get("studentInfo"), dict) else None
        return graph_dict, student_info

    def save_autosave(self, graph: dict[str, Any]) -> bool:
        try:
            self.autosave_file.write_text(
                json.dumps(graph, ensure_ascii=False),
                encoding="utf-8",
            )
            return True
        except OSError:
            return False

    def load_autosave(self) -> Optional[dict[str, Any]]:
        if not self.autosave_file.exists():
            return None
        try:
            data = json.loads(self.autosave_file.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("nodes"), list) and data["nodes"]:
                return FlowGraph.from_dict(data).to_dict()
        except (OSError, ValueError, KeyError, TypeError):
            return None
        return None
