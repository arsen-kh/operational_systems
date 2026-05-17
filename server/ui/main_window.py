"""Главное окно Панели администратора.

На этом этапе — каркас: вкладки модулей пока заглушки, наполнение появится
по мере готовности соответствующих лабораторных работ.
"""
from PyQt5.QtWidgets import (
    QMainWindow, QTabWidget, QWidget, QVBoxLayout, QLabel
)


# названия будущих модулей системы администрирования
MODULES = [
    "Консоль",
    "Файлы и диски",
    "Реестр",
    "Окна",
    "Потоки",
    "Плагины (DLL)",
    "Мониторинг (хуки)",
    "Чат",
]


def _placeholder(name: str) -> QWidget:
    """Временная вкладка-заглушка для модуля, который ещё не реализован."""
    w = QWidget()
    layout = QVBoxLayout(w)
    label = QLabel(f"Модуль «{name}» — в разработке")
    label.setStyleSheet("color: #888; font-size: 14px;")
    layout.addWidget(label)
    layout.addStretch(1)
    return w


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SysAdmin Panel — Пульт администратора")
        self.resize(900, 600)

        self.tabs = QTabWidget()
        for name in MODULES:
            self.tabs.addTab(_placeholder(name), name)
        self.setCentralWidget(self.tabs)

        self.statusBar().showMessage("Готово. Клиенты не подключены.")
