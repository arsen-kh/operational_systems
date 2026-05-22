"""Вкладка «Диспетчер окон».

Список открытых окон целевого ПК и операции над выбранным окном: переместить/изменить
размер, свернуть, развернуть, восстановить, переименовать заголовок.
"""
from PyQt5.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem, QPushButton, QLabel,
    QSpinBox, QLineEdit, QGroupBox, QMessageBox
)
from PyQt5.QtCore import Qt

from server.ui.base_tab import BaseTab

HWND_ROLE = Qt.UserRole


class WindowsTab(BaseTab):
    def build(self):
        root = QHBoxLayout(self)

        left = QVBoxLayout()
        self.refresh_btn = QPushButton("Обновить список окон")
        self.refresh_btn.clicked.connect(self.on_refresh)
        left.addWidget(self.refresh_btn)
        self.win_list = QListWidget()
        left.addWidget(self.win_list, 1)
        root.addLayout(left, 1)

        right = QVBoxLayout()

        pos_box = QGroupBox("Положение и размер")
        pos = QHBoxLayout(pos_box)
        self.x = QSpinBox(); self.y = QSpinBox(); self.w = QSpinBox(); self.h = QSpinBox()
        for sp, val, label in ((self.x, 100, "X"), (self.y, 100, "Y"),
                               (self.w, 800, "Ш"), (self.h, 600, "В")):
            sp.setRange(0, 5000); sp.setValue(val)
            pos.addWidget(QLabel(label)); pos.addWidget(sp)
        self.move_btn = QPushButton("Применить")
        self.move_btn.clicked.connect(self.on_move)
        pos.addWidget(self.move_btn)
        right.addWidget(pos_box)

        state_box = QGroupBox("Состояние")
        sbox = QHBoxLayout(state_box)
        for text, mode in (("Свернуть", "minimize"), ("Развернуть", "maximize"),
                           ("Восстановить", "restore")):
            btn = QPushButton(text)
            btn.clicked.connect(lambda _=False, m=mode: self.on_show(m))
            sbox.addWidget(btn)
        right.addWidget(state_box)

        rename_box = QGroupBox("Заголовок")
        rbox = QHBoxLayout(rename_box)
        self.title_edit = QLineEdit()
        self.rename_btn = QPushButton("Переименовать")
        self.rename_btn.clicked.connect(self.on_rename)
        rbox.addWidget(self.title_edit); rbox.addWidget(self.rename_btn)
        right.addWidget(rename_box)

        virus_box = QGroupBox("Шутка администратора: «Вирус»")
        vbox = QHBoxLayout(virus_box)
        self.virus_on = QPushButton("Запустить «убегающее» окно")
        self.virus_off = QPushButton("Остановить")
        self.virus_on.clicked.connect(lambda: self._virus(True))
        self.virus_off.clicked.connect(lambda: self._virus(False))
        vbox.addWidget(self.virus_on); vbox.addWidget(self.virus_off)
        right.addWidget(virus_box)

        right.addStretch(1)
        root.addLayout(right, 1)

    def current_hwnd(self):
        item = self.win_list.currentItem()
        if not item:
            QMessageBox.information(self, "Окна", "Сначала выберите окно из списка.")
            return None
        return item.data(HWND_ROLE)

    def on_refresh(self):
        resp = self.request("win.list")
        if resp is None or not resp.get("ok"):
            return
        self.win_list.clear()
        for w in resp.get("windows", []):
            item = QListWidgetItem(f"{w['title']}  [hwnd={w['hwnd']}]")
            item.setData(HWND_ROLE, w["hwnd"])
            self.win_list.addItem(item)

    def on_move(self):
        hwnd = self.current_hwnd()
        if hwnd is None:
            return
        self.request("win.setpos", hwnd=hwnd, x=self.x.value(), y=self.y.value(),
                     w=self.w.value(), h=self.h.value())

    def on_show(self, mode):
        hwnd = self.current_hwnd()
        if hwnd is None:
            return
        self.request("win.show", hwnd=hwnd, mode=mode)

    def on_rename(self):
        hwnd = self.current_hwnd()
        if hwnd is None:
            return
        title = self.title_edit.text()
        self.request("win.rename", hwnd=hwnd, title=title)
        self.on_refresh()

    def _virus(self, on):
        hwnd = self.current_hwnd()
        if hwnd is None:
            return
        self.request("win.virus_start" if on else "win.virus_stop", hwnd=hwnd)
