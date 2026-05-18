"""Работа с файлами на стороне агента: копирование файлов и папок.

Функции независимы от сети — их вызывает диспетчер команд агента и возвращает
результат на сервер.
"""
import os
import shutil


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
