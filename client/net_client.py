"""Сетевой клиент агента: подключение к серверу и обмен сообщениями.

Шаг `step()` вызывается сетевым потоком агента: при отсутствии соединения — пытается
подключиться, иначе принимает одно сообщение от сервера. Команды передаются диспетчеру
агента, ответ отправляется обратно. Поддерживаются чат и отправка информера.
"""
import socket
import time
import threading
import platform

from common.protocol import send_msg, recv_msg


class NetClient:
    def __init__(self, agent, host, port):
        self.agent = agent
        self.host = host
        self.port = port
        self.sock = None
        self._send_lock = threading.Lock()

    def step(self):
        if self.sock is None:
            self._connect()
            return
        try:
            msg = recv_msg(self.sock)
        except OSError:
            self._reset()
            return
        if msg is None:
            self._reset()
            return
        self._handle(msg)

    def _connect(self):
        try:
            sock = socket.create_connection((self.host, self.port), timeout=3)
            with self._send_lock:
                send_msg(sock, {"kind": "hello", "name": platform.node()})
            self.sock = sock
            print(f"[net] подключено к {self.host}:{self.port}")
        except OSError:
            time.sleep(2)  # сервер недоступен — повторим позже

    def _reset(self):
        try:
            self.sock.close()
        except OSError:
            pass
        self.sock = None
        print("[net] соединение потеряно, переподключение…")

    def _handle(self, msg: dict):
        kind = msg.get("kind")
        if kind == "cmd":
            resp = self.agent.handle(msg)
            resp = dict(resp, kind="resp", id=msg.get("id"))
            self._safe_send(resp)
        elif kind == "chat":
            print(f"[Админ]: {msg.get('text', '')}")

    def _safe_send(self, message: dict):
        if self.sock is None:
            return
        try:
            with self._send_lock:
                send_msg(self.sock, message)
        except OSError:
            self._reset()

    def send_chat(self, text: str):
        self._safe_send({"kind": "chat", "text": text})

    def send_informer(self, data: dict):
        self._safe_send(dict(data, kind="informer"))
