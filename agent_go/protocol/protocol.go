// Пакет protocol реализует сетевой протокол сервер ↔ агент.
//
// Сообщения — словари (map[string]any), сериализуемые в JSON и предваряемые
// 4-байтовым префиксом длины (big-endian). Совместим с Python-реализацией.
//
// Виды сообщений (поле "kind"):
//   - "hello"    — агент представляется серверу при подключении
//   - "cmd"      — команда от сервера агенту (есть "id" для сопоставления)
//   - "resp"     — ответ агента на команду (то же "id")
//   - "chat"     — текстовое сообщение чата
//   - "informer" — периодическая сводка состояния от агента
package protocol

import (
	"encoding/binary"
	"encoding/json"
	"fmt"
	"net"
)

// SendMsg сериализует msg в JSON и отправляет с 4-байтовым big-endian префиксом длины.
func SendMsg(conn net.Conn, msg map[string]any) error {
	data, err := json.Marshal(msg)
	if err != nil {
		return fmt.Errorf("marshal: %w", err)
	}
	header := make([]byte, 4)
	binary.BigEndian.PutUint32(header, uint32(len(data)))
	_, err = conn.Write(append(header, data...))
	return err
}

// RecvMsg принимает одно сообщение. Возвращает nil и ошибку при закрытии соединения.
func RecvMsg(conn net.Conn) (map[string]any, error) {
	header := make([]byte, 4)
	if _, err := readExactly(conn, header); err != nil {
		return nil, err
	}
	length := binary.BigEndian.Uint32(header)
	payload := make([]byte, length)
	if _, err := readExactly(conn, payload); err != nil {
		return nil, err
	}
	var msg map[string]any
	if err := json.Unmarshal(payload, &msg); err != nil {
		return nil, fmt.Errorf("unmarshal: %w", err)
	}
	return msg, nil
}

// readExactly читает ровно len(buf) байт из conn.
func readExactly(conn net.Conn, buf []byte) (int, error) {
	total := 0
	for total < len(buf) {
		n, err := conn.Read(buf[total:])
		total += n
		if err != nil {
			return total, err
		}
	}
	return total, nil
}
