"""Подключение внешних DLL-плагинов (LoadLibrary / GetProcAddress).

Агент загружает DLL по пути, получает адрес функции по имени и вызывает её.
Для вычислительного плагина известны сигнатуры функций (add/mul/factorial/circle_area).
"""
import ctypes
import os
import threading

# уже загруженные библиотеки: путь -> WinDLL (чтобы не грузить повторно)
_loaded = {}

# сигнатуры экспортируемых функций compute.dll
_SIGNATURES = {
    "add": (ctypes.c_int, [ctypes.c_int, ctypes.c_int]),
    "mul": (ctypes.c_int, [ctypes.c_int, ctypes.c_int]),
    "factorial": (ctypes.c_longlong, [ctypes.c_int]),
    "circle_area": (ctypes.c_double, [ctypes.c_double]),
}


def load(path: str) -> dict:
    """Загрузить DLL в память агента (LoadLibrary)."""
    try:
        if path not in _loaded:
            _loaded[path] = ctypes.WinDLL(os.path.abspath(path))
        return {"ok": True}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


def unload(path: str) -> dict:
    """Выгрузить DLL из памяти (FreeLibrary)."""
    lib = _loaded.pop(path, None)
    if lib is None:
        return {"ok": True, "note": "не была загружена"}
    try:
        ctypes.windll.kernel32.FreeLibrary(lib._handle)
        return {"ok": True}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


def show_form(path: str) -> dict:
    """Загрузить DLL с GUI-формой и открыть её окно (ShowCopyForm).

    Форма крутит собственный цикл сообщений, поэтому запускаем её в отдельном
    потоке, чтобы не блокировать агента.
    """
    res = load(path)
    if not res["ok"]:
        return res
    try:
        lib = _loaded[path]
        fn = lib.ShowCopyForm           # GetProcAddress по имени
        fn.restype = None
        fn.argtypes = []
        threading.Thread(target=fn, daemon=True).start()
        return {"ok": True}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


def compute(path: str, func: str, args: list) -> dict:
    """Вызвать функцию `func` из compute.dll с аргументами `args`."""
    if func not in _SIGNATURES:
        return {"ok": False, "error": f"Неизвестная функция: {func}"}
    res = load(path)
    if not res["ok"]:
        return res
    try:
        lib = _loaded[path]
        fn = getattr(lib, func)               # GetProcAddress по имени
        restype, argtypes = _SIGNATURES[func]
        fn.restype = restype
        fn.argtypes = argtypes
        converted = [t(a) for t, a in zip(argtypes, args)]
        result = fn(*converted)
        return {"ok": True, "result": result}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}
