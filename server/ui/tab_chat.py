"""Вкладка «Чат с пользователем».

Слева — список подключённых агентов: можно выбрать активного или разорвать
соединение. Справа — переписка администратора с пользователем целевого ПК.
"""
from PyQt5.QtWidgets import (
    QHBoxLayout, QVBoxLayout, QListWidget, QListWidgetItem, QPushButton, QLabel,
    QPlainTextEdit, QLineEdit, QGroupBox
)
from PyQt5.QtCore import Qt

from server.ui.base_tab import BaseTab

CONN_ROLE = Qt.UserRole


class ChatTab(BaseTab):
    def build(self):
        root = QHBoxLayout(self)

        # --- список агентов ---
        left = QVBoxLayout()
        clients_box = QGroupBox("Подключённые агенты")
        cbox = QVBoxLayout(clients_box)
        self.client_list = QListWidget()
        self.client_list.itemClicked.connect(self.on_select_client)
        cbox.addWidget(self.client_list)
        self.disconnect_btn = QPushButton("Разорвать соединение")
        self.disconnect_btn.clicked.connect(self.on_disconnect)
        cbox.addWidget(self.disconnect_btn)
        left.addWidget(clients_box)
        root.addLayout(left, 1)

        # --- переписка ---
        right = QVBoxLayout()
        self.history = QPlainTextEdit()
        self.history.setReadOnly(True)
        right.addWidget(self.history, 1)
        row = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText("Сообщение пользователю…")
        self.input.returnPressed.connect(self.on_send)
        self.send_btn = QPushButton("Отправить")
        self.send_btn.clicked.connect(self.on_send)
        row.addWidget(self.input, 1)
        row.addWidget(self.send_btn)
        right.addLayout(row)
        root.addLayout(right, 2)

        if self.server is not None:
            self.server.chatReceived.connect(self.on_incoming)
            self.server.clientConnected.connect(lambda c: self.refresh_clients())
            self.server.clientDisconnected.connect(lambda c: self.refresh_clients())
            self.refresh_clients()

    def refresh_clients(self):
        self.client_list.clear()
        if self.server is None:
            return
        for conn in self.server.clients():
            item = QListWidgetItem(conn.label())
            item.setData(CONN_ROLE, conn)
            if conn is self.server.active:
                item.setText("● " + conn.label())
            self.client_list.addItem(item)

    def on_select_client(self, item):
        conn = item.data(CONN_ROLE)
        if conn and self.server:
            self.server.set_active(conn)
            self.refresh_clients()

    def on_disconnect(self):
        item = self.client_list.currentItem()
        if item and self.server:
            self.server.disconnect_client(item.data(CONN_ROLE))

    def on_send(self):
        text = self.input.text().strip()
        if not text or self.server is None:
            return
        self.server.send_chat(text)
        self.history.appendPlainText(f"Админ: {text}")
        self.input.clear()

    def on_incoming(self, line):
        self.history.appendPlainText(line)
