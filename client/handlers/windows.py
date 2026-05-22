"""Диспетчер окон на стороне агента (WinAPI через win32gui).

Сбор списка открытых окон и операции над выбранным окном: переместить, изменить
размер, свернуть/развернуть/восстановить, переименовать заголовок.
"""
import random
import threading
import time

try:
    import win32gui
    import win32con
    import win32api
    _HAS_WIN32 = True
except ImportError:  # не-Windows
    _HAS_WIN32 = False

# активные «вирусы»: hwnd -> threading.Event для остановки
_virus_stops = {}


def list_windows() -> dict:
    """Список видимых окон с заголовками: [{hwnd, title}]."""
    if not _HAS_WIN32:
        return {"ok": False, "error": "Доступно только на Windows (нужен pywin32)."}
    try:
        result = []

        def _enum(hwnd, _):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd)
                if title:
                    result.append({"hwnd": int(hwnd), "title": title})

        win32gui.EnumWindows(_enum, None)
        return {"ok": True, "windows": result}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


def set_pos(hwnd: int, x: int, y: int, w: int, h: int) -> dict:
    """Переместить окно и задать размер (move + resize)."""
    if not _HAS_WIN32:
        return {"ok": False, "error": "Доступно только на Windows."}
    try:
        win32gui.MoveWindow(int(hwnd), int(x), int(y), int(w), int(h), True)
        return {"ok": True}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


_SHOW = {}
if _HAS_WIN32:
    _SHOW = {
        "minimize": win32con.SW_MINIMIZE,
        "maximize": win32con.SW_MAXIMIZE,
        "restore": win32con.SW_RESTORE,
    }


def show(hwnd: int, mode: str) -> dict:
    """Свернуть / развернуть / восстановить окно."""
    if not _HAS_WIN32:
        return {"ok": False, "error": "Доступно только на Windows."}
    if mode not in _SHOW:
        return {"ok": False, "error": f"Неизвестный режим: {mode}"}
    try:
        win32gui.ShowWindow(int(hwnd), _SHOW[mode])
        return {"ok": True}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


def rename(hwnd: int, title: str) -> dict:
    """Переименовать заголовок окна."""
    if not _HAS_WIN32:
        return {"ok": False, "error": "Доступно только на Windows."}
    try:
        win32gui.SetWindowText(int(hwnd), title)
        return {"ok": True}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


# --- дополнительно: режим «Вирус» (шутка администратора) ---

def _virus_loop(hwnd: int, stop: threading.Event):
    """Хаотично перемещает окно по экрану, пока не получит сигнал остановки."""
    screen_w = win32api.GetSystemMetrics(0)
    screen_h = win32api.GetSystemMetrics(1)
    try:
        left, top, right, bottom = win32gui.GetWindowRect(hwnd)
        w, h = right - left, bottom - top
    except Exception:  # noqa: BLE001
        w, h = 400, 300
    while not stop.is_set():
        x = random.randint(0, max(0, screen_w - w))
        y = random.randint(0, max(0, screen_h - h))
        try:
            win32gui.SetWindowPos(hwnd, 0, x, y, w, h,
                                  win32con.SWP_NOZORDER | win32con.SWP_NOSIZE)
        except Exception:  # noqa: BLE001 — окно могли закрыть
            break
        time.sleep(0.15)


def start_virus(hwnd: int) -> dict:
    """Запустить «убегающее» окно — оно начнёт хаотично менять координаты."""
    if not _HAS_WIN32:
        return {"ok": False, "error": "Доступно только на Windows."}
    hwnd = int(hwnd)
    if hwnd in _virus_stops:
        return {"ok": True, "note": "уже запущено"}
    stop = threading.Event()
    _virus_stops[hwnd] = stop
    threading.Thread(target=_virus_loop, args=(hwnd, stop), daemon=True).start()
    return {"ok": True}


def stop_virus(hwnd: int) -> dict:
    """Остановить режим «Вирус» для окна."""
    stop = _virus_stops.pop(int(hwnd), None)
    if stop:
        stop.set()
    return {"ok": True}
