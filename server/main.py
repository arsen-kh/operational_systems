"""Точка входа Панели администратора (Server).

Запуск:  python server/main.py
"""
import sys
import os

# чтобы работали импорты вида `from common...` и `from server...`
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5.QtWidgets import QApplication

from server.ui.main_window import MainWindow
from server.ui.style import QSS
from server.server_core import ServerCore, DEFAULT_PORT


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("SysAdmin Panel")
    app.setStyleSheet(QSS)

    server = ServerCore(DEFAULT_PORT)
    server.start()

    window = MainWindow(server)
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
