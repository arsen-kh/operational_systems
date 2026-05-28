// Пакет registry реализует работу с реестром Windows на стороне агента.
//
// Поддерживается: чтение ключа (подключи + значения), создание ключа,
// запись строкового значения, удаление значения и ключа.
// Дополнительно: защита ключа от изменений, смена обоев рабочего стола.
package registry

import (
	"fmt"
	"strings"
	"sync"
	"unsafe"

	"golang.org/x/sys/windows"
	"golang.org/x/sys/windows/registry"
)

// hives — маппинг строковых имён корней реестра на константы.
var hives = map[string]registry.Key{
	"HKEY_CLASSES_ROOT":   registry.CLASSES_ROOT,
	"HKEY_CURRENT_USER":   registry.CURRENT_USER,
	"HKEY_LOCAL_MACHINE":  registry.LOCAL_MACHINE,
	"HKEY_USERS":          registry.USERS,
	"HKEY_CURRENT_CONFIG": registry.CURRENT_CONFIG,
}

// protectedMu защищает множество защищённых ключей.
var (
	protectedMu sync.RWMutex
	protected   = map[string]struct{}{}
)

// splitPath разбивает полный путь "HKEY_*\sub\key" на корень и остаток.
func splitPath(path string) (registry.Key, string, error) {
	parts := strings.SplitN(path, `\`, 2)
	root, ok := hives[parts[0]]
	if !ok {
		return 0, "", fmt.Errorf("неизвестный корень реестра: %s", parts[0])
	}
	sub := ""
	if len(parts) > 1 {
		sub = parts[1]
	}
	return root, sub, nil
}

func isProtected(path string) bool {
	key := strings.ToUpper(strings.TrimRight(path, `\`))
	protectedMu.RLock()
	defer protectedMu.RUnlock()
	for p := range protected {
		if key == p || strings.HasPrefix(key, p+`\`) {
			return true
		}
	}
	return false
}

// ListKey возвращает подключи и значения указанного ключа.
func ListKey(path string) map[string]any {
	root, sub, err := splitPath(path)
	if err != nil {
		return errResp(err.Error())
	}

	k, err := registry.OpenKey(root, sub, registry.QUERY_VALUE|registry.ENUMERATE_SUB_KEYS)
	if err != nil {
		return errResp(err.Error())
	}
	defer k.Close()

	subkeys, _ := k.ReadSubKeyNames(-1)
	if subkeys == nil {
		subkeys = []string{}
	}

	names, _ := k.ReadValueNames(-1)
	values := []map[string]any{}
	for _, name := range names {
		displayName := name
		if name == "" {
			displayName = "(По умолчанию)"
		}

		// Пробуем строку
		if s, typ, err := k.GetStringValue(name); err == nil {
			values = append(values, map[string]any{"name": displayName, "data": s, "type": int(typ)})
			continue
		}
		// Пробуем целое
		if i, typ, err := k.GetIntegerValue(name); err == nil {
			values = append(values, map[string]any{"name": displayName, "data": fmt.Sprintf("%d", i), "type": int(typ)})
			continue
		}
		// Бинарные/прочие
		values = append(values, map[string]any{"name": displayName, "data": "(binary)", "type": 0})
	}

	return map[string]any{"ok": true, "subkeys": subkeys, "values": values}
}

// CreateKey создаёт новый подключ name внутри ключа path.
func CreateKey(path, name string) map[string]any {
	root, sub, err := splitPath(path)
	if err != nil {
		return errResp(err.Error())
	}
	full := name
	if sub != "" {
		full = sub + `\` + name
	}
	newKey, _, err := registry.CreateKey(root, full, registry.ALL_ACCESS)
	if err != nil {
		return errResp(err.Error())
	}
	newKey.Close()
	return map[string]any{"ok": true}
}

// SetValue записывает строковое значение name = data в ключ path.
func SetValue(path, name, data string) map[string]any {
	if isProtected(path) {
		return errResp("ключ защищён от изменений")
	}
	root, sub, err := splitPath(path)
	if err != nil {
		return errResp(err.Error())
	}
	k, err := registry.OpenKey(root, sub, registry.SET_VALUE)
	if err != nil {
		return errResp(err.Error())
	}
	defer k.Close()
	if err := k.SetStringValue(name, data); err != nil {
		return errResp(err.Error())
	}
	return map[string]any{"ok": true}
}

// DeleteValue удаляет значение name из ключа path.
func DeleteValue(path, name string) map[string]any {
	if isProtected(path) {
		return errResp("ключ защищён от изменений")
	}
	root, sub, err := splitPath(path)
	if err != nil {
		return errResp(err.Error())
	}
	k, err := registry.OpenKey(root, sub, registry.SET_VALUE)
	if err != nil {
		return errResp(err.Error())
	}
	defer k.Close()
	if err := k.DeleteValue(name); err != nil {
		return errResp(err.Error())
	}
	return map[string]any{"ok": true}
}

// DeleteKey удаляет (пустой) ключ path.
func DeleteKey(path string) map[string]any {
	if isProtected(path) {
		return errResp("ключ защищён от изменений")
	}
	root, sub, err := splitPath(path)
	if err != nil {
		return errResp(err.Error())
	}
	if err := registry.DeleteKey(root, sub); err != nil {
		return errResp(err.Error())
	}
	return map[string]any{"ok": true}
}

// ProtectKey включает/снимает защиту ключа от изменения и удаления.
func ProtectKey(path string, on bool) map[string]any {
	key := strings.ToUpper(strings.TrimRight(path, `\`))
	protectedMu.Lock()
	defer protectedMu.Unlock()
	if on {
		protected[key] = struct{}{}
	} else {
		delete(protected, key)
	}
	return map[string]any{"ok": true, "protected": on}
}

// SetWallpaper меняет обои рабочего стола: записывает путь в реестр и применяет через WinAPI.
func SetWallpaper(imagePath string) map[string]any {
	// 1. Записываем в реестр
	k, err := registry.OpenKey(registry.CURRENT_USER, `Control Panel\Desktop`, registry.SET_VALUE)
	if err != nil {
		return errResp(err.Error())
	}
	k.SetStringValue("Wallpaper", imagePath)
	k.Close()

	// 2. Применяем через SystemParametersInfoW
	const (
		spiSetDeskWallpaper = 0x0014
		spifUpdateIniFile   = 0x01
		spifSendChange      = 0x02
	)
	user32 := windows.NewLazySystemDLL("user32.dll")
	spi := user32.NewProc("SystemParametersInfoW")
	pathPtr, _ := windows.UTF16PtrFromString(imagePath)
	r, _, _ := spi.Call(
		spiSetDeskWallpaper,
		0,
		uintptr(unsafe.Pointer(pathPtr)),
		spifUpdateIniFile|spifSendChange,
	)
	if r == 0 {
		return errResp("SystemParametersInfo вернул ошибку")
	}
	return map[string]any{"ok": true}
}

func errResp(msg string) map[string]any {
	return map[string]any{"ok": false, "error": msg}
}
