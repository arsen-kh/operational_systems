"""Глобальная ловушка клавиатуры на стороне агента.

Агент по команде сервера подгружает hook.dll, ставит глобальный хук, периодически
читает статистику (число нажатий, последняя клавиша) и может корректно выгрузить
ловушку из памяти.
"""
import ctypes
import os

_dll = None          # загруженная hook.dll
_dll_path = None
_active = False


def start(path: str) -> dict:
    """Загрузить hook.dll и поставить глобальный хук."""
    global _dll, _dll_path, _active
    try:
        if _dll is None:
            _dll = ctypes.WinDLL(os.path.abspath(path))
            _dll_path = path
            _dll.GetKeyCount.restype = ctypes.c_long
            _dll.GetLastKey.restype = ctypes.c_int
        _dll.InstallHook()
        _active = True
        return {"ok": True}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


def stop() -> dict:
    """Снять хук и выгрузить DLL из памяти (FreeLibrary)."""
    global _dll, _active
    if _dll is None:
        return {"ok": True, "note": "хук не был установлен"}
    try:
        _dll.UninstallHook()
        ctypes.windll.kernel32.FreeLibrary(_dll._handle)
        _dll = None
        _active = False
        return {"ok": True}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


def stats() -> dict:
    """Текущая статистика ловушки: число нажатий и код последней клавиши."""
    if _dll is None or not _active:
        return {"ok": True, "active": False, "count": 0, "last_key": 0}
    try:
        return {"ok": True, "active": True,
                "count": int(_dll.GetKeyCount()),
                "last_key": int(_dll.GetLastKey())}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}
