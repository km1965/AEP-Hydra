"""
AEP-Hydra — Panneau résultats régime permanent
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel, QTableWidget,
    QTableWidgetItem, QHeaderView, QSplitter
)
from PyQt6.QtCore import Qt
from gui.widgets.chart_widget import ChartWidget


class SteadyResults(QWidget):
    """Affichage des résultats du régime permanent"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        splitter = QSplitter(Qt.Orientation.Vertical)

        grp_summary = QGroupBox("Résultats régime permanent")
        summary_layout = QVBoxLayout()

        self.lbl_title = QLabel("Méthode: -- | Conduite: -- DN-- | L = -- m")
        self.lbl_title.setStyleSheet("font-weight: bold; font-size: 13px;")
        summary_layout.addWidget(self.lbl_title)

        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Paramètre", "Valeur"])
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        summary_layout.addWidget(self.table)

        grp_summary.setLayout(summary_layout)
        splitter.addWidget(grp_summary)

        grp_chart = QGroupBox("Profil HGL/EGL")
        chart_layout = QVBoxLayout()
        self.chart = ChartWidget(
            title="Profil de charge le long de la conduite",
            xlabel="Distance (m)",
            ylabel="Charge (m)"
        )
        chart_layout.addWidget(self.chart)
        grp_chart.setLayout(chart_layout)
        splitter.addWidget(grp_chart)

        layout.addWidget(splitter)

    def update_results(self, result, pipe_params: dict):
        """Affiche les résultats du régime permanent"""
        mat = pipe_params.get("material", "")
        dn = pipe_params.get("dn_mm", 0)
        length = pipe_params.get("length_m", 0)

        self.lbl_title.setText(
            f"Méthode: {result.method_used} | "
            f"Conduite: {mat} DN{dn} | L = {length:.0f} m"
        )

        rows = [
            ("Débit", f"{result.flow_rate_m3s * 1000:.1f} L/s ({result.flow_rate_m3s:.4f} m³/s)"),
            ("Vitesse", f"{result.velocity_ms:.2f} m/s"),
            ("Perte de charge totale", f"{result.head_loss_hw_m:.1f} m (HW)" if result.method_used == "Hazen-Williams"
             else f"{result.head_loss_dw_m:.1f} m (DW)"),
            ("", ""),
            ("Pression amont", f"{result.pressure_start_bar:.2f} bar"),
            ("Pression aval", f"{result.pressure_end_bar:.2f} bar"),
            ("", ""),
            ("Pression MIN", f"{result.min_pressure_bar:.2f} bar à {result.min_pressure_location_m:.0f} m"),
            ("Pression MAX", f"{result.max_pressure_bar:.2f} bar"),
            ("", ""),
        ]

        if result.pump_head_m > 0:
            rows.append(("Hauteur manométrique pompe", f"{result.pump_head_m:.1f} m"))

        if result.warnings:
            for w in result.warnings:
                rows.append(("⚠ Avertissement", w))

        self.table.setRowCount(len(rows))
        for i, (param, val) in enumerate(rows):
            self.table.setItem(i, 0, QTableWidgetItem(param))
            self.table.setItem(i, 1, QTableWidgetItem(val))

        self._plot_profile(result)

    def _plot_profile(self, result):
        self.chart.clear()
        if not result.energy_profile:
            return

        distances = [p.distance_m for p in result.energy_profile]
        elevations = [p.elevation_m for p in result.energy_profile]
        hgl = [p.hgl_m for p in result.energy_profile]
        egl = [p.egl_m for p in result.energy_profile]
        pressures = [p.pressure_bar for p in result.energy_profile]

        self.chart.ax.fill_between(distances, elevations, hgl, alpha=0.15, color="#2196F3", label="Pression")
        self.chart.ax.plot(distances, elevations, 'k-', linewidth=2, label="Terrain")
        self.chart.ax.plot(distances, hgl, 'b-', linewidth=2, label="HGL (πézométrique)")
        self.chart.ax.plot(distances, egl, 'r--', linewidth=1.5, label="EGL (énergie)")

        if result.min_pressure_bar < 0.5:
            idx_min = min(range(len(pressures)), key=lambda i: pressures[i])
            self.chart.ax.annotate(
                f"⚠ Pmin={result.min_pressure_bar:.1f} bar",
                xy=(distances[idx_min], hgl[idx_min]),
                xytext=(distances[idx_min] + 50, hgl[idx_min] + 5),
                arrowprops=dict(arrowstyle='->', color='red'),
                fontsize=9, color='red', fontweight='bold'
            )

        self.chart.ax.set_title(
            f"Profil — {result.method_used}",
            fontsize=11, fontweight='bold'
        )
        self.chart.ax.set_xlabel("Distance (m)")
        self.chart.ax.set_ylabel("Charge (m)")
        self.chart.ax.legend(loc='upper right')
        self.chart.ax.grid(True, alpha=0.3)
        self.chart.figure.tight_layout()
        self.chart.canvas.draw()

    def clear(self):
        self.table.setRowCount(0)
        self.lbl_title.setText("Méthode: -- | Conduite: -- DN-- | L = -- m")
        self.chart.clear()
