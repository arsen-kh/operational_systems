"""Управляемые потоки агента и контроль над ними.

Каждый дочерний поток обёрнут в ManagedThread: его можно поставить на паузу, снять
с паузы, остановить, а также сменить приоритет планировщика через WinAPI
(OpenThread + SetThreadPriority). Менеджер хранит реестр потоков по имени.
"""
import threading
import time

try:
    import ctypes
    _kernel32 = ctypes.windll.kernel32
    _HAS_WINAPI = True
except (ImportError, AttributeError):  # не-Windows
    _HAS_WINAPI = False

# уровни приоритета (имя -> константа WinAPI)
PRIORITY_LEVELS = {
    "idle": -15,
    "below": -1,
    "normal": 0,
    "above": 1,
    "high": 2,
    "time_critical": 15,
}

THREAD_SET_INFORMATION = 0x0020


class ManagedThread:
    """Дочерний поток с поддержкой пауза/стоп и смены приоритета."""

    def __init__(self, name, step_fn, interval=0.5):
        self.name = name
        self._step = step_fn
        self._interval = interval
        self._pause = threading.Event()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name=name, daemon=True)
        self.tid = None
        self.priority = "normal"

    def start(self):
        self._thread.start()

    def _run(self):
        if _HAS_WINAPI:
            self.tid = _kernel32.GetCurrentThreadId()
        while not self._stop.is_set():
            if self._pause.is_set():
                time.sleep(0.1)
                continue
            try:
                self._step()
            except Exception:  # noqa: BLE001 — поток не должен падать целиком
                pass
            time.sleep(self._interval)

    # --- управление ---
    def pause(self):
        self._pause.set()

    def resume(self):
        self._pause.clear()

    def stop(self):
        self._stop.set()

    def is_paused(self):
        return self._pause.is_set()

    def is_alive(self):
        return self._thread.is_alive()

    def set_priority(self, level: str) -> bool:
        if level not in PRIORITY_LEVELS:
            return False
        self.priority = level
        if not (_HAS_WINAPI and self.tid):
            return False
        handle = _kernel32.OpenThread(THREAD_SET_INFORMATION, False, self.tid)
        if not handle:
            return False
        try:
            return bool(_kernel32.SetThreadPriority(handle, PRIORITY_LEVELS[level]))
        finally:
            _kernel32.CloseHandle(handle)


class ThreadManager:
    """Реестр управляемых потоков агента."""

    def __init__(self):
        self._threads = {}

    def add(self, thread: ManagedThread):
        self._threads[thread.name] = thread

    def start_all(self):
        for t in self._threads.values():
            t.start()

    def snapshot(self) -> dict:
        """Состояние всех потоков — для отображения на сервере."""
        return {"ok": True, "threads": [
            {"name": t.name, "alive": t.is_alive(),
             "paused": t.is_paused(), "priority": t.priority}
            for t in self._threads.values()
        ]}

    def control(self, name: str, action: str) -> dict:
        t = self._threads.get(name)
        if not t:
            return {"ok": False, "error": f"Поток не найден: {name}"}
        if action == "pause":
            t.pause()
        elif action == "resume":
            t.resume()
        elif action == "stop":
            t.stop()
        else:
            return {"ok": False, "error": f"Неизвестное действие: {action}"}
        return {"ok": True}

    def set_priority(self, name: str, level: str) -> dict:
        t = self._threads.get(name)
        if not t:
            return {"ok": False, "error": f"Поток не найден: {name}"}
        ok = t.set_priority(level)
        return {"ok": True, "applied": ok, "priority": level}
