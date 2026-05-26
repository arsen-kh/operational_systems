"""Сетевое ядро сервера: приём агентов и обмен командами.

ServerCore слушает TCP-порт, принимает несколько агентов, хранит их список и
позволяет выбрать активного. Команды от вкладок отправляются активному агенту
синхронно (запрос/ответ сопоставляются по полю "id"). Чат и информер приходят
асинхронно и пробрасываются в интерфейс через сигналы Qt.
"""
import socket
import threading
import itertools

from PyQt5.QtCore import QObject, pyqtSignal

from common.protocol import send_msg, recv_msg

DEFAULT_PORT = 9009


class ClientConn:
    """Одно подключение агента."""

    def __init__(self, sock, addr, name):
        self.sock = sock
        self.addr = addr
        self.name = name
        self.send_lock = threading.Lock()
        self._pending = {}     # id -> Event
        self._results = {}     # id -> dict

    def label(self):
        return f"{self.name} ({self.addr[0]}:{self.addr[1]})"


class ServerCore(QObject):
    clientConnected = pyqtSignal(object)     # ClientConn
    clientDisconnected = pyqtSignal(object)  # ClientConn
    chatReceived = pyqtSignal(str)           # "имя: текст"
    informerReceived = pyqtSignal(object)    # dict

    def __init__(self, port=DEFAULT_PORT):
        super().__init__()
        self.port = port
        self._srv = None
        self._clients = []
        self.active = None
        self._ids = itertools.count(1)
        self._running = False

    # ---------- запуск / остановка ----------
    def start(self):
        self._srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._srv.bind(("0.0.0.0", self.port))
        self._srv.listen(5)
        self._running = True
        threading.Thread(target=self._accept_loop, daemon=True).start()

    def stop(self):
        self._running = False
        try:
            self._srv.close()
        except OSError:
            pass

    def _accept_loop(self):
        while self._running:
            try:
                sock, addr = self._srv.accept()
            except OSError:
                break
            threading.Thread(target=self._handshake, args=(sock, addr), daemon=True).start()

    def _handshake(self, sock, addr):
        hello = recv_msg(sock)
        name = (hello or {}).get("name", "agent") if hello else "agent"
        conn = ClientConn(sock, addr, name)
        self._clients.append(conn)
        if self.active is None:
            self.active = conn
        self.clientConnected.emit(conn)
        self._reader_loop(conn)

    # ---------- приём сообщений от агента ----------
    def _reader_loop(self, conn):
        while self._running:
            try:
                msg = recv_msg(conn.sock)
            except OSError:
                break
            if msg is None:
                break
            kind = msg.get("kind")
            if kind == "resp":
                mid = msg.get("id")
                ev = conn._pending.get(mid)
                if ev:
                    conn._results[mid] = msg
                    ev.set()
            elif kind == "chat":
                self.chatReceived.emit(f"{conn.name}: {msg.get('text', '')}")
            elif kind == "informer":
                self.informerReceived.emit(msg)
        self._drop(conn)

    def _drop(self, conn):
        if conn in self._clients:
            self._clients.remove(conn)
        if self.active is conn:
            self.active = self._clients[0] if self._clients else None
        try:
            conn.sock.close()
        except OSError:
            pass
        self.clientDisconnected.emit(conn)

    # ---------- API для интерфейса ----------
    def clients(self):
        return list(self._clients)

    def set_active(self, conn):
        if conn in self._clients:
            self.active = conn

    def has_client(self):
        return self.active is not None

    def disconnect_client(self, conn):
        try:
            conn.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    def request(self, message: dict, timeout: float = 15.0):
        """Отправить команду активному агенту и дождаться ответа."""
        conn = self.active
        if conn is None:
            return {"ok": False, "error": "Нет активного агента."}
        mid = next(self._ids)
        ev = threading.Event()
        conn._pending[mid] = ev
        message = dict(message, kind="cmd", id=mid)
        try:
            with conn.send_lock:
                send_msg(conn.sock, message)
        except OSError as exc:
            conn._pending.pop(mid, None)
            return {"ok": False, "error": f"Соединение потеряно: {exc}"}
        if ev.wait(timeout):
            conn._pending.pop(mid, None)
            return conn._results.pop(mid, None)
        conn._pending.pop(mid, None)
        return {"ok": False, "error": "Таймаут ответа агента."}

    def send_chat(self, text: str):
        conn = self.active
        if conn is None:
            return
        try:
            with conn.send_lock:
                send_msg(conn.sock, {"kind": "chat", "text": text})
        except OSError:
            pass
