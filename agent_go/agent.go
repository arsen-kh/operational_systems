// agent.go — основная структура агента с 4 управляемыми горутинами.
package main

import (
	"agent/dispatcher"
	"agent/handlers/threads"
	"agent/handlers/winmgr"
	"agent/netclient"
	"bufio"
	"context"
	"fmt"
	"os"
	"time"
)

// Agent — фоновая программа на целевом ПК.
//
// Многогорутинная архитектура (главная горутина + 4 управляемых):
//   - network  — связь с сервером (step раз в 1 сек)
//   - monitor  — периодический сбор информации и отправка informer (2 сек)
//   - hook     — обработка событий хука (0.5 сек) — заглушка
//   - worker   — фоновые задачи (0.3 сек) — заглушка
//
// Сервер может ставить горутины на паузу/стоп и менять их приоритет.
type Agent struct {
	host string
	port int
	net  *netclient.NetClient
	tm   *threads.GoroutineManager
	disp *dispatcher.Dispatcher
}

// newAgent создаёт агента с настроенными зависимостями.
func newAgent(host string, port int) *Agent {
	a := &Agent{host: host, port: port}
	a.tm = threads.NewManager()
	a.disp = dispatcher.New(a.tm)
	a.net = netclient.New(a, host, port)
	return a
}

// Handle обрабатывает входящую команду от сервера.
func (a *Agent) Handle(msg map[string]any) map[string]any {
	cmd, _ := msg["cmd"].(string)
	return a.disp.Dispatch(cmd, msg)
}

// run запускает агента: стартует горутины и блокируется до сигнала завершения.
func (a *Agent) run() {
	ctx := context.Background()

	a.tm.Add(threads.New("network", func() { a.net.Step() }, 1*time.Second))
	a.tm.Add(threads.New("monitor", func() { a.monitorStep() }, 2*time.Second))
	a.tm.Add(threads.New("hook", func() {}, 500*time.Millisecond))
	a.tm.Add(threads.New("worker", func() {}, 300*time.Millisecond))

	a.tm.StartAll(ctx)

	go a.chatInputLoop()

	fmt.Printf("[agent] запущен, горутин: 4; сервер %s:%d\n", a.host, a.port)
	fmt.Println("[agent] введите текст и Enter, чтобы написать администратору в чат")

	// Блокируемся навсегда (остановка через Ctrl+C).
	select {}
}

// monitorStep отправляет серверу сводку состояния (число открытых окон).
func (a *Agent) monitorStep() {
	res := winmgr.ListWindows()
	winCount := 0
	if ok, _ := res["ok"].(bool); ok {
		if wins, ok := res["windows"].([]map[string]any); ok {
			winCount = len(wins)
		}
	}
	a.net.SendInformer(map[string]any{"windows": winCount})
}

// chatInputLoop читает строки из stdin и отправляет их администратору.
func (a *Agent) chatInputLoop() {
	scanner := bufio.NewScanner(os.Stdin)
	for scanner.Scan() {
		if text := scanner.Text(); text != "" {
			a.net.SendChat(text)
		}
	}
}
