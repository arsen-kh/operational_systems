"""Агент (Client) — фоновая программа на целевом ПК.

Многопоточная архитектура (главный поток + 4 управляемых дочерних):
  • network  — связь с сервером (наполняется в модуле сети);
  • monitor  — периодический сбор системной информации (информер);
  • hook     — обработка событий глобальной ловушки;
  • worker   — выполнение фоновых/длительных задач из очереди.

Сервер может ставить дочерние потоки на паузу/стоп и менять их приоритет.

Запуск:  python client/agent.py [host] [port]
"""
import sys
import os
import time
import queue

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from client.handlers.threads_ctl import ThreadManager, ManagedThread
from client.dispatcher import build_dispatch

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 9009


class Agent:
    def __init__(self, host=DEFAULT_HOST, port=DEFAULT_PORT):
        self.host = host
        self.port = port
        self.task_queue = queue.Queue()       # обмен данными между потоками
        self.threads = ThreadManager()
        self._setup_threads()
        self.dispatch = build_dispatch(self)

    def _setup_threads(self):
        self.threads.add(ManagedThread("network", self._net_step, interval=1.0))
        self.threads.add(ManagedThread("monitor", self._monitor_step, interval=2.0))
        self.threads.add(ManagedThread("hook", self._hook_step, interval=0.5))
        self.threads.add(ManagedThread("worker", self._worker_step, interval=0.3))

    # --- шаги дочерних потоков (наполняются по мере готовности модулей) ---
    def _net_step(self):
        pass  # подключение к серверу добавится в модуле сети

    def _monitor_step(self):
        pass  # сбор окон/состояния для информера

    def _hook_step(self):
        pass  # чтение событий хука

    def _worker_step(self):
        try:
            job = self.task_queue.get_nowait()
        except queue.Empty:
            return
        try:
            job()
        finally:
            self.task_queue.task_done()

    # --- обработка входящей команды ---
    def handle(self, msg: dict) -> dict:
        cmd = msg.get("cmd")
        fn = self.dispatch.get(cmd)
        if not fn:
            return {"ok": False, "error": f"Неизвестная команда: {cmd}"}
        try:
            return fn(msg)
        except KeyError as exc:
            return {"ok": False, "error": f"Не хватает параметра: {exc}"}
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": str(exc)}

    def run(self):
        self.threads.start_all()
        print(f"[agent] запущен, дочерних потоков: 4; сервер {self.host}:{self.port}")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("[agent] остановлен")


def main():
    host = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_HOST
    port = int(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_PORT
    Agent(host, port).run()


if __name__ == "__main__":
    main()
