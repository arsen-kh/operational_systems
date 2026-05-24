"""Вкладка «Плагины (DLL)».

Подключение внешней DLL и вызов её функций на стороне агента через
LoadLibrary/GetProcAddress. Для вычислительного плагина — выбор функции и аргументов.
"""
from PyQt5.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton, QComboBox, QLabel,
    QPlainTextEdit, QGroupBox, QDoubleSpinBox
)

from server.ui.base_tab import BaseTab

# функция -> сколько аргументов ей нужно
FUNCS = {"add": 2, "mul": 2, "factorial": 1, "circle_area": 1}


class DllTab(BaseTab):
    def build(self):
        root = QVBoxLayout(self)

        path_row = QHBoxLayout()
        path_row.addWidget(QLabel("Путь к DLL:"))
        self.path_edit = QLineEdit(r"native\compute_dll\compute.dll")
        path_row.addWidget(self.path_edit, 1)
        self.load_btn = QPushButton("Загрузить")
        self.unload_btn = QPushButton("Выгрузить")
        self.load_btn.clicked.connect(self.on_load)
        self.unload_btn.clicked.connect(self.on_unload)
        path_row.addWidget(self.load_btn)
        path_row.addWidget(self.unload_btn)
        root.addLayout(path_row)

        calc = QGroupBox("Вычислительный плагин")
        cbox = QHBoxLayout(calc)
        cbox.addWidget(QLabel("Функция:"))
        self.func_combo = QComboBox()
        self.func_combo.addItems(FUNCS.keys())
        cbox.addWidget(self.func_combo)
        self.arg1 = QDoubleSpinBox(); self.arg1.setRange(-1e9, 1e9)
        self.arg2 = QDoubleSpinBox(); self.arg2.setRange(-1e9, 1e9)
        cbox.addWidget(QLabel("арг1")); cbox.addWidget(self.arg1)
        cbox.addWidget(QLabel("арг2")); cbox.addWidget(self.arg2)
        self.call_btn = QPushButton("Вызвать")
        self.call_btn.clicked.connect(self.on_call)
        cbox.addWidget(self.call_btn)
        root.addWidget(calc)

        form_box = QGroupBox("DLL с графической формой")
        fbox = QHBoxLayout(form_box)
        self.form_path = QLineEdit(r"native\filecopy_dll\filecopy.dll")
        self.form_btn = QPushButton("Открыть форму копирования файлов")
        self.form_btn.clicked.connect(self.on_form)
        fbox.addWidget(self.form_path, 1)
        fbox.addWidget(self.form_btn)
        root.addWidget(form_box)

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        root.addWidget(self.log, 1)

    def on_form(self):
        resp = self.request("dll.form", path=self.form_path.text())
        if resp:
            self.log.appendPlainText("Форма открыта на целевом ПК" if resp.get("ok")
                                     else f"Ошибка: {resp.get('error')}")

    def on_load(self):
        resp = self.request("dll.load", path=self.path_edit.text())
        if resp:
            self.log.appendPlainText("DLL загружена" if resp.get("ok")
                                     else f"Ошибка: {resp.get('error')}")

    def on_unload(self):
        resp = self.request("dll.unload", path=self.path_edit.text())
        if resp:
            self.log.appendPlainText("DLL выгружена" if resp.get("ok")
                                     else f"Ошибка: {resp.get('error')}")

    def on_call(self):
        func = self.func_combo.currentText()
        n = FUNCS[func]
        args = [self.arg1.value()] if n == 1 else [self.arg1.value(), self.arg2.value()]
        # целочисленные функции получают int, circle_area — float
        if func != "circle_area":
            args = [int(a) for a in args]
        resp = self.request("dll.compute", path=self.path_edit.text(), func=func, args=args)
        if resp is None:
            return
        if resp.get("ok"):
            self.log.appendPlainText(f"{func}({', '.join(map(str, args))}) = {resp.get('result')}")
        else:
            self.log.appendPlainText(f"Ошибка: {resp.get('error')}")
