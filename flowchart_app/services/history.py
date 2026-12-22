"""سجل التراجع والإعادة (Undo/Redo) النقي بدون أي اعتماد على Qt أو القرص."""

import json
from typing import Any, Optional


class HistoryStack:
    def __init__(self, max_size: int = 50):
        self.max_size = max(1, int(max_size))
        self._stack: list[str] = []
        self._index = -1

    @property
    def can_undo(self) -> bool:
        return self._index > 0

    @property
    def can_redo(self) -> bool:
        return self._index < len(self._stack) - 1

    def push(self, state: dict[str, Any]) -> bool:
        """إضافة حالة جديدة. يُرجع True إذا تغيرت الحالة عن الحالية."""
        snapshot = json.dumps(state, ensure_ascii=False)
        if self._index >= 0 and self._stack[self._index] == snapshot:
            return False
        self._stack = self._stack[: self._index + 1]
        self._stack.append(snapshot)
        if len(self._stack) > self.max_size:
            self._stack.pop(0)
        self._index = len(self._stack) - 1
        return True

    def undo(self) -> Optional[dict[str, Any]]:
        if not self.can_undo:
            return None
        self._index -= 1
        return json.loads(self._stack[self._index])

    def redo(self) -> Optional[dict[str, Any]]:
        if not self.can_redo:
            return None
        self._index += 1
        return json.loads(self._stack[self._index])

    def clear(self):
        self._stack.clear()
        self._index = -1
