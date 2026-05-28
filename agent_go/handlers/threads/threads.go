// Пакет threads реализует управляемые горутины агента.
//
// Каждая горутина обёрнута в ManagedGoroutine: можно поставить на паузу,
// снять с паузы, остановить, а также сменить приоритет ОС-потока через WinAPI
// (GetCurrentThreadId + OpenThread + SetThreadPriority).
//
// Горутина блокирует ОС-поток (runtime.LockOSThread), чтобы приоритет применялся
// к конкретному потоку планировщика.
package threads

import (
	"context"
	"fmt"
	"runtime"
	"sync"
	"sync/atomic"
	"time"
	"unsafe"

	"golang.org/x/sys/windows"
)

// Уровни приоритета: имя → константа WinAPI THREAD_PRIORITY_*.
var priorityLevels = map[string]int32{
	"idle":          -15,
	"below":         -1,
	"normal":        0,
	"above":         1,
	"high":          2,
	"time_critical": 15,
}

const threadSetInformation = 0x0020

var (
	kernel32          = windows.NewLazySystemDLL("kernel32.dll")
	getCurrentThreadID = kernel32.NewProc("GetCurrentThreadId")
	openThread        = kernel32.NewProc("OpenThread")
	setThreadPriority = kernel32.NewProc("SetThreadPriority")
	closeHandle       = kernel32.NewProc("CloseHandle")
)

// ManagedGoroutine — горутина с поддержкой паузы/стопа/приоритета.
type ManagedGoroutine struct {
	Name     string
	stepFn   func()
	interval time.Duration
	paused   atomic.Bool
	cancel   context.CancelFunc
	tid      atomic.Uint32 // ID ОС-потока (заполняется при старте)
	mu       sync.RWMutex
	priority string
	alive    atomic.Bool
}

// New создаёт управляемую горутину.
func New(name string, stepFn func(), interval time.Duration) *ManagedGoroutine {
	return &ManagedGoroutine{
		Name:     name,
		stepFn:   stepFn,
		interval: interval,
		priority: "normal",
	}
}

// Start запускает горутину в контексте ctx.
func (g *ManagedGoroutine) Start(ctx context.Context) {
	ctx, g.cancel = context.WithCancel(ctx)
	g.alive.Store(true)
	go g.run(ctx)
}

func (g *ManagedGoroutine) run(ctx context.Context) {
	// Привязать горутину к ОС-потоку, чтобы SetThreadPriority работал корректно.
	runtime.LockOSThread()
	defer func() {
		runtime.UnlockOSThread()
		g.alive.Store(false)
	}()

	tid, _, _ := getCurrentThreadID.Call()
	g.tid.Store(uint32(tid))

	for {
		select {
		case <-ctx.Done():
			return
		default:
		}

		if !g.paused.Load() {
			func() {
				defer func() { recover() }() // горутина не должна падать целиком
				g.stepFn()
			}()
		}

		select {
		case <-ctx.Done():
			return
		case <-time.After(g.interval):
		}
	}
}

// Pause приостанавливает выполнение шага.
func (g *ManagedGoroutine) Pause() { g.paused.Store(true) }

// Resume снимает горутину с паузы.
func (g *ManagedGoroutine) Resume() { g.paused.Store(false) }

// Stop останавливает горутину через отмену контекста.
func (g *ManagedGoroutine) Stop() {
	if g.cancel != nil {
		g.cancel()
	}
}

// IsPaused возвращает true, если горутина на паузе.
func (g *ManagedGoroutine) IsPaused() bool { return g.paused.Load() }

// IsAlive возвращает true, если горутина ещё работает.
func (g *ManagedGoroutine) IsAlive() bool { return g.alive.Load() }

// Priority возвращает текущий уровень приоритета.
func (g *ManagedGoroutine) Priority() string {
	g.mu.RLock()
	defer g.mu.RUnlock()
	return g.priority
}

// SetPriority меняет приоритет ОС-потока горутины через WinAPI.
func (g *ManagedGoroutine) SetPriority(level string) bool {
	prio, ok := priorityLevels[level]
	if !ok {
		return false
	}
	tid := g.tid.Load()
	if tid == 0 {
		return false
	}

	h, _, _ := openThread.Call(threadSetInformation, 0, uintptr(tid))
	if h == 0 {
		return false
	}
	defer closeHandle.Call(h)

	// uintptr(uint32(prio)) корректно передаёт отрицательные int32 как DWORD в WinAPI.
	r, _, _ := setThreadPriority.Call(h, uintptr(uint32(prio)))
	if r != 0 {
		g.mu.Lock()
		g.priority = level
		g.mu.Unlock()
	}
	return r != 0
}

// Snapshot возвращает срез с состоянием горутины.
func (g *ManagedGoroutine) Snapshot() map[string]any {
	return map[string]any{
		"name":     g.Name,
		"alive":    g.IsAlive(),
		"paused":   g.IsPaused(),
		"priority": g.Priority(),
	}
}

// --- GoroutineManager — реестр управляемых горутин ---

// GoroutineManager хранит именованный реестр горутин агента.
type GoroutineManager struct {
	mu      sync.RWMutex
	threads map[string]*ManagedGoroutine
}

// NewManager создаёт менеджер горутин.
func NewManager() *GoroutineManager {
	return &GoroutineManager{threads: map[string]*ManagedGoroutine{}}
}

// Add добавляет горутину в реестр.
func (m *GoroutineManager) Add(g *ManagedGoroutine) {
	m.mu.Lock()
	defer m.mu.Unlock()
	m.threads[g.Name] = g
}

// StartAll запускает все горутины в переданном контексте.
func (m *GoroutineManager) StartAll(ctx context.Context) {
	m.mu.RLock()
	defer m.mu.RUnlock()
	for _, g := range m.threads {
		g.Start(ctx)
	}
}

// Snapshot возвращает состояние всех горутин для отображения на сервере.
func (m *GoroutineManager) Snapshot() map[string]any {
	m.mu.RLock()
	defer m.mu.RUnlock()
	list := make([]map[string]any, 0, len(m.threads))
	for _, g := range m.threads {
		list = append(list, g.Snapshot())
	}
	return map[string]any{"ok": true, "threads": list}
}

// Control управляет горутиной по имени (pause/resume/stop).
func (m *GoroutineManager) Control(name, action string) map[string]any {
	m.mu.RLock()
	g, ok := m.threads[name]
	m.mu.RUnlock()
	if !ok {
		return errResp("поток не найден: " + name)
	}
	switch action {
	case "pause":
		g.Pause()
	case "resume":
		g.Resume()
	case "stop":
		g.Stop()
	default:
		return errResp("неизвестное действие: " + action)
	}
	return map[string]any{"ok": true}
}

// SetPriority меняет приоритет горутины по имени.
func (m *GoroutineManager) SetPriority(name, level string) map[string]any {
	m.mu.RLock()
	g, ok := m.threads[name]
	m.mu.RUnlock()
	if !ok {
		return errResp("поток не найден: " + name)
	}
	applied := g.SetPriority(level)
	return map[string]any{"ok": true, "applied": applied, "priority": level}
}

func errResp(msg string) map[string]any {
	return map[string]any{"ok": false, "error": fmt.Sprintf("%s", msg)}
}

// Убеждаемся, что unsafe импортирован (используется в SetPriority косвенно).
var _ = unsafe.Sizeof(0)
