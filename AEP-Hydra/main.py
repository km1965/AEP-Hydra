"""
AEP-Hydra — Point d'entrée principal
Lancement de l'interface PyQt6
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFont
from PyQt6.QtCore import Qt

from gui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("AEP-Hydra")
    app.setApplicationVersion("1.0")

    font = QFont("Segoe UI", 10)
    app.setFont(font)

    app.setStyleSheet("""
        QMainWindow {
            background-color: #f5f5f5;
        }
        QGroupBox {
            font-weight: bold;
            border: 2px solid #cccccc;
            border-radius: 5px;
            margin-top: 10px;
            padding-top: 15px;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px;
        }
        QTableWidget {
            gridline-color: #e0e0e0;
            selection-background-color: #bbdefb;
        }
        QTableWidget::item {
            padding: 4px;
        }
        QHeaderView::section {
            background-color: #e0e0e0;
            padding: 4px;
            border: 1px solid #cccccc;
            font-weight: bold;
        }
        QTabWidget::pane {
            border: 1px solid #cccccc;
            border-radius: 3px;
        }
        QTabBar::tab {
            background-color: #e0e0e0;
            padding: 8px 16px;
            margin-right: 2px;
            border-top-left-radius: 4px;
            border-top-right-radius: 4px;
        }
        QTabBar::tab:selected {
            background-color: #ffffff;
            font-weight: bold;
        }
        QPushButton {
            padding: 6px 12px;
            border-radius: 3px;
            border: 1px solid #cccccc;
            background-color: #ffffff;
        }
        QPushButton:hover {
            background-color: #e3f2fd;
        }
        QDoubleSpinBox, QComboBox, QSpinBox {
            padding: 4px;
            border: 1px solid #cccccc;
            border-radius: 3px;
            background-color: white;
        }
    """)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
