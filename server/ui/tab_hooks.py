"""Вкладка «Мониторинг активности» (глобальная ловушка клавиатуры).

Сервер командует агенту поставить хук; агент подгружает hook.dll, ловит нажатия и
возвращает статистику. Здесь — счётчик нажатий и код последней клавиши, опрашиваемые
по таймеру.
"""
from PyQt5.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QLineEdit
)
from PyQt5.QtCore import QTimer

from server.ui.base_tab import BaseTab


class HooksTab(BaseTab):
    def build(self):
        root = QVBoxLayout(self)

        path_row = QHBoxLayout()
        path_row.addWidget(QLabel("Путь к hook.dll:"))
        self.path_edit = QLineEdit(r"native\hook_dll\hook.dll")
        path_row.addWidget(self.path_edit, 1)
        root.addLayout(path_row)

        btns = QHBoxLayout()
        self.start_btn = QPushButton("Начать перехват")
        self.stop_btn = QPushButton("Остановить и выгрузить")
        self.start_btn.clicked.connect(self.on_start)
        self.stop_btn.clicked.connect(self.on_stop)
        btns.addWidget(self.start_btn)
        btns.addWidget(self.stop_btn)
        root.addLayout(btns)

        self.count_label = QLabel("Нажатий перехвачено: —")
        self.count_label.setStyleSheet("font-size: 16px;")
        self.last_label = QLabel("Последняя клавиша (VK): —")
        root.addWidget(self.count_label)
        root.addWidget(self.last_label)
        root.addStretch(1)

        # таймер опроса статистики (работает, только пока перехват активен)
        self.timer = QTimer(self)
        self.timer.setInterval(800)
        self.timer.timeout.connect(self.poll)

    def on_start(self):
        resp = self.request("hook.start", path=self.path_edit.text())
        if resp and resp.get("ok"):
            self.timer.start()

    def on_stop(self):
        self.timer.stop()
        self.request("hook.stop")
        self.count_label.setText("Нажатий перехвачено: —")
        self.last_label.setText("Последняя клавиша (VK): —")

    def poll(self):
        resp = self.request("hook.stats")
        if resp is None:
            self.timer.stop()
            return
        if resp.get("ok") and resp.get("active"):
            self.count_label.setText(f"Нажатий перехвачено: {resp.get('count')}")
            self.last_label.setText(f"Последняя клавиша (VK): {resp.get('last_key')}")
