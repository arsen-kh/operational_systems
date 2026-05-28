// Пакет files реализует работу с файлами и дисками на стороне агента.
//
// Функции независимы от сети — их вызывает диспетчер команд агента и возвращает
// результат на сервер.
package files

import (
	"fmt"
	"io"
	"os"
	"path/filepath"
	"syscall"
	"unsafe"

	"golang.org/x/sys/windows"
)

// driveTypes — человекочитаемые типы дисков (GetDriveType → текст).
var driveTypes = map[uint32]string{
	0: "неизвестно",
	1: "нет корня",
	2: "съёмный",
	3: "локальный",
	4: "сетевой",
	5: "CD-ROM",
	6: "RAM-диск",
}

// ListDrives возвращает список логических дисков с типом и объёмом.
func ListDrives() map[string]any {
	var buf [256]uint16
	n, err := windows.GetLogicalDriveStrings(uint32(len(buf)), &buf[0])
	if err != nil {
		return errResp(err.Error())
	}

	drives := []map[string]any{}
	// buf содержит нуль-разделённые строки, завершается двойным нулём
	for i := uint32(0); i < n; {
		j := i
		for j < n && buf[j] != 0 {
			j++
		}
		if j == i {
			break
		}
		root := syscall.UTF16ToString(buf[i : j+1])
		i = j + 1

		rootPtr, _ := windows.UTF16PtrFromString(root)
		dtype := windows.GetDriveType(rootPtr)

		var freeBytesAvailable, totalBytes, totalFreeBytes uint64
		getDiskFreeSpaceEx := windows.NewLazySystemDLL("kernel32.dll").NewProc("GetDiskFreeSpaceExW")
		rootUTF16, _ := windows.UTF16PtrFromString(root)
		getDiskFreeSpaceEx.Call(
			uintptr(unsafe.Pointer(rootUTF16)),
			uintptr(unsafe.Pointer(&freeBytesAvailable)),
			uintptr(unsafe.Pointer(&totalBytes)),
			uintptr(unsafe.Pointer(&totalFreeBytes)),
		)

		drives = append(drives, map[string]any{
			"letter": root,
			"type":   driveTypes[uint32(dtype)],
			"total":  totalBytes,
			"free":   freeBytesAvailable,
		})
	}
	return map[string]any{"ok": true, "drives": drives}
}

// CopyPath копирует файл или папку src в dst.
// Если src — папка, копируется рекурсивно. Если dst — существующая папка,
// объект помещается внутрь неё с исходным именем.
func CopyPath(src, dst string) map[string]any {
	if _, err := os.Stat(src); os.IsNotExist(err) {
		return errResp(fmt.Sprintf("источник не найден: %s", src))
	}

	info, err := os.Stat(src)
	if err != nil {
		return errResp(err.Error())
	}

	var target string
	if info.IsDir() {
		name := filepath.Base(filepath.Clean(src))
		dstInfo, err := os.Stat(dst)
		if err == nil && dstInfo.IsDir() {
			target = filepath.Join(dst, name)
		} else {
			target = dst
		}
		if err := copyDir(src, target); err != nil {
			return errResp(err.Error())
		}
	} else {
		dstInfo, err := os.Stat(dst)
		if err == nil && dstInfo.IsDir() {
			target = filepath.Join(dst, filepath.Base(src))
		} else {
			target = dst
		}
		if err := os.MkdirAll(filepath.Dir(target), 0755); err != nil {
			return errResp(err.Error())
		}
		if err := copyFile(src, target); err != nil {
			return errResp(err.Error())
		}
	}

	abs, _ := filepath.Abs(target)
	return map[string]any{"ok": true, "target": abs}
}

func copyFile(src, dst string) error {
	in, err := os.Open(src)
	if err != nil {
		return err
	}
	defer in.Close()

	out, err := os.Create(dst)
	if err != nil {
		return err
	}
	defer out.Close()

	_, err = io.Copy(out, in)
	return err
}

func copyDir(src, dst string) error {
	return filepath.Walk(src, func(path string, info os.FileInfo, err error) error {
		if err != nil {
			return err
		}
		rel, _ := filepath.Rel(src, path)
		target := filepath.Join(dst, rel)

		if info.IsDir() {
			return os.MkdirAll(target, info.Mode())
		}
		return copyFile(path, target)
	})
}

func errResp(msg string) map[string]any {
	return map[string]any{"ok": false, "error": msg}
}
