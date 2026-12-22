"""خدمة المؤثرات الصوتية القابلة للاستبدال (Protocol)."""

import threading
from typing import Callable, Protocol


class SoundService(Protocol):
    def play(self, kind: str) -> None:
        ...


class NullSoundService:
    """خدمة صامتة تُستخدم عند كتم الصوت أو أثناء الاختبارات الآلية."""

    def play(self, kind: str) -> None:
        return


class WindowsBeepSoundService:
    """مؤثرات صوتية خفيفة غير حاجبة باستخدام winsound على Windows."""

    def __init__(self, is_muted_fn: Callable[[], bool]):
        self._is_muted_fn = is_muted_fn

    def play(self, kind: str) -> None:
        if self._is_muted_fn():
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
