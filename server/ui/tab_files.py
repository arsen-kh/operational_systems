"""Вкладка «Файлы и диски».

Пока — копирование файлов и папок на целевом ПК: администратор задаёт путь-источник
и путь-приёмник, агент выполняет копирование и возвращает результат.
"""
from PyQt5.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QPlainTextEdit, QGroupBox,
    QTableWidget, QTableWidgetItem, QHeaderView
)

from server.ui.base_tab import BaseTab


def _fmt_size(num_bytes: int) -> str:
    """Перевести байты в удобные единицы (КБ/МБ/ГБ)."""
    size = float(num_bytes)
    for unit in ("Б", "КБ", "МБ", "ГБ", "ТБ"):
        if size < 1024 or unit == "ТБ":
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} ТБ"


class FilesTab(BaseTab):
    def build(self):
        root = QVBoxLayout(self)

        drives_box = QGroupBox("Логические диски целевого ПК")
        dbox = QVBoxLayout(drives_box)
        self.refresh_btn = QPushButton("Обновить список дисков")
        self.refresh_btn.clicked.connect(self.on_refresh_drives)
        dbox.addWidget(self.refresh_btn)
        self.drives_table = QTableWidget(0, 4)
        self.drives_table.setHorizontalHeaderLabels(["Диск", "Тип", "Объём", "Свободно"])
        self.drives_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        dbox.addWidget(self.drives_table)
        root.addWidget(drives_box)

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

    def on_refresh_drives(self):
        resp = self.request("files.drives")
        if resp is None:
            return
        if not resp.get("ok"):
            self.log.appendPlainText(f"Ошибка дисков: {resp.get('error')}")
            return
        drives = resp.get("drives", [])
        self.drives_table.setRowCount(len(drives))
        for r, d in enumerate(drives):
            self.drives_table.setItem(r, 0, QTableWidgetItem(d["letter"]))
            self.drives_table.setItem(r, 1, QTableWidgetItem(d["type"]))
            self.drives_table.setItem(r, 2, QTableWidgetItem(_fmt_size(d["total"])))
            self.drives_table.setItem(r, 3, QTableWidgetItem(_fmt_size(d["free"])))
