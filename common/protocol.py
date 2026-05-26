"""Сетевой протокол сервер ↔ агент.

Сообщения — это словари, сериализуемые в JSON и предваряемые 4-байтовым префиксом
длины (big-endian). Так приёмник всегда знает, сколько байт читать.

Виды сообщений (поле "kind"):
  • "hello"    — агент представляется серверу при подключении;
  • "cmd"      — команда от сервера агенту (есть "id" для сопоставления ответа);
  • "resp"     — ответ агента на команду (то же "id");
  • "chat"     — текстовое сообщение чата (в любую сторону);
  • "informer" — периодическая сводка состояния от агента.
"""
import json
import struct

_HEADER = struct.Struct("!I")  # 4 байта без знака, big-endian


def send_msg(sock, message: dict) -> None:
    """Отправить словарь как длинно-префиксный JSON."""
    data = json.dumps(message, ensure_ascii=False).encode("utf-8")
    sock.sendall(_HEADER.pack(len(data)) + data)


def _recv_exactly(sock, n: int) -> bytes:
    """Прочитать ровно n байт или вернуть b'' при закрытии соединения."""
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            return b""
        buf.extend(chunk)
    return bytes(buf)


def recv_msg(sock):
    """Принять одно сообщение. Возвращает словарь или None, если соединение закрыто."""
    header = _recv_exactly(sock, _HEADER.size)
    if not header:
        return None
    (length,) = _HEADER.unpack(header)
    payload = _recv_exactly(sock, length)
    if not payload:
        return None
    return json.loads(payload.decode("utf-8"))
