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

try:
    import psutil
    _HAS_PSUTIL = True
except ImportError:
    _HAS_PSUTIL = False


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


def list_processes() -> dict:
    """Вернуть список всех запущенных процессов.

    Возвращает {\"ok\": bool, \"processes\": [{\"pid\", \"name\", \"memory\"}, ...]}.
    """
    if not _HAS_PSUTIL:
        return {"ok": False, "error": "psutil не установлен (pip install psutil)"}
    procs = []
    for p in psutil.process_iter(["pid", "name", "memory_info"]):
        try:
            info = p.info
            mem = info["memory_info"].rss if info["memory_info"] else 0
            procs.append({"pid": info["pid"], "name": info["name"] or "", "memory": mem})
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    procs.sort(key=lambda x: x["name"].lower())
    return {"ok": True, "processes": procs}


def _enable_debug_privilege() -> bool:
    """Включить SeDebugPrivilege для текущего процесса (только Windows).

    Позволяет завершать процессы других пользователей и системные процессы.
    Возвращает True при успехе.
    """
    if not _HAS_CTYPES:
        return False
    try:
        import ctypes.wintypes as wt

        # Константы WinAPI
        TOKEN_ADJUST_PRIVILEGES = 0x0020
        TOKEN_QUERY             = 0x0008
        SE_PRIVILEGE_ENABLED    = 0x00000002

        advapi = ctypes.windll.advapi32
        kernel = ctypes.windll.kernel32

        # Открыть токен текущего процесса
        h_token = wt.HANDLE()
        if not advapi.OpenProcessToken(
                kernel.GetCurrentProcess(),
                TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY,
                ctypes.byref(h_token)):
            return False

        # Получить LUID привилегии SeDebugPrivilege
        class LUID(ctypes.Structure):
            _fields_ = [("LowPart", wt.DWORD), ("HighPart", wt.LONG)]

        class LUID_AND_ATTRIBUTES(ctypes.Structure):
            _fields_ = [("Luid", LUID), ("Attributes", wt.DWORD)]

        class TOKEN_PRIVILEGES(ctypes.Structure):
            _fields_ = [("PrivilegeCount", wt.DWORD),
                        ("Privileges",     LUID_AND_ATTRIBUTES * 1)]

        luid = LUID()
        if not advapi.LookupPrivilegeValueW(None, "SeDebugPrivilege", ctypes.byref(luid)):
            kernel.CloseHandle(h_token)
            return False

        tp = TOKEN_PRIVILEGES()
        tp.PrivilegeCount = 1
        tp.Privileges[0].Luid = luid
        tp.Privileges[0].Attributes = SE_PRIVILEGE_ENABLED

        ok = advapi.AdjustTokenPrivileges(
            h_token, False, ctypes.byref(tp),
            ctypes.sizeof(tp), None, None)
        kernel.CloseHandle(h_token)
        return bool(ok)
    except Exception:  # noqa: BLE001
        return False


def kill_process(pid: int) -> dict:
    """Завершить процесс по PID.

    Стратегия (порядок попыток):
      1. WinAPI OpenProcess+TerminateProcess с SeDebugPrivilege
      2. psutil.terminate()
      3. taskkill /F /PID <pid>  (работает без прав для процессов текущего пользователя)

    Если всё равно нет прав — процесс защищён системой или запущен под
    привилегированной учётной записью; агента нужно запустить «от имени администратора».

    Возвращает {\"ok\": bool, \"error\": str}.
    """
    # --- 1. WinAPI + SeDebugPrivilege ---
    if _HAS_CTYPES:
        try:
            import ctypes.wintypes as wt
            _enable_debug_privilege()

            PROCESS_TERMINATE = 0x0001
            kernel = ctypes.windll.kernel32
            h = kernel.OpenProcess(PROCESS_TERMINATE, False, pid)
            if h:
                result = kernel.TerminateProcess(h, 1)
                kernel.CloseHandle(h)
                if result:
                    return {"ok": True}
                # TerminateProcess не сработал — идём дальше
            # OpenProcess вернул NULL — нет доступа, пробуем следующий способ
        except Exception:  # noqa: BLE001
            pass

    # --- 2. psutil ---
    if _HAS_PSUTIL:
        try:
            psutil.Process(pid).terminate()
            return {"ok": True}
        except psutil.NoSuchProcess:
            return {"ok": False, "error": f"Процесс {pid} не найден"}
        except psutil.AccessDenied:
            pass  # пробуем taskkill
        except Exception as exc:  # noqa: BLE001
            pass

    # --- 3. taskkill /F /PID ---
    try:
        r = subprocess.run(
            ["taskkill", "/F", "/PID", str(pid)],
            capture_output=True, timeout=10,
        )
        if r.returncode == 0:
            return {"ok": True}
        msg = (r.stdout + r.stderr).decode("cp866", errors="replace").strip()
        if "не найден" in msg or "not found" in msg.lower():
            return {"ok": False, "error": f"Процесс {pid} не найден"}
        # taskkill тоже отказал — точно нет прав
        return {
            "ok": False,
            "error": (
                f"Нет прав для завершения процесса {pid}. "
                "Агент должен быть запущен от имени администратора "
                "(ПКМ → «Запустить от имени администратора» на run_agent.bat)."
            ),
        }
    except FileNotFoundError:
        return {"ok": False, "error": "taskkill не найден — запустите агента от имени администратора"}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}
