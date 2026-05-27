"""Запуск процессов на стороне агента и перехват их вывода.

Администратор присылает имя программы/утилиты с аргументами; агент запускает её,
собирает стандартный вывод (stdout+stderr) и возвращает текст на сервер.
"""
import subprocess

try:
    import ctypes
    _HAS_CTYPES = True
except ImportError:
    _HAS_CTYPES = False


def run_command(command: str, timeout: int = 20) -> dict:
    """Запустить команду в оболочке и вернуть перехваченный вывод.

    Возвращает {"ok": bool, "output": str, "code": int, "error": str}.
    """
    if not command.strip():
        return {"ok": False, "error": "Пустая команда."}
    try:
        proc = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            timeout=timeout,
        )
        # вывод консольных утилит Windows обычно в кодировке cp866
        text = (proc.stdout + proc.stderr).decode("cp866", errors="replace")
        return {"ok": True, "output": text, "code": proc.returncode}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"Превышено время ожидания ({timeout} c)."}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


def shell_execute(target: str, params: str = "", verb: str = "open") -> dict:
    """Открыть файл/папку/URL через ShellExecute (как двойной клик в проводнике).

    `verb` — действие: open, edit, print, explore и т.п.
    """
    if not _HAS_CTYPES:
        return {"ok": False, "error": "ShellExecute доступен только на Windows."}
    try:
        # >32 — успех (по документации WinAPI)
        rc = ctypes.windll.shell32.ShellExecuteW(
            None, verb, target, params or None, None, 1)
        if rc > 32:
            return {"ok": True, "code": int(rc)}
        return {"ok": False, "error": f"ShellExecute вернул код {rc}"}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}
