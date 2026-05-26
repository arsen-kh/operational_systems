"""Главное окно Панели администратора.

Собирает вкладки модулей. Каждая вкладка — отдельный класс в server/ui/tab_*.py.
По мере готовности лабораторных работ заглушки заменяются рабочими модулями.
"""
from PyQt5.QtWidgets import QMainWindow, QTabWidget

from server.ui.tab_console import ConsoleTab
from server.ui.tab_files import FilesTab
from server.ui.tab_registry import RegistryTab
from server.ui.tab_windows import WindowsTab
from server.ui.tab_threads import ThreadsTab
from server.ui.tab_dll import DllTab
from server.ui.tab_hooks import HooksTab
from server.ui.tab_chat import ChatTab


class MainWindow(QMainWindow):
    def __init__(self, server=None):
        super().__init__()
        self.server = server
        self.setWindowTitle("SysAdmin Panel — Пульт администратора")
        self.resize(1000, 640)

        self.tabs = QTabWidget()
        self.tabs.addTab(ConsoleTab(server), "Консоль")
        self.tabs.addTab(FilesTab(server), "Файлы и диски")
        self.tabs.addTab(RegistryTab(server), "Реестр")
        self.tabs.addTab(WindowsTab(server), "Окна")
        self.tabs.addTab(ThreadsTab(server), "Потоки")
        self.tabs.addTab(DllTab(server), "Плагины")
        self.tabs.addTab(HooksTab(server), "Мониторинг")
        self.tabs.addTab(ChatTab(server), "Чат")
        self.setCentralWidget(self.tabs)

        self._win_count = 0
        self.statusBar().showMessage(f"Сервер слушает порт {getattr(server, 'port', '—')}. "
                                     f"Агенты не подключены.")
        if server is not None:
            server.clientConnected.connect(self._on_connected)
            server.clientDisconnected.connect(self._on_disconnected)
            server.informerReceived.connect(self._on_informer)

    def _update_status(self):
        n = len(self.server.clients()) if self.server else 0
        active = self.server.active.label() if (self.server and self.server.active) else "—"
        self.statusBar().showMessage(
            f"Агентов: {n} | активный: {active} | окон у агента: {self._win_count}")

    def _on_connected(self, conn):
        self._update_status()

    def _on_disconnected(self, conn):
        self._update_status()

    def _on_informer(self, data):
        self._win_count = data.get("windows", self._win_count)
        self._update_status()
