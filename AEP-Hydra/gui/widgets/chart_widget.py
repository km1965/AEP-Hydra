"""
AEP-Hydra — Widget matplotlib intégré à PyQt6
"""

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton
from PyQt6.QtCore import Qt


class ChartWidget(QWidget):
    """Widget matplotlib intégré dans PyQt6"""

    def __init__(self, parent=None, title="", xlabel="", ylabel=""):
        super().__init__(parent)
        self._setup_ui(title, xlabel, ylabel)

    def _setup_ui(self, title, xlabel, ylabel):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.figure = Figure(figsize=(8, 5), dpi=100)
        self.figure.set_facecolor('#f0f0f0')
        self.canvas = FigureCanvas(self.figure)
        self.ax = self.figure.add_subplot(111)
        self.ax.set_title(title, fontsize=12, fontweight='bold')
        self.ax.set_xlabel(xlabel)
        self.ax.set_ylabel(ylabel)
        self.ax.grid(True, alpha=0.3)
        self.figure.tight_layout()

        layout.addWidget(self.canvas)

        btn_layout = QHBoxLayout()
        self.btn_save = QPushButton("Sauvegarder")
        self.btn_save.setFixedHeight(28)
        self.btn_save.clicked.connect(self._save_figure)
        btn_layout.addWidget(self.btn_save)
        btn_layout.addStretch()

        layout.addLayout(btn_layout)

    def plot(self, x, y, label="", color="#2196F3", linewidth=2, style="-"):
        self.ax.plot(x, y, label=label, color=color, linewidth=linewidth, linestyle=style)
        self.ax.legend()
        self.canvas.draw()

    def clear(self):
        self.ax.clear()
        self.canvas.draw()

    def set_title(self, title):
        self.ax.set_title(title, fontsize=12, fontweight='bold')
        self.canvas.draw()

    def _save_figure(self):
        from PyQt6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getSaveFileName(
            self, "Sauvegarder le graphique", "",
            "PNG (*.png);;SVG (*.svg);;PDF (*.pdf)"
        )
        if path:
            self.figure.savefig(path, dpi=150, bbox_inches='tight')
