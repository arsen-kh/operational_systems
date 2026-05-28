"""Вкладка «Удалённая консоль».

Администратор вводит команду/утилиту (например `ipconfig` или `ping ya.ru`), агент
запускает её на целевом ПК, перехватывает вывод и возвращает текст сюда.

Также содержит секцию управления процессами (proc.list / proc.kill).
"""
from PyQt5.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton, QPlainTextEdit,
    QLabel, QGroupBox, QTableWidget, QTableWidgetItem, QHeaderView, QSplitter
)
from PyQt5.QtCore import Qt

from server.ui.base_tab import BaseTab


class ConsoleTab(BaseTab):
    def build(self):
        root = QVBoxLayout(self)

        # --- Запуск команды ---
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

        # --- ShellExecute ---
        shell_box = QGroupBox("ShellExecute — открыть файл / папку / ссылку")
        sbox = QHBoxLayout(shell_box)
        self.shell_edit = QLineEdit()
        self.shell_edit.setPlaceholderText(r"https://ya.ru  /  C:\Windows  /  C:\doc.pdf")
        self.shell_btn = QPushButton("Открыть")
        self.shell_btn.clicked.connect(self.on_shell)
        sbox.addWidget(self.shell_edit, 1)
        sbox.addWidget(self.shell_btn)
        root.addWidget(shell_box)

        # --- Сплиттер: вывод (верх) | процессы (низ) ---
        splitter = QSplitter(Qt.Vertical)

        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        splitter.addWidget(self.output)

        # --- Секция: список процессов ---
        proc_box = QGroupBox("Процессы (proc.list / proc.kill)")
        proc_layout = QVBoxLayout(proc_box)

        proc_ctrl = QHBoxLayout()
        self.proc_refresh_btn = QPushButton("🔄 Обновить список")
        self.proc_refresh_btn.clicked.connect(self.on_proc_list)
        proc_ctrl.addWidget(self.proc_refresh_btn)
        proc_ctrl.addStretch()
        proc_ctrl.addWidget(QLabel("PID:"))
        self.proc_pid_edit = QLineEdit()
        self.proc_pid_edit.setPlaceholderText("введите PID")
        self.proc_pid_edit.setFixedWidth(100)
        proc_ctrl.addWidget(self.proc_pid_edit)
        self.proc_kill_btn = QPushButton("☠ Завершить")
        self.proc_kill_btn.clicked.connect(self.on_proc_kill)
        proc_ctrl.addWidget(self.proc_kill_btn)
        proc_layout.addLayout(proc_ctrl)

        self.proc_table = QTableWidget(0, 3)
        self.proc_table.setHorizontalHeaderLabels(["PID", "Имя процесса", "Память (МБ)"])
        self.proc_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.proc_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.proc_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.proc_table.clicked.connect(self._on_table_click)
        proc_layout.addWidget(self.proc_table)

        splitter.addWidget(proc_box)
        splitter.setSizes([300, 200])
        root.addWidget(splitter, 1)

    # --- Обработчики ---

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

    def on_proc_list(self):
        """Запросить список процессов у агента и отобразить в таблице."""
        resp = self.request("proc.list")
        if resp is None:
            return
        if not resp.get("ok"):
            self.output.appendPlainText(f"proc.list ошибка: {resp.get('error')}")
            return
        procs = resp.get("processes", [])
        self.proc_table.setRowCount(0)
        for p in procs:
            row = self.proc_table.rowCount()
            self.proc_table.insertRow(row)
            self.proc_table.setItem(row, 0, QTableWidgetItem(str(p.get("pid", ""))))
            self.proc_table.setItem(row, 1, QTableWidgetItem(p.get("name", "")))
            mem_mb = p.get("memory", 0) / (1024 * 1024)
            self.proc_table.setItem(row, 2, QTableWidgetItem(f"{mem_mb:.1f}"))
        self.output.appendPlainText(f"[proc.list] найдено процессов: {len(procs)}")

    def on_proc_kill(self):
        """Завершить процесс по PID."""
        pid_text = self.proc_pid_edit.text().strip()
        if not pid_text:
            return
        try:
            pid = int(pid_text)
        except ValueError:
            self.output.appendPlainText("proc.kill: введите корректный PID")
            return
        resp = self.request("proc.kill", pid=pid)
        if resp is None:
            return
        if resp.get("ok"):
            self.output.appendPlainText(f"[proc.kill] процесс {pid} завершён")
            self.on_proc_list()  # обновляем список
        else:
            self.output.appendPlainText(f"[proc.kill] ошибка: {resp.get('error')}")

    def _on_table_click(self, index):
        """Клик по строке — вставить PID в поле."""
        pid_item = self.proc_table.item(index.row(), 0)
        if pid_item:
            self.proc_pid_edit.setText(pid_item.text())
