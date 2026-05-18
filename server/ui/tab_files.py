"""Вкладка «Файлы и диски».

Пока — копирование файлов и папок на целевом ПК: администратор задаёт путь-источник
и путь-приёмник, агент выполняет копирование и возвращает результат.
"""
from PyQt5.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QPlainTextEdit, QGroupBox
)

from server.ui.base_tab import BaseTab


class FilesTab(BaseTab):
    def build(self):
        root = QVBoxLayout(self)

        copy_box = QGroupBox("Копирование файлов и папок")
        box = QVBoxLayout(copy_box)

        row_src = QHBoxLayout()
        row_src.addWidget(QLabel("Источник:"))
        self.src_edit = QLineEdit()
        self.src_edit.setPlaceholderText(r"например, C:\Users\user\Documents\report.docx")
        row_src.addWidget(self.src_edit)
        box.addLayout(row_src)

        row_dst = QHBoxLayout()
        row_dst.addWidget(QLabel("Приёмник:"))
        self.dst_edit = QLineEdit()
        self.dst_edit.setPlaceholderText(r"например, D:\backup")
        row_dst.addWidget(self.dst_edit)
        box.addLayout(row_dst)

        self.copy_btn = QPushButton("Копировать")
        self.copy_btn.clicked.connect(self.on_copy)
        box.addWidget(self.copy_btn)

        root.addWidget(copy_box)

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        root.addWidget(self.log, 1)

    def on_copy(self):
        src = self.src_edit.text().strip()
        dst = self.dst_edit.text().strip()
        if not src or not dst:
            self.log.appendPlainText("! Укажите источник и приёмник.")
            return
        resp = self.request("files.copy", src=src, dst=dst)
        if resp is None:
            return
        if resp.get("ok"):
            self.log.appendPlainText(f"OK: скопировано в {resp.get('target')}")
        else:
            self.log.appendPlainText(f"Ошибка: {resp.get('error')}")
