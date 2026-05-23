"""Запуск процессов на стороне агента и перехват их вывода.

Администратор присылает имя программы/утилиты с аргументами; агент запускает её,
собирает стандартный вывод (stdout+stderr) и возвращает текст на сервер.
"""
import subprocess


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
