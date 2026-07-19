"""
AEP-Hydra — Fenêtre principale
Interface PyQt6 pour le calcul des régimes permanent et transitoire
"""

import json
import math
import os
from datetime import datetime

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QTabWidget, QStatusBar, QMenu, QMessageBox,
    QLabel, QFileDialog
)
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QAction, QFont

from gui.panels.input_panel import InputPanel
from gui.panels.tank_panel import TankPanel
from gui.panels.steady_results import SteadyResults
from gui.panels.transient_panel import TransientPanel
from gui.panels.transient_results import TransientResults
from gui.panels.network_panel import NetworkPanel

from hydraulic.steady import SteadyStateSolver
from hydraulic.transient import (
    WaveSpeed, Joukowsky, SimplifiedModel,
    MethodOfCharacteristics, MultiPipeMOC, get_wave_speeds
)
from hydraulic.io import NetworkImporter
from models.network_segment import NetworkSegment


class MainWindow(QMainWindow):
    """Fenêtre principale AEP-Hydra"""

    def __init__(self):
        super().__init__()
        self._project_path = None
        self._project_modified = False
        self._steady_result = None
        self._pipe_params = None
        self._transient_result = None
        self._transient_params = None
        self._exports_dir = os.path.expanduser("~")
        # Mode réseau multi-tronçons
        self._network_pipes = []
        self._network_nodes = []

        self.setWindowTitle("AEP-Hydra — Nouveau projet")
        self.setMinimumSize(QSize(1200, 800))
        self._setup_ui()
        self._setup_menu()
        self._setup_status_bar()
        self._update_title()

    # ── UI ──────────────────────────────────────────────────────────────

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)

        # ── Onglets Mode Simple / Mode Réseau ────────────────────────────
        self.left_tabs = QTabWidget()
        self.left_tabs.setFont(QFont("Segoe UI", 9))

        # ── Tab 1 : Mode Simple (existant) ──────────────────────────────
        simple_widget = QWidget()
        simple_layout = QVBoxLayout(simple_widget)
        self.input_panel = InputPanel()
        self.input_panel.params_changed.connect(self._on_steady_calculate)
        simple_layout.addWidget(self.input_panel)
        self.tank_panel = TankPanel()
        simple_layout.addWidget(self.tank_panel)
        simple_layout.addStretch()
        self.left_tabs.addTab(simple_widget, "Mode Simple")

        # ── Tab 2 : Mode Réseau (nouveau) ───────────────────────────────
        self.network_panel = NetworkPanel()
        self.network_panel.network_loaded.connect(self._on_network_loaded)
        self.left_tabs.addTab(self.network_panel, "Mode Reseau")

        left_layout.addWidget(self.left_tabs)
        splitter.addWidget(left_panel)

        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)

        self.tabs = QTabWidget()
        self.tabs.setFont(QFont("Segoe UI", 10))

        self.steady_results = SteadyResults()
        self.tabs.addTab(self.steady_results, "Régime Permanent")

        transient_widget = QWidget()
        transient_layout = QVBoxLayout(transient_widget)
        self.transient_panel = TransientPanel()
        self.transient_panel.calculate_clicked.connect(self._on_transient_calculate)
        transient_layout.addWidget(self.transient_panel)
        self.tabs.addTab(transient_widget, "Régime Transitoire - Paramètres")

        self.transient_results = TransientResults()
        self.tabs.addTab(self.transient_results, "Régime Transitoire - Résultats")

        right_layout.addWidget(self.tabs)
        splitter.addWidget(right_panel)

        splitter.setSizes([350, 850])
        main_layout.addWidget(splitter)

    # ── Menu ────────────────────────────────────────────────────────────

    def _setup_menu(self):
        menubar = self.menuBar()

        # ── Fichier ──
        file_menu = menubar.addMenu("Fichier")

        new_action = QAction("Nouveau projet", self)
        new_action.setShortcut("Ctrl+N")
        new_action.triggered.connect(self._new_project)
        file_menu.addAction(new_action)

        open_action = QAction("Ouvrir un projet...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self._open_project)
        file_menu.addAction(open_action)

        file_menu.addSeparator()

        save_action = QAction("Enregistrer", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self._save_project)
        file_menu.addAction(save_action)

        save_as_action = QAction("Enregistrer sous...", self)
        save_as_action.setShortcut("Ctrl+Shift+S")
        save_as_action.triggered.connect(self._save_project_as)
        file_menu.addAction(save_as_action)

        file_menu.addSeparator()

        quit_action = QAction("Quitter", self)
        quit_action.setShortcut("Ctrl+Q")
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

        # ── Rapports ──
        reports_menu = menubar.addMenu("Rapports")

        choose_dir = QAction("Choisir le dossier de destination...", self)
        choose_dir.triggered.connect(self._choose_exports_dir)
        reports_menu.addAction(choose_dir)

        reports_menu.addSeparator()

        print_action = QAction("Imprimer les résultats...", self)
        print_action.setShortcut("Ctrl+P")
        print_action.triggered.connect(self._print_results)
        reports_menu.addAction(print_action)

        reports_menu.addSeparator()

        export_pdf = QAction("Exporter en PDF...", self)
        export_pdf.triggered.connect(self._export_pdf)
        reports_menu.addAction(export_pdf)

        export_word = QAction("Exporter en Word (.docx)...", self)
        export_word.triggered.connect(self._export_word)
        reports_menu.addAction(export_word)

        export_excel = QAction("Exporter en Excel (.xlsx)...", self)
        export_excel.triggered.connect(self._export_excel)
        reports_menu.addAction(export_excel)

        # ── Aide ──
        help_menu = menubar.addMenu("Aide")
        about_action = QAction("À propos", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    # ── Status bar ──────────────────────────────────────────────────────

    def _setup_status_bar(self):
        self.statusBar().showMessage("Prêt — Entrez les paramètres et lancez le calcul")

    def _update_title(self):
        name = os.path.basename(self._project_path) if self._project_path else "Nouveau projet"
        mod = " *" if self._project_modified else ""
        self.setWindowTitle(f"AEP-Hydra — {name}{mod}")

    def _mark_modified(self):
        self._project_modified = True
        self._update_title()

    # ── Projet ──────────────────────────────────────────────────────────

    def _has_unsaved_changes(self) -> bool:
        if not self._project_modified:
            return False
        reply = QMessageBox.question(
            self, "Modifications non enregistrées",
            "Voulez-vous enregistrer les modifications avant de continuer ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel,
        )
        if reply == QMessageBox.StandardButton.Yes:
            return not self._save_project()
        return reply == QMessageBox.StandardButton.Cancel

    def _new_project(self):
        if self._has_unsaved_changes():
            return
        self._project_path = None
        self._project_modified = False
        self._steady_result = None
        self._pipe_params = None
        self._transient_result = None
        self._transient_params = None
        self._network_pipes = []
        self._network_nodes = []
        self.input_panel.reset()
        self.tank_panel.reset()
        self.steady_results.clear()
        self.transient_results.clear()
        self._update_title()
        self.statusBar().showMessage("Nouveau projet créé")

    def _open_project(self):
        if self._has_unsaved_changes():
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Ouvrir un projet AEP-Hydra", "",
            "AEP-Hydra (*.aephydra);;JSON (*.json);;Tous (*)"
        )
        if path:
            self._load_project(path)

    def _save_project(self) -> bool:
        if self._project_path:
            return self._write_project(self._project_path)
        return self._save_project_as()

    def _save_project_as(self) -> bool:
        path, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer le projet", "",
            "AEP-Hydra (*.aephydra);;JSON (*.json)"
        )
        if path:
            return self._write_project(path)
        return False

    def _collect_project_data(self) -> dict:
        data = {
            "version": "1.1",
            "saved_at": datetime.now().isoformat(),
            "exports_dir": self._exports_dir,
            "pipe_params": self._pipe_params or {},
            "tank_params": self.tank_panel.get_params(),
            "transient_params": self._transient_params or {},
            "network_state": self.network_panel.get_state(),
        }
        return data

    def _write_project(self, path: str) -> bool:
        try:
            data = self._collect_project_data()
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            self._project_path = path
            self._project_modified = False
            self._update_title()
            self.statusBar().showMessage(f"Projet enregistré : {path}")
            return True
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur enregistrement :\n{e}")
            return False

    def _load_project(self, path: str):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._project_path = path
            self._project_modified = False

            self._exports_dir = data.get("exports_dir", os.path.expanduser("~"))

            pp = data.get("pipe_params", {})
            if pp:
                self.input_panel.set_params(pp)

            tp = data.get("tank_params", {})
            if tp:
                self.tank_panel.set_params(tp)

            self._transient_params = data.get("transient_params", {})
            if self._transient_params:
                self.transient_panel.set_params(self._transient_params)

            self._update_title()
            self.statusBar().showMessage(f"Projet ouvert : {path}")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur ouverture :\n{e}")

    def closeEvent(self, event):
        if self._has_unsaved_changes():
            event.ignore()
        else:
            event.accept()

    # ── Calculs ─────────────────────────────────────────────────────────

    def _on_steady_calculate(self, params: dict):
        try:
            di_m = params["di_mm"] / 1000
            eps_m = params["roughness_epsilon_mm"] / 1000

            result = SteadyStateSolver.solve_direct_flow(
                length_m=params["length_m"],
                diameter_m=di_m,
                c_hazen_williams=params["c_hazen_williams"],
                elevation_start_m=params["elevation_start_m"],
                elevation_end_m=params["elevation_end_m"],
                pressure_start_bar=params["pressure_start_bar"],
                flow_rate_m3s=params["flow_rate_m3s"],
                method=params["method"],
                roughness_epsilon_m=eps_m,
            )

            self._steady_result = result
            self._pipe_params = params
            self.steady_results.update_results(result, params)

            tc = Joukowsky.closure_time_threshold(params["length_m"], 1000)
            self.transient_panel.update_critical_info(tc)

            self.tabs.setCurrentIndex(0)
            self._mark_modified()
            self.statusBar().showMessage(
                f"Calcul permanent terminé — "
                f"V = {result.velocity_ms:.2f} m/s, "
                f"Pmin = {result.min_pressure_bar:.2f} bar, "
                f"Pmax = {result.max_pressure_bar:.2f} bar"
            )

        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur calcul permanent:\n{str(e)}")

    def _on_transient_calculate(self, params: dict):
        if not self._pipe_params:
            QMessageBox.warning(self, "Attention", "Veuillez d'abord calculer le régime permanent.")
            return

        try:
            pp = self._pipe_params
            di_m = pp["di_mm"] / 1000
            e_m = pp["e_mm"] / 1000

            wave_result = WaveSpeed.compute(
                diameter_m=di_m,
                thickness_m=e_m,
                elastic_modulus_mpa=pp["elastic_modulus_mpa"],
                material=pp["material"],
            )
            c = wave_result.wave_speed_ms

            if params["method"] == "joukowsky":
                tc = 2 * pp["length_m"] / c
                self.transient_panel.update_critical_info(tc)
                vel = self._steady_result.velocity_ms if self._steady_result else 2.0

                result = Joukowsky.compute(
                    wave_speed_ms=c,
                    velocity_initial_ms=vel,
                    velocity_final_ms=0.0,
                    initial_pressure_bar=pp["pressure_start_bar"],
                )
                result.wave_speed_ms = c
                result.closure_time_threshold_s = tc
                result.is_rapid_closure = params["closure_time_s"] < tc
                result.velocity_initial_ms = vel
                result.initial_pressure_bar = pp["pressure_start_bar"]

                self._transient_result = result
                self._transient_params = params
                self.transient_results.update_joukowsky_results(result, pp, params)
                self.tabs.setCurrentIndex(2)

            else:
                vel = self._steady_result.velocity_ms if self._steady_result else 2.0
                head_start = pp["elevation_start_m"] + pp["pressure_start_bar"] * 1e5 / (998.2 * 9.81)

                moc_result = MethodOfCharacteristics.solve(
                    total_length=pp["length_m"],
                    celerity=c,
                    diameter_m=di_m,
                    velocity_0=vel,
                    head_upstream=head_start,
                    head_downstream=pp["elevation_end_m"] + params.get("elev_end_add_m", 30.0),
                    friction_factor=0.015,
                    simulation_time_s=params["simulation_time_s"],
                    n_segments=params["n_segments"],
                    elevation_start_m=pp["elevation_start_m"],
                    elevation_end_m=pp["elevation_end_m"],
                )

                self._transient_result = moc_result
                self._transient_params = params
                self.transient_results.update_moc_results(moc_result, pp, params)
                self.tabs.setCurrentIndex(2)

            self._mark_modified()
            self.statusBar().showMessage(f"Calcul transitoire terminé — c = {c:.0f} m/s")

        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur calcul transitoire:\n{str(e)}")

    def _on_network_loaded(self, pipes, nodes):
        self._network_pipes = pipes
        self._network_nodes = nodes
        self.statusBar().showMessage(
            f"Réseau chargé — {len(pipes)} conduite(s), {len(nodes)} nœud(s)"
        )

    # ── Rapports ────────────────────────────────────────────────────────

    def _choose_exports_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Choisir le dossier de destination", self._exports_dir)
        if d:
            self._exports_dir = d
            self.statusBar().showMessage(f"Dossier de destination : {d}")

    def _print_results(self):
        if not self._steady_result or not self._pipe_params:
            QMessageBox.information(self, "Info", "Aucun résultat à imprimer. Lancez d'abord un calcul.")
            return

        from PyQt6.QtWidgets import QPrintDialog, QPrinter
        from PyQt6.QtGui import QPainter
        from PyQt6.QtCore import QMarginsF

        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        dialog = QPrintDialog(printer, self)
        dialog.setWindowTitle("Imprimer les résultats AEP-Hydra")

        if dialog.exec() == QPrintDialog.DialogCode.Accepted:
            try:
                painter = QPainter(printer)
                page_rect = printer.pageRect(QPrinter.Unit.DevicePixel)
                margin = 40

                y = margin
                painter.drawText(margin, y, "AEP-Hydra — Résultats régime permanent")
                y += 30
                painter.drawText(margin, y, f"Méthode: {self._steady_result.method_used}")
                y += 20
                painter.drawText(margin, y, f"Conduite: {self._pipe_params.get('material', '')} DN{self._pipe_params.get('dn_mm', 0)} — L = {self._pipe_params.get('length_m', 0):.0f} m")
                y += 30

                lines = [
                    f"Débit: {self._steady_result.flow_rate_m3s*1000:.1f} L/s",
                    f"Vitesse: {self._steady_result.velocity_ms:.2f} m/s",
                    f"Perte de charge: {self._steady_result.head_loss_hw_m:.1f} m",
                    f"Pression amont: {self._steady_result.pressure_start_bar:.2f} bar",
                    f"Pression aval: {self._steady_result.pressure_end_bar:.2f} bar",
                    f"Pression MIN: {self._steady_result.min_pressure_bar:.2f} bar à {self._steady_result.min_pressure_location_m:.0f} m",
                    f"Pression MAX: {self._steady_result.max_pressure_bar:.2f} bar",
                ]
                for line in lines:
                    painter.drawText(margin, y, line)
                    y += 18

                if self._steady_result.energy_profile:
                    y += 20
                    painter.drawText(margin, y, "Profil HGL/EGL:")
                    y += 20

                    fig, ax = plt.subplots(figsize=(7, 3.5))
                    distances = [p.distance_m for p in self._steady_result.energy_profile]
                    elevations = [p.elevation_m for p in self._steady_result.energy_profile]
                    hgl = [p.hgl_m for p in self._steady_result.energy_profile]
                    egl = [p.egl_m for p in self._steady_result.energy_profile]

                    ax.fill_between(distances, elevations, hgl, alpha=0.15, color="#2196F3")
                    ax.plot(distances, elevations, 'k-', linewidth=1.5, label="Terrain")
                    ax.plot(distances, hgl, 'b-', linewidth=1.5, label="HGL")
                    ax.plot(distances, egl, 'r--', linewidth=1, label="EGL")
                    ax.set_xlabel("Distance (m)")
                    ax.set_ylabel("Charge (m)")
                    ax.legend(fontsize=7)
                    ax.grid(True, alpha=0.3)
                    fig.tight_layout()

                    import io
                    buf = io.BytesIO()
                    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight')
                    plt.close(fig)
                    buf.seek(0)

                    from PyQt6.QtGui import QPixmap
                    pixmap = QPixmap()
                    pixmap.loadFromData(buf.read())
                    buf.close()

                    chart_w = page_rect.width() - 2 * margin
                    chart_h = int(chart_w * 0.5)
                    scaled = pixmap.scaled(chart_w, chart_h, Qt.AspectRatioMode.KeepAspectRatio,
                                           Qt.TransformationMode.SmoothTransformation)
                    painter.drawPixmap(margin, y, scaled)
                    y += scaled.height() + 20

                painter.drawText(margin, y, f"Calculé avec AEP-Hydra v1.0 — {__import__('datetime').datetime.now().strftime('%d/%m/%Y %H:%M')}")
                painter.end()

                self.statusBar().showMessage("Impression envoyée")
            except Exception as e:
                QMessageBox.critical(self, "Erreur", f"Erreur impression:\n{e}")

    def _report_path(self, default_name: str) -> str:
        return os.path.join(self._exports_dir, default_name)

    def _export_pdf(self):
        if not self._steady_result or not self._pipe_params:
            QMessageBox.information(self, "Info", "Aucun résultat à exporter. Lancez d'abord un calcul.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Exporter PDF",
            self._report_path("rapport_aep_hydra.pdf"),
            "PDF (*.pdf)"
        )
        if path:
            try:
                from results.export_pdf import PDFExporter
                exporter = PDFExporter()
                if self._transient_result and self._transient_params:
                    exporter.export_full(path, self._steady_result, self._pipe_params,
                                         self._transient_result, self._transient_params)
                else:
                    exporter.export_steady(path, self._steady_result, self._pipe_params)
                self.statusBar().showMessage(f"PDF exporté : {path}")
            except Exception as e:
                QMessageBox.critical(self, "Erreur", f"Erreur export PDF :\n{e}")

    def _export_excel(self):
        if not self._steady_result or not self._pipe_params:
            QMessageBox.information(self, "Info", "Aucun résultat à exporter. Lancez d'abord un calcul.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Exporter Excel",
            self._report_path("rapport_aep_hydra.xlsx"),
            "Excel (*.xlsx)"
        )
        if path:
            try:
                from results.export_excel import ExcelExporter
                exporter = ExcelExporter()
                if self._transient_result and self._transient_params:
                    exporter.export_full(path, self._steady_result, self._pipe_params,
                                         self._transient_result, self._transient_params)
                else:
                    exporter.export_steady(path, self._steady_result, self._pipe_params)
                self.statusBar().showMessage(f"Excel exporté : {path}")
            except Exception as e:
                QMessageBox.critical(self, "Erreur", f"Erreur export Excel :\n{e}")

    def _export_word(self):
        if not self._steady_result or not self._pipe_params:
            QMessageBox.information(self, "Info", "Aucun résultat à exporter. Lancez d'abord un calcul.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Exporter Word",
            self._report_path("rapport_aep_hydra.docx"),
            "Word (*.docx)"
        )
        if path:
            try:
                from results.export_word import WordExporter
                exporter = WordExporter()
                if self._transient_result and self._transient_params:
                    exporter.export_full(path, self._steady_result, self._pipe_params,
                                         self._transient_result, self._transient_params)
                else:
                    exporter.export_steady(path, self._steady_result, self._pipe_params)
                self.statusBar().showMessage(f"Word exporté : {path}")
            except Exception as e:
                QMessageBox.critical(self, "Erreur", f"Erreur export Word :\n{e}")

    # ── À propos ────────────────────────────────────────────────────────

    def _show_about(self):
        QMessageBox.about(
            self,
            "À propos d'AEP-Hydra",
            "<h2>AEP-Hydra v1.0</h2>"
            "<p>Logiciel de simulation hydraulique pour adduction d'eau potable</p>"
            "<p><b>Fonctionnalités:</b></p>"
            "<ul>"
            "<li>Projets : Nouveau, Ouvrir, Enregistrer, Enregistrer sous</li>"
            "<li>Régime permanent : Hazen-Williams, Darcy-Weisbach</li>"
            "<li>Régime transitoire : Joukowsky, MOC, Ballon anti-bélier</li>"
            "<li>Profil HGL/EGL avec graphiques</li>"
            "<li>Export PDF, Excel, Word (choix du dossier)</li>"
            "</ul>"
            "<p>Développé pour l'analyse des surpressions et sous-pressions</p>"
            "<p>sur les conduites de refoulement AEP.</p>"
        )
