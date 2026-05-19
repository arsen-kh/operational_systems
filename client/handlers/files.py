"""Работа с файлами на стороне агента: копирование файлов и папок.

Функции независимы от сети — их вызывает диспетчер команд агента и возвращает
результат на сервер.
"""
import os
import shutil

try:
    import win32api
    import win32file
    _HAS_WIN32 = True
except ImportError:  # на не-Windows модуль импортируется, но диски недоступны
    _HAS_WIN32 = False


# человекочитаемые типы дисков (win32file.GetDriveType -> текст)
_DRIVE_TYPES = {
    0: "неизвестно",
    1: "нет корня",
    2: "съёмный",
    3: "локальный",
    4: "сетевой",
    5: "CD-ROM",
    6: "RAM-диск",
}


def list_drives() -> dict:
    """Список логических дисков с типом и объёмом.

    Возвращает {"ok": bool, "drives": [{letter, type, total, free}], "error": str}.
    """
    if not _HAS_WIN32:
        return {"ok": False, "error": "Перечисление дисков доступно только на Windows (нужен pywin32)."}
    try:
        drives = []
        for root in win32api.GetLogicalDriveStrings().split("\x00"):
            if not root:
                continue
            dtype = win32file.GetDriveType(root)
            total = free = 0
            try:
                free_bytes, total_bytes, _ = win32api.GetDiskFreeSpaceEx(root)
                free, total = int(free_bytes), int(total_bytes)
            except Exception:  # noqa: BLE001 — у пустого CD-привода объём недоступен
                pass
            drives.append({
                "letter": root,
                "type": _DRIVE_TYPES.get(dtype, "неизвестно"),
                "total": total,
                "free": free,
            })
        return {"ok": True, "drives": drives}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


def copy_path(src: str, dst: str) -> dict:
    """Скопировать файл или папку `src` в `dst`.

    Если `src` — папка, копируется рекурсивно. Если `dst` — существующая папка,
    объект помещается внутрь неё с исходным именем.
    Возвращает {"ok": bool, "target": str, "error": str}.
    """
    try:
        if not os.path.exists(src):
            return {"ok": False, "error": f"Источник не найден: {src}"}

        if os.path.isdir(src):
            name = os.path.basename(os.path.normpath(src))
            target = os.path.join(dst, name) if os.path.isdir(dst) else dst
            shutil.copytree(src, target, dirs_exist_ok=True)
        else:
            target = os.path.join(dst, os.path.basename(src)) if os.path.isdir(dst) else dst
            os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
            shutil.copy2(src, target)

        return {"ok": True, "target": os.path.abspath(target)}
    except Exception as exc:  # noqa: BLE001 — отдаём текст ошибки на сервер
        return {"ok": False, "error": str(exc)}
