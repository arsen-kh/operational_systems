"""Диспетчер окон на стороне агента (WinAPI через win32gui).

Сбор списка открытых окон и операции над выбранным окном: переместить, изменить
размер, свернуть/развернуть/восстановить, переименовать заголовок.
"""
try:
    import win32gui
    import win32con
    _HAS_WIN32 = True
except ImportError:  # не-Windows
    _HAS_WIN32 = False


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
