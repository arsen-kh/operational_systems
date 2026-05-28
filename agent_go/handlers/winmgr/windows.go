// Пакет windows реализует диспетчер окон на стороне агента (WinAPI через syscall).
//
// Операции: список окон, переместить/изменить размер, свернуть/развернуть,
// переименовать заголовок, режим «Вирус» (окно хаотично бегает по экрану).
package winmgr

import (
	"context"
	"math/rand"
	"sync"
	"syscall"
	"time"
	"unsafe"

	"golang.org/x/sys/windows"
)

var (
	user32          = windows.NewLazySystemDLL("user32.dll")
	enumWindowsProc = user32.NewProc("EnumWindows")
	isWindowVisible = user32.NewProc("IsWindowVisible")
	getWindowText   = user32.NewProc("GetWindowTextW")
	moveWindow      = user32.NewProc("MoveWindow")
	showWindow      = user32.NewProc("ShowWindow")
	setWindowText   = user32.NewProc("SetWindowText")
	setWindowPos    = user32.NewProc("SetWindowPos")
	getSystemMetrics = user32.NewProc("GetSystemMetrics")
)

// showModes — режимы ShowWindow.
var showModes = map[string]uintptr{
	"minimize": 6, // SW_MINIMIZE
	"maximize": 3, // SW_MAXIMIZE
	"restore":  9, // SW_RESTORE
}

const (
	swpNoZOrder = 0x0004
	swpNoSize   = 0x0001
)

// --- EnumWindows с глобальным состоянием (одна NewCallback на весь процесс) ---

var (
	enumMu     sync.Mutex
	enumResult []map[string]any
	enumCb     = syscall.NewCallback(enumCallback)
)

func enumCallback(hwnd, _ uintptr) uintptr {
	vis, _, _ := isWindowVisible.Call(hwnd)
	if vis == 0 {
		return 1
	}
	var buf [512]uint16
	getWindowText.Call(hwnd, uintptr(unsafe.Pointer(&buf[0])), 512)
	title := syscall.UTF16ToString(buf[:])
	if title != "" {
		enumResult = append(enumResult, map[string]any{
			"hwnd":  int(hwnd),
			"title": title,
		})
	}
	return 1 // продолжить перечисление
}

// ListWindows возвращает список видимых окон с заголовками.
func ListWindows() map[string]any {
	enumMu.Lock()
	defer enumMu.Unlock()
	enumResult = nil
	enumWindowsProc.Call(enumCb, 0)
	result := make([]map[string]any, len(enumResult))
	copy(result, enumResult)
	return map[string]any{"ok": true, "windows": result}
}

// SetPos перемещает окно и задаёт размер (move + resize).
func SetPos(hwnd, x, y, w, h int) map[string]any {
	r, _, err := moveWindow.Call(
		uintptr(hwnd), uintptr(x), uintptr(y), uintptr(w), uintptr(h), 1,
	)
	if r == 0 {
		return errResp(err.Error())
	}
	return map[string]any{"ok": true}
}

// Show сворачивает / разворачивает / восстанавливает окно.
func Show(hwnd int, mode string) map[string]any {
	m, ok := showModes[mode]
	if !ok {
		return errResp("неизвестный режим: " + mode)
	}
	showWindow.Call(uintptr(hwnd), m)
	return map[string]any{"ok": true}
}

// Rename переименовывает заголовок окна.
func Rename(hwnd int, title string) map[string]any {
	ptr, err := windows.UTF16PtrFromString(title)
	if err != nil {
		return errResp(err.Error())
	}
	setWindowText.Call(uintptr(hwnd), uintptr(unsafe.Pointer(ptr)))
	return map[string]any{"ok": true}
}

// --- Режим «Вирус» ---

var virusStops sync.Map // hwnd(int) -> context.CancelFunc

// StartVirus запускает горутину, которая хаотично перемещает окно.
func StartVirus(hwnd int) map[string]any {
	if _, exists := virusStops.Load(hwnd); exists {
		return map[string]any{"ok": true, "note": "уже запущено"}
	}
	ctx, cancel := context.WithCancel(context.Background())
	virusStops.Store(hwnd, cancel)
	go virusLoop(ctx, hwnd)
	return map[string]any{"ok": true}
}

// StopVirus останавливает режим «Вирус» для окна.
func StopVirus(hwnd int) map[string]any {
	if v, ok := virusStops.LoadAndDelete(hwnd); ok {
		v.(context.CancelFunc)()
	}
	return map[string]any{"ok": true}
}

func virusLoop(ctx context.Context, hwnd int) {
	scrW, _, _ := getSystemMetrics.Call(0) // SM_CXSCREEN
	scrH, _, _ := getSystemMetrics.Call(1) // SM_CYSCREEN
	rng := rand.New(rand.NewSource(time.Now().UnixNano()))

	for {
		select {
		case <-ctx.Done():
			return
		default:
		}
		x := rng.Intn(int(scrW))
		y := rng.Intn(int(scrH))
		setWindowPos.Call(uintptr(hwnd), 0, uintptr(x), uintptr(y), 0, 0, swpNoZOrder|swpNoSize)
		time.Sleep(150 * time.Millisecond)
	}
}

func errResp(msg string) map[string]any {
	return map[string]any{"ok": false, "error": msg}
}
