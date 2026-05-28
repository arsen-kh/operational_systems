// Пакет netclient реализует сетевой клиент агента.
//
// Step() вызывается сетевой горутиной: при отсутствии соединения — пытается
// подключиться, иначе принимает одно сообщение от сервера. Команды передаются
// диспетчеру агента, ответ отправляется обратно.
package netclient

import (
	"agent/protocol"
	"fmt"
	"net"
	"os"
	"sync"
	"time"
)

// AgentHandler — интерфейс агента, обрабатывающего входящие команды.
type AgentHandler interface {
	Handle(msg map[string]any) map[string]any
}

// NetClient управляет TCP-соединением с сервером.
type NetClient struct {
	agent    AgentHandler
	host     string
	port     int
	connMu   sync.RWMutex // защищает поле conn
	conn     net.Conn
	sendLock sync.Mutex // сериализует отправку
}

// New создаёт клиент для подключения к серверу.
func New(agent AgentHandler, host string, port int) *NetClient {
	return &NetClient{agent: agent, host: host, port: port}
}

// Step — один шаг сетевой горутины: подключиться или принять сообщение.
func (c *NetClient) Step() {
	c.connMu.RLock()
	conn := c.conn
	c.connMu.RUnlock()

	if conn == nil {
		c.connect()
		return
	}

	msg, err := protocol.RecvMsg(conn)
	if err != nil {
		c.reset()
		return
	}
	c.handle(msg)
}

func (c *NetClient) connect() {
	conn, err := net.DialTimeout("tcp", fmt.Sprintf("%s:%d", c.host, c.port), 3*time.Second)
	if err != nil {
		time.Sleep(2 * time.Second)
		return
	}

	hostname, _ := os.Hostname()
	hello := map[string]any{"kind": "hello", "name": hostname}

	c.sendLock.Lock()
	sendErr := protocol.SendMsg(conn, hello)
	c.sendLock.Unlock()

	if sendErr != nil {
		conn.Close()
		return
	}

	c.connMu.Lock()
	c.conn = conn
	c.connMu.Unlock()

	fmt.Printf("[net] подключено к %s:%d\n", c.host, c.port)
}

func (c *NetClient) reset() {
	c.connMu.Lock()
	if c.conn != nil {
		c.conn.Close()
		c.conn = nil
	}
	c.connMu.Unlock()
	fmt.Println("[net] соединение потеряно, переподключение…")
}

func (c *NetClient) handle(msg map[string]any) {
	kind, _ := msg["kind"].(string)
	switch kind {
	case "cmd":
		resp := c.agent.Handle(msg)
		resp["kind"] = "resp"
		resp["id"] = msg["id"]
		c.safeSend(resp)
	case "chat":
		text, _ := msg["text"].(string)
		fmt.Printf("[Админ]: %s\n", text)
	}
}

func (c *NetClient) safeSend(msg map[string]any) {
	c.connMu.RLock()
	conn := c.conn
	c.connMu.RUnlock()

	if conn == nil {
		return
	}

	c.sendLock.Lock()
	defer c.sendLock.Unlock()

	if err := protocol.SendMsg(conn, msg); err != nil {
		go c.reset() // сбросить без дедлока
	}
}

// SendChat отправляет текстовое сообщение чата на сервер.
func (c *NetClient) SendChat(text string) {
	c.safeSend(map[string]any{"kind": "chat", "text": text})
}

// SendInformer отправляет периодическую сводку состояния.
func (c *NetClient) SendInformer(data map[string]any) {
	data["kind"] = "informer"
	c.safeSend(data)
}
