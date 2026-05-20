"""Работа с реестром Windows на стороне агента (модуль winreg).

Поддерживается чтение ключа (подключи + значения), создание ключа, запись значения,
удаление значения и ключа. Путь приходит в виде "HKEY_CURRENT_USER\\Software\\..." —
выбор ключей делается в дереве на сервере, агент лишь исполняет.
"""
import ctypes

try:
    import winreg
    _HAS_WINREG = True
except ImportError:  # не-Windows
    winreg = None
    _HAS_WINREG = False

# защищённые ключи: их изменение/удаление агент блокирует (функция защиты из ТЗ)
_PROTECTED = set()


def _is_protected(path: str) -> bool:
    p = path.rstrip("\\").upper()
    return any(p == x or p.startswith(x + "\\") for x in _PROTECTED)


# корневые разделы реестра
_HIVES = {}
if _HAS_WINREG:
    _HIVES = {
        "HKEY_CLASSES_ROOT": winreg.HKEY_CLASSES_ROOT,
        "HKEY_CURRENT_USER": winreg.HKEY_CURRENT_USER,
        "HKEY_LOCAL_MACHINE": winreg.HKEY_LOCAL_MACHINE,
        "HKEY_USERS": winreg.HKEY_USERS,
        "HKEY_CURRENT_CONFIG": winreg.HKEY_CURRENT_CONFIG,
    }


def hive_names():
    """Список корневых разделов — сервер строит из них корни дерева."""
    return list(_HIVES.keys())


def _split(path: str):
    """Разбить полный путь на (корневой_HKEY, остаток_пути)."""
    if not _HAS_WINREG:
        raise RuntimeError("Реестр доступен только на Windows.")
    head, _, tail = path.partition("\\")
    if head not in _HIVES:
        raise ValueError(f"Неизвестный корень реестра: {head}")
    return _HIVES[head], tail


def list_key(path: str) -> dict:
    """Вернуть подключи и значения указанного ключа."""
    if not _HAS_WINREG:
        return {"ok": False, "error": "Реестр доступен только на Windows."}
    try:
        root, sub = _split(path)
        subkeys, values = [], []
        with winreg.OpenKey(root, sub, 0, winreg.KEY_READ) as key:
            n_sub, n_val, _ = winreg.QueryInfoKey(key)
            for i in range(n_sub):
                subkeys.append(winreg.EnumKey(key, i))
            for i in range(n_val):
                name, data, vtype = winreg.EnumValue(key, i)
                values.append({"name": name or "(По умолчанию)",
                               "data": str(data), "type": vtype})
        return {"ok": True, "subkeys": subkeys, "values": values}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


def create_key(path: str, name: str) -> dict:
    """Создать новый подключ `name` внутри ключа `path`."""
    if not _HAS_WINREG:
        return {"ok": False, "error": "Реестр доступен только на Windows."}
    try:
        root, sub = _split(path)
        full = f"{sub}\\{name}" if sub else name
        winreg.CreateKey(root, full)
        return {"ok": True}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


def set_value(path: str, name: str, data: str) -> dict:
    """Записать строковое значение `name` = `data` в ключ `path`."""
    if not _HAS_WINREG:
        return {"ok": False, "error": "Реестр доступен только на Windows."}
    if _is_protected(path):
        return {"ok": False, "error": "Ключ защищён от изменений."}
    try:
        root, sub = _split(path)
        with winreg.OpenKey(root, sub, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, name, 0, winreg.REG_SZ, data)
        return {"ok": True}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


def delete_value(path: str, name: str) -> dict:
    """Удалить значение `name` из ключа `path`."""
    if not _HAS_WINREG:
        return {"ok": False, "error": "Реестр доступен только на Windows."}
    if _is_protected(path):
        return {"ok": False, "error": "Ключ защищён от изменений."}
    try:
        root, sub = _split(path)
        with winreg.OpenKey(root, sub, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, name)
        return {"ok": True}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


def delete_key(path: str) -> dict:
    """Удалить (пустой) ключ `path`."""
    if not _HAS_WINREG:
        return {"ok": False, "error": "Реестр доступен только на Windows."}
    if _is_protected(path):
        return {"ok": False, "error": "Ключ защищён от изменений."}
    try:
        root, sub = _split(path)
        winreg.DeleteKey(root, sub)
        return {"ok": True}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


# --- дополнительно: защита ключа и смена обоев рабочего стола ---

def protect_key(path: str, on: bool = True) -> dict:
    """Включить/снять защиту ключа от изменения и удаления."""
    key = path.rstrip("\\").upper()
    if on:
        _PROTECTED.add(key)
    else:
        _PROTECTED.discard(key)
    return {"ok": True, "protected": on}


# флаги SystemParametersInfo для смены обоев
SPI_SETDESKWALLPAPER = 0x0014
SPIF_UPDATEINIFILE = 0x01
SPIF_SENDCHANGE = 0x02


def set_wallpaper(image_path: str) -> dict:
    """Сменить обои рабочего стола: записать путь в реестр и применить через WinAPI."""
    if not _HAS_WINREG:
        return {"ok": False, "error": "Доступно только на Windows."}
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop",
                            0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, "Wallpaper", 0, winreg.REG_SZ, image_path)
        ok = ctypes.windll.user32.SystemParametersInfoW(
            SPI_SETDESKWALLPAPER, 0, image_path,
            SPIF_UPDATEINIFILE | SPIF_SENDCHANGE)
        if not ok:
            return {"ok": False, "error": "SystemParametersInfo вернул ошибку."}
        return {"ok": True}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}
