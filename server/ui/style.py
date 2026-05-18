"""Единый тёмный стиль (QSS) для Панели администратора."""

QSS = """
QMainWindow, QWidget { background: #1e1f29; color: #e6e6e6; font-size: 13px; }
QTabWidget::pane { border: 1px solid #33344a; }
QTabBar::tab {
    background: #2a2b38; color: #c8c8d4; padding: 8px 14px; border: 1px solid #33344a;
}
QTabBar::tab:selected { background: #3b3d52; color: #ffffff; }
QPushButton {
    background: #4757d6; color: white; border: none; padding: 6px 12px; border-radius: 4px;
}
QPushButton:hover { background: #5666e6; }
QPushButton:disabled { background: #3a3a48; color: #888; }
QLineEdit, QTextEdit, QPlainTextEdit, QListWidget, QTreeWidget, QComboBox {
    background: #15161e; color: #e6e6e6; border: 1px solid #33344a; border-radius: 4px;
    selection-background-color: #4757d6;
}
QLabel { color: #c8c8d4; }
QStatusBar { background: #15161e; color: #9aa; }
"""
