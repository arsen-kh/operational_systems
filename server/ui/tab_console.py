"""Вкладка «Удалённая консоль».

Администратор вводит команду/утилиту (например `ipconfig` или `ping ya.ru`), агент
запускает её на целевом ПК, перехватывает вывод и возвращает текст сюда.
"""
from PyQt5.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton, QPlainTextEdit, QLabel, QGroupBox
)

from server.ui.base_tab import BaseTab


class ConsoleTab(BaseTab):
    def build(self):
        root = QVBoxLayout(self)

        row = QHBoxLayout()
        row.addWidget(QLabel("Команда:"))
        self.cmd_edit = QLineEdit()
        self.cmd_edit.setPlaceholderText("ipconfig  /  ping ya.ru  /  tasklist …")
        self.cmd_edit.returnPressed.connect(self.on_run)
        row.addWidget(self.cmd_edit, 1)
        self.run_btn = QPushButton("Выполнить")
        self.run_btn.clicked.connect(self.on_run)
        row.addWidget(self.run_btn)
        root.addLayout(row)

        shell_box = QGroupBox("ShellExecute — открыть файл / папку / ссылку")
        sbox = QHBoxLayout(shell_box)
        self.shell_edit = QLineEdit()
        self.shell_edit.setPlaceholderText(r"https://ya.ru  /  C:\Windows  /  C:\doc.pdf")
        self.shell_btn = QPushButton("Открыть")
        self.shell_btn.clicked.connect(self.on_shell)
        sbox.addWidget(self.shell_edit, 1)
        sbox.addWidget(self.shell_btn)
        root.addWidget(shell_box)

        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        root.addWidget(self.output, 1)

    def on_shell(self):
        target = self.shell_edit.text().strip()
        if not target:
            return
        resp = self.request("proc.shell", target=target)
        if resp is None:
            return
        if resp.get("ok"):
            self.output.appendPlainText(f"ShellExecute: открыто «{target}»")
        else:
            self.output.appendPlainText(f"ShellExecute ошибка: {resp.get('error')}")

    def on_run(self):
        command = self.cmd_edit.text().strip()
        if not command:
            return
        resp = self.request("proc.run", command=command)
        if resp is None:
            return
        self.output.appendPlainText(f"> {command}")
        if resp.get("ok"):
            self.output.appendPlainText(resp.get("output", ""))
            self.output.appendPlainText(f"[код возврата: {resp.get('code')}]\n")
        else:
            self.output.appendPlainText(f"Ошибка: {resp.get('error')}\n")
