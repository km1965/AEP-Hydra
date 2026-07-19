"""
AEP-Hydra — Panneau résultats régime transitoire
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QGroupBox, QLabel, QTableWidget,
    QTableWidgetItem, QHeaderView, QSplitter
)
from PyQt6.QtCore import Qt
from gui.widgets.chart_widget import ChartWidget
import numpy as np


class TransientResults(QWidget):
    """Affichage des résultats du régime transitoire"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        splitter = QSplitter(Qt.Orientation.Vertical)

        grp_summary = QGroupBox("Résultats régime transitoire")
        summary_layout = QVBoxLayout()

        self.lbl_title = QLabel("Méthode: -- | Scénario: --")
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

        grp_chart = QGroupBox("Historique pression")
        chart_layout = QVBoxLayout()
        self.chart = ChartWidget(
            title="Évolution de la pression",
            xlabel="Temps (s)",
            ylabel="Pression (bar)"
        )
        chart_layout.addWidget(self.chart)
        grp_chart.setLayout(chart_layout)
        splitter.addWidget(grp_chart)

        grp_chart2 = QGroupBox("Carte pression spatiale")
        chart2_layout = QVBoxLayout()
        self.chart2 = ChartWidget(
            title="Pression le long de la conduite",
            xlabel="Distance (m)",
            ylabel="Pression (bar)"
        )
        chart2_layout.addWidget(self.chart2)
        grp_chart2.setLayout(chart2_layout)
        splitter.addWidget(grp_chart2)

        layout.addWidget(splitter)

    def update_joukowsky_results(self, result, pipe_params: dict, transient_params: dict):
        mat = pipe_params.get("material", "")
        dn = pipe_params.get("dn_mm", 0)

        self.lbl_title.setText(
            f"Joukowsky | {mat} DN{dn} | "
            f"Scénario: {transient_params.get('scenario', '')}"
        )

        rows = [
            ("Célérité onde c", f"{result.wave_speed_ms:.0f} m/s"),
            ("Vitesse initiale V₀", f"{result.velocity_initial_ms:.2f} m/s"),
            ("ΔP Joukowsky", f"{result.delta_pressure_bar:.2f} bar"),
            ("ΔH Joukowsky", f"{result.delta_head_m:.1f} m"),
            ("", ""),
            ("Pression MAX", f"{result.max_pressure_bar:.2f} bar"),
            ("Pression MIN", f"{result.min_pressure_bar:.2f} bar"),
            ("", ""),
            ("Pression initiale", f"{result.initial_pressure_bar:.2f} bar"),
            ("Temps critique 2L/c", f"{result.closure_time_threshold_s:.2f} s"),
            ("Fermeture rapide?", "OUI ⚠" if result.is_rapid_closure else "Non"),
        ]

        if result.warnings:
            for w in result.warnings:
                rows.append(("⚠ Avertissement", w))

        self.table.setRowCount(len(rows))
        for i, (param, val) in enumerate(rows):
            self.table.setItem(i, 0, QTableWidgetItem(param))
            self.table.setItem(i, 1, QTableWidgetItem(val))

    def update_moc_results(self, result, pipe_params: dict, transient_params: dict):
        mat = pipe_params.get("material", "")
        dn = pipe_params.get("dn_mm", 0)

        self.lbl_title.setText(
            f"MOC | {mat} DN{dn} | "
            f"Scénario: {transient_params.get('scenario', '')} | "
            f"CFL = {result.grid.cfl:.3f}"
        )

        rows = [
            ("CFL", f"{result.grid.cfl:.3f}"),
            ("Δx = L/N", f"{result.grid.delta_x:.1f} m"),
            ("Δt = dx/c", f"{result.grid.delta_t * 1000:.2f} ms"),
            ("Nombre pas de temps", f"{len(result.time_steps)}"),
            ("", ""),
            ("Pression MAX", f"{result.max_pressure_bar:.2f} bar à {result.max_pressure_location_m:.0f} m (t={result.max_pressure_time_s:.2f} s)"),
            ("Pression MIN", f"{result.min_pressure_bar:.2f} bar à {result.min_pressure_location_m:.0f} m (t={result.min_pressure_time_s:.2f} s)"),
            ("", ""),
            ("Charge MAX", f"{result.max_head_m:.1f} m"),
            ("Charge MIN", f"{result.min_head_m:.1f} m"),
        ]

        if result.warnings:
            for w in result.warnings:
                rows.append(("⚠ Avertissement", w))

        self.table.setRowCount(len(rows))
        for i, (param, val) in enumerate(rows):
            self.table.setItem(i, 0, QTableWidgetItem(param))
            self.table.setItem(i, 1, QTableWidgetItem(val))

        self._plot_moc_time(result)

    def _plot_moc_time(self, result):
        self.chart.clear()

        n_nodes = len(result.time_steps[0].head)
        mid = n_nodes // 2

        times = [ts.time_s for ts in result.time_steps]
        pressures_mid = [ts.pressure_bar[mid] for ts in result.time_steps]

        self.chart.ax.plot(times, pressures_mid, 'b-', linewidth=1.5, label=f"Noeud milieu (x={mid * result.grid.delta_x:.0f}m)")

        p0 = [ts.pressure_bar[0] for ts in result.time_steps]
        self.chart.ax.plot(times, p0, 'r--', linewidth=1, alpha=0.7, label="Amont")

        p_end = [ts.pressure_bar[-1] for ts in result.time_steps]
        self.chart.ax.plot(times, p_end, 'g--', linewidth=1, alpha=0.7, label="Aval")

        self.chart.ax.axhline(y=result.max_pressure_bar, color='red', linestyle=':', alpha=0.5,
                              label=f"Pmax = {result.max_pressure_bar:.1f} bar")
        self.chart.ax.axhline(y=result.min_pressure_bar, color='blue', linestyle=':', alpha=0.5,
                              label=f"Pmin = {result.min_pressure_bar:.1f} bar")

        self.chart.ax.set_title("Évolution de la pression (MOC)", fontsize=11, fontweight='bold')
        self.chart.ax.set_xlabel("Temps (s)")
        self.chart.ax.set_ylabel("Pression (bar)")
        self.chart.ax.legend(loc='upper right', fontsize=8)
        self.chart.ax.grid(True, alpha=0.3)
        self.chart.figure.tight_layout()
        self.chart.canvas.draw()

        self._plot_moc_spatial(result)

    def _plot_moc_spatial(self, result):
        self.chart2.clear()

        n = len(result.time_steps[0].head)
        x = np.linspace(0, result.grid.total_length, n)

        snapshot_indices = [0, len(result.time_steps) // 4, len(result.time_steps) // 2,
                           3 * len(result.time_steps) // 4, len(result.time_steps) - 1]
        colors = ['#4CAF50', '#2196F3', '#f57c00', '#9C27B0', '#F44336']

        for idx, color in zip(snapshot_indices, colors):
            ts = result.time_steps[idx]
            self.chart2.ax.plot(x, ts.pressure_bar, '-', color=color, linewidth=1.2,
                                label=f"t = {ts.time_s:.2f} s")

        self.chart2.ax.set_title("Pression spatiale (MOC)", fontsize=11, fontweight='bold')
        self.chart2.ax.set_xlabel("Distance (m)")
        self.chart2.ax.set_ylabel("Pression (bar)")
        self.chart2.ax.legend(loc='upper right', fontsize=8)
        self.chart2.ax.grid(True, alpha=0.3)
        self.chart2.figure.tight_layout()
        self.chart2.canvas.draw()

    def clear(self):
        self.table.setRowCount(0)
        self.lbl_title.setText("Méthode: -- | Scénario: --")
        self.chart.clear()
        self.chart2.clear()
