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

    def update_moc_multi_results(self, result, pipes: list, transient_params: dict):
        """Affiche les résultats MOC multi-tronçons sur profil en long réel."""
        n_pipes = len(pipes)
        total_len = sum(p.length_m for p in pipes)
        dn_list = list(dict.fromkeys(f"DN{p.dn_mm:.0f}" for p in pipes))

        self.lbl_title.setText(
            f"MOC Multi-Tronçons | {n_pipes} conduites ({', '.join(dn_list)}) | "
            f"L = {total_len:.0f} m | CFL ≈ {result.grid.cfl:.3f}"
        )

        rows = [
            ("Nombre de tronçons", str(n_pipes)),
            ("Longueur totale", f"{total_len:.0f} m"),
            ("Célérité moyenne", f"{result.grid.celerity:.0f} m/s"),
            ("Δt commun", f"{result.grid.delta_t * 1000:.2f} ms"),
            ("Nombre de nœuds", f"{result.grid.n_segments + 1}"),
            ("", ""),
            ("Pression MAX", (
                f"{result.max_pressure_bar:.2f} bar "
                f"à {result.max_pressure_location_m:.0f} m "
                f"(t = {result.max_pressure_time_s:.2f} s)"
            )),
            ("Pression MIN", (
                f"{result.min_pressure_bar:.2f} bar "
                f"à {result.min_pressure_location_m:.0f} m "
                f"(t = {result.min_pressure_time_s:.2f} s)"
            )),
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
        self._plot_moc_multi_profile(result, pipes)

    def _plot_moc_multi_profile(self, result, pipes: list):
        """Trace l'enveloppe de pression min/max sur le profil en long réel."""
        self.chart2.clear()
        ax = self.chart2.ax

        n_nodes = len(result.time_steps[0].pressure_bar)
        total_len = sum(p.length_m for p in pipes)
        x = np.linspace(0, total_len, n_nodes)

        # ── Enveloppe pression max / min sur tout le temps ──────────────
        all_pressures = np.array([ts.pressure_bar for ts in result.time_steps])
        env_max = np.max(all_pressures, axis=0)
        env_min = np.min(all_pressures, axis=0)

        ax.fill_between(x, env_min, env_max, alpha=0.20, color="#2196F3",
                        label="Enveloppe P min-max")
        ax.plot(x, env_max, 'r-', linewidth=1.5, label=f"P MAX ({result.max_pressure_bar:.1f} bar)")
        ax.plot(x, env_min, 'b-', linewidth=1.5, label=f"P MIN ({result.min_pressure_bar:.1f} bar)")

        # Profil initial (t=0)
        ax.plot(x, result.time_steps[0].pressure_bar, 'k--',
                linewidth=1, alpha=0.5, label="t = 0 (régime permanent)")

        # ── Jonctions entre tronçons (lignes verticales) ─────────────────
        cumul = 0.0
        for i, pipe in enumerate(pipes[:-1]):
            cumul += pipe.length_m
            ax.axvline(x=cumul, color='gray', linestyle=':', alpha=0.6, linewidth=0.8)
            ax.text(cumul, ax.get_ylim()[1] * 0.98,
                    f"DN{pipe.dn_mm:.0f}→DN{pipes[i+1].dn_mm:.0f}",
                    fontsize=7, color='gray', ha='center', va='top', rotation=90)

        # ── Point critique MIN ────────────────────────────────────────────
        idx_min = int(np.argmin(env_min))
        x_crit = x[idx_min]
        p_crit = env_min[idx_min]
        ax.annotate(
            f"P min\n{p_crit:.2f} bar",
            xy=(x_crit, p_crit),
            xytext=(x_crit + total_len * 0.03, p_crit + 0.5),
            fontsize=8, color='#B71C1C',
            arrowprops=dict(arrowstyle='->', color='#B71C1C', lw=1.2),
        )

        # ── Ligne de dépression critique (P = 0) ─────────────────────────
        ax.axhline(y=0, color='red', linestyle='--', linewidth=1.0,
                   alpha=0.7, label="P = 0 (dépression)")

        ax.set_title("Enveloppe de pression — Profil en long (MOC Multi-Tronçons)",
                     fontsize=10, fontweight='bold')
        ax.set_xlabel("Distance depuis l'amont (m)")
        ax.set_ylabel("Pression (bar)")
        ax.legend(loc='upper right', fontsize=8)
        ax.grid(True, alpha=0.3)
        self.chart2.figure.tight_layout()
        self.chart2.canvas.draw()

    def clear(self):
        self.table.setRowCount(0)
        self.lbl_title.setText("Méthode: -- | Scénario: --")
        self.chart.clear()
        self.chart2.clear()
