"""
AEP-Hydra — Point d'entrée principal
Lancement de l'interface PyQt6
"""

import sys
import os
import logging

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFont
from PyQt6.QtCore import Qt

from gui.main_window import MainWindow


def main():
    # === Configuration du logging ===
    log_file = os.path.join(os.path.expanduser("~"), "aep_hydra.log")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)-7s] %(message)s",
        handlers=[
            logging.FileHandler(log_file, mode='a', encoding='utf-8'),
            logging.StreamHandler()  # Affiche aussi dans la console
        ]
    )
    logging.info("Démarrage de l'application AEP-Hydra")

    app = QApplication(sys.argv)
    app.setApplicationName("AEP-Hydra")
    app.setApplicationVersion("1.0")

    font = QFont("Segoe UI", 10)
    app.setFont(font)

    app.setStyleSheet("""
        QMainWindow {
            background-color: #f5f5f5;
            color: #333333;
        }
        QLabel {
            color: #333333;
        }
        QGroupBox {
            font-weight: bold;
            border: 2px solid #cccccc;
            border-radius: 5px;
            margin-top: 10px;
            padding-top: 15px;
            color: #333333;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px;
            color: #333333;
        }
        QTableWidget {
            gridline-color: #e0e0e0;
            selection-background-color: #bbdefb;
            background-color: #ffffff;
            color: #333333;
        }
        QTableWidget::item {
            padding: 4px;
            color: #333333;
        }
        QHeaderView::section {
            background-color: #e0e0e0;
            padding: 4px;
            border: 1px solid #cccccc;
            font-weight: bold;
            color: #333333;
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
            color: #333333;
        }
        QTabBar::tab:selected {
            background-color: #ffffff;
            font-weight: bold;
            color: #1976d2;
        }
        QPushButton {
            padding: 6px 12px;
            border-radius: 3px;
            border: 1px solid #cccccc;
            background-color: #ffffff;
            color: #333333;
        }
        QPushButton:hover {
            background-color: #e3f2fd;
        }
        QDoubleSpinBox, QComboBox, QSpinBox, QLineEdit {
            padding: 2px 5px;
            border: 1px solid #cccccc;
            border-radius: 3px;
            background-color: #ffffff;
            color: #333333;
            min-height: 24px;
        }
    """)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
