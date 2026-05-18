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

        self.statusBar().showMessage("Готово. Клиенты не подключены.")
