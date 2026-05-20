"""Вкладка «Реестр Windows».

Слева — дерево реестра целевого ПК (ключи выбираются мышью, без ручного ввода пути).
Справа — значения выбранного ключа и операции: создать ключ, записать/удалить значение,
удалить ключ.
"""
from PyQt5.QtWidgets import (
    QHBoxLayout, QVBoxLayout, QTreeWidget, QTreeWidgetItem, QTableWidget, QTableWidgetItem,
    QPushButton, QHeaderView, QInputDialog, QMessageBox, QGroupBox
)
from PyQt5.QtCore import Qt

from server.ui.base_tab import BaseTab

HIVES = [
    "HKEY_CLASSES_ROOT",
    "HKEY_CURRENT_USER",
    "HKEY_LOCAL_MACHINE",
    "HKEY_USERS",
    "HKEY_CURRENT_CONFIG",
]

# роль для хранения полного пути ключа в элементе дерева
PATH_ROLE = Qt.UserRole


class RegistryTab(BaseTab):
    def build(self):
        root = QHBoxLayout(self)

        # --- дерево ключей ---
        left = QVBoxLayout()
        self.tree = QTreeWidget()
        self.tree.setHeaderLabel("Ключи реестра")
        for hive in HIVES:
            item = QTreeWidgetItem([hive])
            item.setData(0, PATH_ROLE, hive)
            item.addChild(QTreeWidgetItem(["…"]))  # «фиктивный» ребёнок для ленивой загрузки
            self.tree.addTopLevelItem(item)
        self.tree.itemExpanded.connect(self.on_expand)
        self.tree.itemClicked.connect(self.on_select)
        left.addWidget(self.tree)
        root.addLayout(left, 1)

        # --- значения и операции ---
        right = QVBoxLayout()

        self.values = QTableWidget(0, 3)
        self.values.setHorizontalHeaderLabels(["Имя", "Тип", "Данные"])
        self.values.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        right.addWidget(self.values, 1)

        ops = QGroupBox("Операции с выбранным ключом")
        obox = QVBoxLayout(ops)
        self.btn_refresh = QPushButton("Обновить")
        self.btn_create = QPushButton("Создать подключ")
        self.btn_set = QPushButton("Записать значение")
        self.btn_del_val = QPushButton("Удалить значение")
        self.btn_del_key = QPushButton("Удалить ключ")
        self.btn_protect = QPushButton("Защитить / снять защиту ключа")
        self.btn_wallpaper = QPushButton("Сменить обои рабочего стола…")
        for b in (self.btn_refresh, self.btn_create, self.btn_set, self.btn_del_val,
                  self.btn_del_key, self.btn_protect, self.btn_wallpaper):
            obox.addWidget(b)
        right.addWidget(ops)
        root.addLayout(right, 1)

        self.btn_refresh.clicked.connect(lambda: self.load_values(self.current_path()))
        self.btn_create.clicked.connect(self.on_create)
        self.btn_set.clicked.connect(self.on_set)
        self.btn_del_val.clicked.connect(self.on_del_value)
        self.btn_del_key.clicked.connect(self.on_del_key)
        self.btn_protect.clicked.connect(self.on_protect)
        self.btn_wallpaper.clicked.connect(self.on_wallpaper)
        # пути, для которых защита включена локально в UI (для переключения)
        self._protected = set()

    # ------- навигация по дереву -------
    def current_path(self):
        item = self.tree.currentItem()
        return item.data(0, PATH_ROLE) if item else None

    def on_expand(self, item):
        # подгружаем подключи только при первом раскрытии (есть фиктивный ребёнок «…»)
        if item.childCount() == 1 and item.child(0).text(0) == "…":
            item.takeChildren()
            path = item.data(0, PATH_ROLE)
            resp = self.request("reg.list", path=path)
            if resp is None:
                return
            if not resp.get("ok"):
                QMessageBox.warning(self, "Реестр", resp.get("error", "Ошибка"))
                return
            for sub in resp.get("subkeys", []):
                child = QTreeWidgetItem([sub])
                child.setData(0, PATH_ROLE, f"{path}\\{sub}")
                child.addChild(QTreeWidgetItem(["…"]))
                item.addChild(child)

    def on_select(self, item):
        self.load_values(item.data(0, PATH_ROLE))

    def load_values(self, path):
        if not path:
            return
        resp = self.request("reg.list", path=path)
        if resp is None or not resp.get("ok"):
            return
        vals = resp.get("values", [])
        self.values.setRowCount(len(vals))
        for r, v in enumerate(vals):
            self.values.setItem(r, 0, QTableWidgetItem(v["name"]))
            self.values.setItem(r, 1, QTableWidgetItem(str(v["type"])))
            self.values.setItem(r, 2, QTableWidgetItem(v["data"]))

    # ------- операции -------
    def on_create(self):
        path = self.current_path()
        if not path:
            return
        name, ok = QInputDialog.getText(self, "Создать подключ", "Имя нового ключа:")
        if ok and name:
            resp = self.request("reg.create", path=path, name=name)
            if resp and resp.get("ok"):
                # сбросить ленивую загрузку, чтобы новый ключ появился
                item = self.tree.currentItem()
                item.takeChildren()
                item.addChild(QTreeWidgetItem(["…"]))
                item.setExpanded(False)
            elif resp:
                QMessageBox.warning(self, "Реестр", resp.get("error", "Ошибка"))

    def on_set(self):
        path = self.current_path()
        if not path:
            return
        name, ok = QInputDialog.getText(self, "Записать значение", "Имя параметра:")
        if not (ok and name):
            return
        data, ok = QInputDialog.getText(self, "Записать значение", f"Данные для «{name}»:")
        if not ok:
            return
        resp = self.request("reg.set", path=path, name=name, data=data)
        if resp and resp.get("ok"):
            self.load_values(path)
        elif resp:
            QMessageBox.warning(self, "Реестр", resp.get("error", "Ошибка"))

    def on_del_value(self):
        path = self.current_path()
        row = self.values.currentRow()
        if not path or row < 0:
            return
        name = self.values.item(row, 0).text()
        if name == "(По умолчанию)":
            name = ""
        resp = self.request("reg.delete_value", path=path, name=name)
        if resp and resp.get("ok"):
            self.load_values(path)
        elif resp:
            QMessageBox.warning(self, "Реестр", resp.get("error", "Ошибка"))

    def on_del_key(self):
        path = self.current_path()
        if not path:
            return
        if QMessageBox.question(self, "Удаление", f"Удалить ключ\n{path}?") != QMessageBox.Yes:
            return
        resp = self.request("reg.delete_key", path=path)
        if resp and resp.get("ok"):
            item = self.tree.currentItem()
            parent = item.parent()
            (parent or self.tree.invisibleRootItem()).removeChild(item)
        elif resp:
            QMessageBox.warning(self, "Реестр", resp.get("error", "Ошибка"))

    def on_protect(self):
        path = self.current_path()
        if not path:
            return
        on = path not in self._protected  # переключаем состояние
        resp = self.request("reg.protect", path=path, on=on)
        if resp and resp.get("ok"):
            if on:
                self._protected.add(path)
            else:
                self._protected.discard(path)
            state = "защищён" if on else "разблокирован"
            QMessageBox.information(self, "Реестр", f"Ключ {state}:\n{path}")
        elif resp:
            QMessageBox.warning(self, "Реестр", resp.get("error", "Ошибка"))

    def on_wallpaper(self):
        image, ok = QInputDialog.getText(
            self, "Смена обоев", r"Путь к картинке на целевом ПК (например C:\img\bg.jpg):")
        if not (ok and image):
            return
        resp = self.request("reg.wallpaper", path=image)
        if resp and resp.get("ok"):
            QMessageBox.information(self, "Реестр", "Обои изменены.")
        elif resp:
            QMessageBox.warning(self, "Реестр", resp.get("error", "Ошибка"))
