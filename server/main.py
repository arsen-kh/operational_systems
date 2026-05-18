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


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("SysAdmin Panel")
    app.setStyleSheet(QSS)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
