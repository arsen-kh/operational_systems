"""Диспетчер команд агента: сопоставление имени команды и обработчика.

Сервер присылает сообщение вида {"cmd": "<имя>", ...}. Диспетчер находит нужную
функцию-обработчик и возвращает её результат. По мере добавления модулей таблица
расширяется.
"""
from client.handlers import files, registry, windows, processes, plugins, hooks


def build_dispatch(agent):
    """Построить таблицу команд. `agent` даёт доступ к менеджеру потоков и пр."""
    tm = agent.threads
    return {
        # процессы / удалённая консоль
        "proc.run": lambda p: processes.run_command(p["command"]),
        "proc.shell": lambda p: processes.shell_execute(
            p["target"], p.get("params", ""), p.get("verb", "open")),
        "proc.list": lambda p: processes.list_processes(),
        "proc.kill": lambda p: processes.kill_process(int(p["pid"])),
        # файлы и диски
        "files.copy": lambda p: files.copy_path(p["src"], p["dst"]),
        "files.drives": lambda p: files.list_drives(),
        # реестр
        "reg.list": lambda p: registry.list_key(p["path"]),
        "reg.create": lambda p: registry.create_key(p["path"], p["name"]),
        "reg.set": lambda p: registry.set_value(p["path"], p["name"], p["data"]),
        "reg.delete_value": lambda p: registry.delete_value(p["path"], p["name"]),
        "reg.delete_key": lambda p: registry.delete_key(p["path"]),
        "reg.protect": lambda p: registry.protect_key(p["path"], p.get("on", True)),
        "reg.wallpaper": lambda p: registry.set_wallpaper(p["path"]),
        # окна
        "win.list": lambda p: windows.list_windows(),
        "win.setpos": lambda p: windows.set_pos(p["hwnd"], p["x"], p["y"], p["w"], p["h"]),
        "win.show": lambda p: windows.show(p["hwnd"], p["mode"]),
        "win.rename": lambda p: windows.rename(p["hwnd"], p["title"]),
        "win.virus_start": lambda p: windows.start_virus(p["hwnd"]),
        "win.virus_stop": lambda p: windows.stop_virus(p["hwnd"]),
        # плагины (DLL)
        "dll.load": lambda p: plugins.load(p["path"]),
        "dll.unload": lambda p: plugins.unload(p["path"]),
        "dll.compute": lambda p: plugins.compute(p["path"], p["func"], p.get("args", [])),
        "dll.form": lambda p: plugins.show_form(p["path"]),
        # глобальная ловушка клавиатуры
        "hook.start": lambda p: hooks.start(p["path"]),
        "hook.stop": lambda p: hooks.stop(),
        "hook.stats": lambda p: hooks.stats(),
        # управление потоками самого агента
        "threads.list": lambda p: tm.snapshot(),
        "threads.control": lambda p: tm.control(p["name"], p["action"]),
        "threads.priority": lambda p: tm.set_priority(p["name"], p["level"]),
    }
