// Пакет plugins реализует подключение внешних DLL-плагинов (LoadLibrary / GetProcAddress).
//
// Агент загружает DLL по пути, получает адрес функции по имени и вызывает её.
// Для вычислительного плагина (compute.dll) известны сигнатуры функций.
// Для filecopy.dll — показывает графическую форму в отдельной горутине.
package plugins

import (
	"fmt"
	"path/filepath"
	"sync"
	"syscall"
)

// loaded — уже загруженные библиотеки: абсолютный путь → *syscall.DLL.
var (
	loadedMu sync.Mutex
	loaded   = map[string]*syscall.DLL{}
)

// Load загружает DLL в память агента (LoadLibrary).
func Load(path string) map[string]any {
	abs, err := filepath.Abs(path)
	if err != nil {
		return errResp(err.Error())
	}
	loadedMu.Lock()
	defer loadedMu.Unlock()
	if _, ok := loaded[abs]; ok {
		return map[string]any{"ok": true}
	}
	dll, err := syscall.LoadDLL(abs)
	if err != nil {
		return errResp(err.Error())
	}
	loaded[abs] = dll
	return map[string]any{"ok": true}
}

// Unload выгружает DLL из памяти (FreeLibrary).
func Unload(path string) map[string]any {
	abs, _ := filepath.Abs(path)
	loadedMu.Lock()
	defer loadedMu.Unlock()
	dll, ok := loaded[abs]
	if !ok {
		return map[string]any{"ok": true, "note": "не была загружена"}
	}
	delete(loaded, abs)
	if err := dll.Release(); err != nil {
		return errResp(err.Error())
	}
	return map[string]any{"ok": true}
}

// ShowForm загружает DLL с GUI-формой и открывает её окно (ShowCopyForm).
// Форма крутит собственный цикл сообщений — запускаем в отдельной горутине.
func ShowForm(path string) map[string]any {
	if resp := Load(path); !resp["ok"].(bool) {
		return resp
	}
	abs, _ := filepath.Abs(path)
	loadedMu.Lock()
	dll := loaded[abs]
	loadedMu.Unlock()

	proc, err := dll.FindProc("ShowCopyForm")
	if err != nil {
		return errResp(err.Error())
	}
	go proc.Call() // нижестоящий цикл сообщений не блокирует агента
	return map[string]any{"ok": true}
}

// Compute вызывает функцию func из compute.dll с аргументами args.
// Поддерживаемые функции: add, mul, factorial, circle_area.
func Compute(path, fn string, args []any) map[string]any {
	if resp := Load(path); !resp["ok"].(bool) {
		return resp
	}
	abs, _ := filepath.Abs(path)
	loadedMu.Lock()
	dll := loaded[abs]
	loadedMu.Unlock()

	proc, err := dll.FindProc(fn)
	if err != nil {
		return errResp(fmt.Sprintf("функция '%s' не найдена: %v", fn, err))
	}

	// Конвертируем аргументы в uintptr
	callArgs := make([]uintptr, len(args))
	for i, a := range args {
		switch v := a.(type) {
		case float64:
			// JSON числа — float64. Для int-функций кастуем.
			callArgs[i] = uintptr(int(v))
		case int:
			callArgs[i] = uintptr(v)
		default:
			callArgs[i] = 0
		}
	}

	r, _, _ := proc.Call(callArgs...)
	return map[string]any{"ok": true, "result": int(r)}
}

func errResp(msg string) map[string]any {
	return map[string]any{"ok": false, "error": msg}
}
