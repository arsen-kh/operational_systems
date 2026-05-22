"""Вкладка «Управление потоками агента».

Показывает дочерние потоки агента и позволяет администратору управлять ими:
пуск/пауза/стоп и смена приоритета планировщика (через WinAPI на стороне агента).
"""
from PyQt5.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem, QPushButton,
    QComboBox, QHeaderView, QLabel, QMessageBox
)

from server.ui.base_tab import BaseTab

PRIORITIES = ["idle", "below", "normal", "above", "high", "time_critical"]


class ThreadsTab(BaseTab):
    def build(self):
        root = QVBoxLayout(self)

        self.refresh_btn = QPushButton("Обновить состояние потоков")
        self.refresh_btn.clicked.connect(self.on_refresh)
        root.addWidget(self.refresh_btn)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Поток", "Жив", "Пауза", "Приоритет"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        root.addWidget(self.table, 1)

        ctl = QHBoxLayout()
        self.btn_pause = QPushButton("Пауза")
        self.btn_resume = QPushButton("Возобновить")
        self.btn_stop = QPushButton("Стоп")
        self.btn_pause.clicked.connect(lambda: self.on_control("pause"))
        self.btn_resume.clicked.connect(lambda: self.on_control("resume"))
        self.btn_stop.clicked.connect(lambda: self.on_control("stop"))
        ctl.addWidget(self.btn_pause)
        ctl.addWidget(self.btn_resume)
        ctl.addWidget(self.btn_stop)
        root.addLayout(ctl)

        prio = QHBoxLayout()
        prio.addWidget(QLabel("Приоритет:"))
        self.prio_combo = QComboBox()
        self.prio_combo.addItems(PRIORITIES)
        self.prio_combo.setCurrentText("normal")
        self.btn_prio = QPushButton("Применить приоритет")
        self.btn_prio.clicked.connect(self.on_priority)
        prio.addWidget(self.prio_combo)
        prio.addWidget(self.btn_prio)
        prio.addStretch(1)
        root.addLayout(prio)

    def current_name(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.information(self, "Потоки", "Выберите поток в таблице.")
            return None
        return self.table.item(row, 0).text()

    def on_refresh(self):
        resp = self.request("threads.list")
        if resp is None or not resp.get("ok"):
            return
        threads = resp.get("threads", [])
        self.table.setRowCount(len(threads))
        for r, t in enumerate(threads):
            self.table.setItem(r, 0, QTableWidgetItem(t["name"]))
            self.table.setItem(r, 1, QTableWidgetItem("да" if t["alive"] else "нет"))
            self.table.setItem(r, 2, QTableWidgetItem("да" if t["paused"] else "нет"))
            self.table.setItem(r, 3, QTableWidgetItem(t["priority"]))

    def on_control(self, action):
        name = self.current_name()
        if not name:
            return
        self.request("threads.control", name=name, action=action)
        self.on_refresh()

    def on_priority(self):
        name = self.current_name()
        if not name:
            return
        self.request("threads.priority", name=name, level=self.prio_combo.currentText())
        self.on_refresh()
