// Пакет processes реализует работу с процессами на стороне агента.
//
// Покрывает тему ЛР «Работа с потоками и процессами»:
//   - proc.run  — запустить команду, перехватить вывод (subprocess)
//   - proc.shell — ShellExecuteW (открыть файл/папку/URL)
//   - proc.list — список запущенных процессов (CreateToolhelp32Snapshot) ← НОВОЕ
//   - proc.kill — завершить процесс по PID (TerminateProcess) ← НОВОЕ
package processes

import (
	"fmt"
	"os/exec"
	"syscall"
	"unsafe"

	"golang.org/x/sys/windows"
	"golang.org/x/text/encoding/charmap"
	"golang.org/x/text/transform"
)

var (
	kernel32      = windows.NewLazySystemDLL("kernel32.dll")
	shell32       = windows.NewLazySystemDLL("shell32.dll")
	shellExecuteW = shell32.NewProc("ShellExecuteW")

	createToolhelp32Snapshot = kernel32.NewProc("CreateToolhelp32Snapshot")
	process32FirstW          = kernel32.NewProc("Process32FirstW")
	process32NextW           = kernel32.NewProc("Process32NextW")
)

const (
	th32CSSnapProcess  = 0x00000002
	invalidHandleValue = ^uintptr(0)
	processTerminate   = 0x0001
)

// PROCESSENTRY32W — структура записи о процессе (WinAPI).
type processEntry32W struct {
	DwSize              uint32
	CntUsage            uint32
	Th32ProcessID       uint32
	Th32DefaultHeapID   uintptr
	Th32ModuleID        uint32
	CntThreads          uint32
	Th32ParentProcessID uint32
	PcPriClassBase      int32
	DwFlags             uint32
	SzExeFile           [260]uint16
}

// PROCESS_MEMORY_COUNTERS — счётчики памяти процесса (K32GetProcessMemoryInfo).
type processMemoryCounters struct {
	CB                         uint32
	PageFaultCount             uint32
	PeakWorkingSetSize         uintptr
	WorkingSetSize             uintptr
	QuotaPeakPagedPoolUsage    uintptr
	QuotaPagedPoolUsage        uintptr
	QuotaPeakNonPagedPoolUsage uintptr
	QuotaNonPagedPoolUsage     uintptr
	PagefileUsage              uintptr
	PeakPagefileUsage          uintptr
}

// RunCommand запускает команду в оболочке и возвращает перехваченный вывод.
func RunCommand(command string) map[string]any {
	if command == "" {
		return errResp("пустая команда")
	}
	cmd := exec.Command("cmd", "/C", command)
	cmd.SysProcAttr = &syscall.SysProcAttr{HideWindow: true}
	raw, _ := cmd.CombinedOutput()

	// Декодируем cp866 (кодировка консоли Windows для кириллицы)
	decoded, _, err := transform.Bytes(charmap.CodePage866.NewDecoder(), raw)
	text := string(raw)
	if err == nil {
		text = string(decoded)
	}

	return map[string]any{
		"ok":     true,
		"output": text,
		"code":   cmd.ProcessState.ExitCode(),
	}
}

// ShellExecute открывает файл/папку/URL через ShellExecuteW (как двойной клик).
func ShellExecute(target, params, verb string) map[string]any {
	if verb == "" {
		verb = "open"
	}
	verbPtr, _ := windows.UTF16PtrFromString(verb)
	filePtr, _ := windows.UTF16PtrFromString(target)

	var paramsPtr *uint16
	if params != "" {
		paramsPtr, _ = windows.UTF16PtrFromString(params)
	}

	r, _, _ := shellExecuteW.Call(
		0,
		uintptr(unsafe.Pointer(verbPtr)),
		uintptr(unsafe.Pointer(filePtr)),
		uintptr(unsafe.Pointer(paramsPtr)),
		0,
		1, // SW_SHOWNORMAL
	)
	if r > 32 {
		return map[string]any{"ok": true, "code": int(r)}
	}
	return errResp(fmt.Sprintf("ShellExecute вернул код %d", r))
}

// ListProcesses возвращает список запущенных процессов: PID, имя, память (RSS).
// Использует CreateToolhelp32Snapshot + Process32FirstW/Process32NextW.
func ListProcesses() map[string]any {
	snap, _, err := createToolhelp32Snapshot.Call(th32CSSnapProcess, 0)
	if snap == invalidHandleValue {
		return errResp(fmt.Sprintf("CreateToolhelp32Snapshot: %v", err))
	}
	defer windows.CloseHandle(windows.Handle(snap))

	var entry processEntry32W
	entry.DwSize = uint32(unsafe.Sizeof(entry))

	processes := []map[string]any{}

	r, _, _ := process32FirstW.Call(snap, uintptr(unsafe.Pointer(&entry)))
	for r != 0 {
		name := syscall.UTF16ToString(entry.SzExeFile[:])
		mem := getProcessMemory(entry.Th32ProcessID)

		processes = append(processes, map[string]any{
			"pid":    int(entry.Th32ProcessID),
			"name":   name,
			"memory": mem,
		})

		entry.DwSize = uint32(unsafe.Sizeof(entry))
		r, _, _ = process32NextW.Call(snap, uintptr(unsafe.Pointer(&entry)))
	}

	return map[string]any{"ok": true, "processes": processes}
}

// KillProcess завершает процесс по PID через TerminateProcess.
func KillProcess(pid uint32) map[string]any {
	h, err := windows.OpenProcess(processTerminate, false, pid)
	if err != nil {
		return errResp(fmt.Sprintf("OpenProcess(%d): %v", pid, err))
	}
	defer windows.CloseHandle(h)

	if err := windows.TerminateProcess(h, 1); err != nil {
		return errResp(fmt.Sprintf("TerminateProcess(%d): %v", pid, err))
	}
	return map[string]any{"ok": true}
}

// getProcessMemory возвращает WorkingSetSize (RSS) процесса в байтах.
func getProcessMemory(pid uint32) uint64 {
	const processQueryInformation = 0x0400
	const processVMRead = 0x0010

	h, err := windows.OpenProcess(processQueryInformation|processVMRead, false, pid)
	if err != nil {
		return 0
	}
	defer windows.CloseHandle(h)

	var pmc processMemoryCounters
	pmc.CB = uint32(unsafe.Sizeof(pmc))

	k32GetPMI := kernel32.NewProc("K32GetProcessMemoryInfo")
	r, _, _ := k32GetPMI.Call(
		uintptr(h),
		uintptr(unsafe.Pointer(&pmc)),
		uintptr(pmc.CB),
	)
	if r == 0 {
		return 0
	}
	return uint64(pmc.WorkingSetSize)
}

func errResp(msg string) map[string]any {
	return map[string]any{"ok": false, "error": msg}
}
