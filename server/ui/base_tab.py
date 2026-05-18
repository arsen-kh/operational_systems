"""Базовый класс вкладки модуля.

Каждая вкладка получает ссылку на сетевое ядро сервера (`server`), через которое
отправляет команды активному клиенту-агенту. На раннем этапе server может быть None.
"""
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel


class BaseTab(QWidget):
    #: подпись, показываемая, пока модуль не реализован
    placeholder_text = "Модуль в разработке"

    def __init__(self, server=None, parent=None):
        super().__init__(parent)
        self.server = server
        self.build()

    def build(self):
        """Переопределяется в наследниках. По умолчанию — заглушка."""
        layout = QVBoxLayout(self)
        label = QLabel(self.placeholder_text)
        label.setStyleSheet("color: #888; font-size: 14px;")
        layout.addWidget(label)
        layout.addStretch(1)
