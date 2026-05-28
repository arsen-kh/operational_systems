// Пакет dispatcher реализует таблицу команд агента.
//
// Сервер присылает сообщение {cmd: "<имя>", ...}. Диспетчер находит нужный
// обработчик и возвращает его результат.
package dispatcher

import (
	"agent/handlers/files"
	"agent/handlers/hooks"
	"agent/handlers/plugins"
	"agent/handlers/processes"
	"agent/handlers/registry"
	"agent/handlers/threads"
	"agent/handlers/winmgr"
	"fmt"
)

// HandlerFunc — тип функции-обработчика команды.
type HandlerFunc func(map[string]any) map[string]any

// Dispatcher хранит таблицу команда → обработчик.
type Dispatcher struct {
	handlers map[string]HandlerFunc
}

// New строит диспетчер. tm — менеджер горутин для команд threads.*.
func New(tm *threads.GoroutineManager) *Dispatcher {
	d := &Dispatcher{handlers: make(map[string]HandlerFunc)}
	d.register(tm)
	return d
}

func (d *Dispatcher) register(tm *threads.GoroutineManager) {
	// --- процессы / консоль ---
	d.handlers["proc.run"] = func(p map[string]any) map[string]any {
		return processes.RunCommand(str(p, "command"))
	}
	d.handlers["proc.shell"] = func(p map[string]any) map[string]any {
		return processes.ShellExecute(str(p, "target"), strOr(p, "params", ""), strOr(p, "verb", "open"))
	}
	d.handlers["proc.list"] = func(p map[string]any) map[string]any {
		return processes.ListProcesses()
	}
	d.handlers["proc.kill"] = func(p map[string]any) map[string]any {
		return processes.KillProcess(uint32(intVal(p, "pid")))
	}

	// --- файлы и диски ---
	d.handlers["files.copy"] = func(p map[string]any) map[string]any {
		return files.CopyPath(str(p, "src"), str(p, "dst"))
	}
	d.handlers["files.drives"] = func(p map[string]any) map[string]any {
		return files.ListDrives()
	}

	// --- реестр ---
	d.handlers["reg.list"] = func(p map[string]any) map[string]any {
		return registry.ListKey(str(p, "path"))
	}
	d.handlers["reg.create"] = func(p map[string]any) map[string]any {
		return registry.CreateKey(str(p, "path"), str(p, "name"))
	}
	d.handlers["reg.set"] = func(p map[string]any) map[string]any {
		return registry.SetValue(str(p, "path"), str(p, "name"), str(p, "data"))
	}
	d.handlers["reg.delete_value"] = func(p map[string]any) map[string]any {
		return registry.DeleteValue(str(p, "path"), str(p, "name"))
	}
	d.handlers["reg.delete_key"] = func(p map[string]any) map[string]any {
		return registry.DeleteKey(str(p, "path"))
	}
	d.handlers["reg.protect"] = func(p map[string]any) map[string]any {
		on := true
		if v, ok := p["on"].(bool); ok {
			on = v
		}
		return registry.ProtectKey(str(p, "path"), on)
	}
	d.handlers["reg.wallpaper"] = func(p map[string]any) map[string]any {
		return registry.SetWallpaper(str(p, "path"))
	}

	// --- окна ---
	d.handlers["win.list"] = func(p map[string]any) map[string]any {
		return winmgr.ListWindows()
	}
	d.handlers["win.setpos"] = func(p map[string]any) map[string]any {
		return winmgr.SetPos(intVal(p, "hwnd"), intVal(p, "x"), intVal(p, "y"), intVal(p, "w"), intVal(p, "h"))
	}
	d.handlers["win.show"] = func(p map[string]any) map[string]any {
		return winmgr.Show(intVal(p, "hwnd"), str(p, "mode"))
	}
	d.handlers["win.rename"] = func(p map[string]any) map[string]any {
		return winmgr.Rename(intVal(p, "hwnd"), str(p, "title"))
	}
	d.handlers["win.virus_start"] = func(p map[string]any) map[string]any {
		return winmgr.StartVirus(intVal(p, "hwnd"))
	}
	d.handlers["win.virus_stop"] = func(p map[string]any) map[string]any {
		return winmgr.StopVirus(intVal(p, "hwnd"))
	}

	// --- DLL-плагины ---
	d.handlers["dll.load"] = func(p map[string]any) map[string]any {
		return plugins.Load(str(p, "path"))
	}
	d.handlers["dll.unload"] = func(p map[string]any) map[string]any {
		return plugins.Unload(str(p, "path"))
	}
	d.handlers["dll.compute"] = func(p map[string]any) map[string]any {
		args, _ := p["args"].([]any)
		return plugins.Compute(str(p, "path"), str(p, "func"), args)
	}
	d.handlers["dll.form"] = func(p map[string]any) map[string]any {
		return plugins.ShowForm(str(p, "path"))
	}

	// --- глобальный хук клавиатуры ---
	d.handlers["hook.start"] = func(p map[string]any) map[string]any {
		return hooks.Start(str(p, "path"))
	}
	d.handlers["hook.stop"] = func(p map[string]any) map[string]any {
		return hooks.Stop()
	}
	d.handlers["hook.stats"] = func(p map[string]any) map[string]any {
		return hooks.Stats()
	}

	// --- управление горутинами агента ---
	d.handlers["threads.list"] = func(p map[string]any) map[string]any {
		return tm.Snapshot()
	}
	d.handlers["threads.control"] = func(p map[string]any) map[string]any {
		return tm.Control(str(p, "name"), str(p, "action"))
	}
	d.handlers["threads.priority"] = func(p map[string]any) map[string]any {
		return tm.SetPriority(str(p, "name"), str(p, "level"))
	}
}

// Dispatch находит обработчик команды cmd и вызывает его с параметрами params.
func (d *Dispatcher) Dispatch(cmd string, params map[string]any) map[string]any {
	fn, ok := d.handlers[cmd]
	if !ok {
		return map[string]any{"ok": false, "error": fmt.Sprintf("неизвестная команда: %s", cmd)}
	}
	return fn(params)
}

// --- вспомогательные функции извлечения параметров ---

func str(p map[string]any, key string) string {
	v, _ := p[key].(string)
	return v
}

func strOr(p map[string]any, key, def string) string {
	if v, ok := p[key].(string); ok && v != "" {
		return v
	}
	return def
}

func intVal(p map[string]any, key string) int {
	switch v := p[key].(type) {
	case float64:
		return int(v)
	case int:
		return v
	}
	return 0
}
