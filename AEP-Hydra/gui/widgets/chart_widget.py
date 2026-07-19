"""
AEP-Hydra — Widget matplotlib intégré à PyQt6
Impression, zoom, copier, sauvegarde
"""

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
import io
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QFileDialog, QMenu
)
from PyQt6.QtCore import Qt, QMimeData
from PyQt6.QtGui import QClipboard, QPixmap, QPainter


class ChartWidget(QWidget):
    """Widget matplotlib intégré dans PyQt6 avec impression, zoom, copier"""

    def __init__(self, parent=None, title="", xlabel="", ylabel=""):
        super().__init__(parent)
        self._title = title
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

        self.toolbar = NavigationToolbar(self.canvas, self)
        self.toolbar.setFixedHeight(32)
        layout.addWidget(self.toolbar)
        layout.addWidget(self.canvas)

        btn_layout = QHBoxLayout()

        self.btn_copy = QPushButton("Copier")
        self.btn_copy.setFixedHeight(28)
        self.btn_copy.setFixedWidth(80)
        self.btn_copy.clicked.connect(self._copy_to_clipboard)
        self.btn_copy.setToolTip("Copier le graphique dans le presse-papier")
        btn_layout.addWidget(self.btn_copy)

        self.btn_save = QPushButton("Sauvegarder")
        self.btn_save.setFixedHeight(28)
        self.btn_save.setFixedWidth(100)
        self.btn_save.clicked.connect(self._save_figure)
        btn_layout.addWidget(self.btn_save)

        self.btn_print = QPushButton("Imprimer")
        self.btn_print.setFixedHeight(28)
        self.btn_print.setFixedWidth(80)
        self.btn_print.clicked.connect(self._print_figure)
        self.btn_print.setToolTip("Imprimer le graphique")
        btn_layout.addWidget(self.btn_print)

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
        self._title = title
        self.ax.set_title(title, fontsize=12, fontweight='bold')
        self.canvas.draw()

    def get_figure(self) -> Figure:
        return self.figure

    def _copy_to_clipboard(self):
        buf = io.BytesIO()
        self.figure.savefig(buf, format='png', dpi=150, bbox_inches='tight')
        buf.seek(0)
        pixmap = QPixmap()
        pixmap.loadFromData(buf.read())
        buf.close()
        clipboard = self.canvas.window().clipboard()
        clipboard.setPixmap(pixmap)

    def _save_figure(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Sauvegarder le graphique", "",
            "PNG (*.png);;SVG (*.svg);;PDF (*.pdf);;JPEG (*.jpg)"
        )
        if path:
            self.figure.savefig(path, dpi=150, bbox_inches='tight')

    def _print_figure(self):
        from PyQt6.QtWidgets import QPrintDialog, QPrinter
        from PyQt6.QtCore import QMarginsF
        from PyQt6.QtGui import QPageLayout

        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        dialog = QPrintDialog(printer, self)
        dialog.setWindowTitle("Imprimer le graphique")

        if dialog.exec() == QPrintDialog.DialogCode.Accepted:
            buf = io.BytesIO()
            self.figure.savefig(buf, format='png', dpi=200, bbox_inches='tight')
            buf.seek(0)

            pixmap = QPixmap()
            pixmap.loadFromData(buf.read())
            buf.close()

            painter = QPainter(printer)
            page_rect = printer.pageRect(QPrinter.Unit.DevicePixel)
            scaled = pixmap.scaled(page_rect.size(), Qt.AspectRatioMode.KeepAspectRatio,
                                   Qt.TransformationMode.SmoothTransformation)
            x = (page_rect.width() - scaled.width()) // 2
            y = (page_rect.height() - scaled.height()) // 2
            painter.drawPixmap(x, y, scaled)
            painter.end()
