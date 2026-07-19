"""
AEP-Hydra — Panneau réseau multi-tronçons
Importation depuis Excel, affichage du tableau des conduites, signal réseau chargé.
"""

from __future__ import annotations

import os
from typing import List, Optional

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QFileDialog, QMessageBox, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor

try:
    from models.pipe import Pipe
    from models.node import Node
    from hydraulic.io.network_importer import NetworkImporter, NetworkImportError
except ImportError:
    from ...models.pipe import Pipe
    from ...models.node import Node
    from ...hydraulic.io.network_importer import NetworkImporter, NetworkImportError


class NetworkPanel(QWidget):
    """Panneau d'import et d'affichage du réseau multi-tronçons."""

    # Émis quand un réseau valide est chargé: (pipes, nodes)
    network_loaded = pyqtSignal(list, list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pipes: List[Pipe] = []
        self._nodes: List[Node] = []
        self._last_dir = os.path.expanduser("~")
        self._setup_ui()

    # ── Construction de l'UI ───────────────────────────────────────────────

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        # ── Section import ──────────────────────────────────────────────
        grp_import = QGroupBox("Import du réseau (Excel)")
        import_layout = QVBoxLayout()
        import_layout.setSpacing(6)

        # Label descriptif
        lbl_info = QLabel(
            "Format attendu : fichier .xlsx avec deux onglets :\n"
            "  • Noeuds   — colonnes : ID | Nom | Altitude_m\n"
            "  • Conduites — colonnes : ID | Noeud_Amont | Noeud_Aval | Longueur_m | DN_mm | Di_mm | Materiau | C_HW | Eps_mm | E_MPa"
        )
        lbl_info.setStyleSheet("font-size: 10px; color: #555; padding: 4px;")
        lbl_info.setWordWrap(True)
        import_layout.addWidget(lbl_info)

        # Boutons
        btn_row = QHBoxLayout()
        self.btn_import = QPushButton("📂  Importer depuis Excel…")
        self.btn_import.setStyleSheet(
            "QPushButton { background-color: #1565C0; color: white; font-weight: bold; "
            "padding: 8px 12px; border-radius: 4px; font-size: 11px; }"
            "QPushButton:hover { background-color: #1976D2; }"
        )
        self.btn_import.clicked.connect(self._on_import)
        btn_row.addWidget(self.btn_import)

        self.btn_template = QPushButton("⬇  Télécharger le modèle vierge")
        self.btn_template.setStyleSheet(
            "QPushButton { background-color: #2E7D32; color: white; font-weight: bold; "
            "padding: 8px 12px; border-radius: 4px; font-size: 11px; }"
            "QPushButton:hover { background-color: #388E3C; }"
        )
        self.btn_template.clicked.connect(self._on_download_template)
        btn_row.addWidget(self.btn_template)

        import_layout.addLayout(btn_row)

        # Label fichier chargé
        self.lbl_file = QLabel("Aucun fichier chargé")
        self.lbl_file.setStyleSheet("font-style: italic; color: #888; font-size: 10px;")
        import_layout.addWidget(self.lbl_file)

        grp_import.setLayout(import_layout)
        layout.addWidget(grp_import)

        # ── Résumé du réseau ────────────────────────────────────────────
        grp_summary = QGroupBox("Résumé du réseau")
        summary_layout = QHBoxLayout()
        summary_layout.setSpacing(16)

        self.lbl_n_pipes = self._make_stat_label("Conduites", "–")
        self.lbl_total_length = self._make_stat_label("Longueur totale", "–")
        self.lbl_dn_range = self._make_stat_label("DN min/max", "–")
        self.lbl_elev_range = self._make_stat_label("Cotes", "–")
        self.lbl_materials = self._make_stat_label("Matériaux", "–")

        for lbl_pair in [self.lbl_n_pipes, self.lbl_total_length,
                          self.lbl_dn_range, self.lbl_elev_range, self.lbl_materials]:
            summary_layout.addWidget(lbl_pair)

        grp_summary.setLayout(summary_layout)
        layout.addWidget(grp_summary)

        # ── Tableau des conduites ────────────────────────────────────────
        grp_table = QGroupBox("Conduites importées")
        table_layout = QVBoxLayout()

        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "ID", "Longueur (m)", "DN (mm)", "Di (mm)",
            "Matériau", "Cote amont (m)", "Cote aval (m)", "C_HW"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setMaximumHeight(220)
        table_layout.addWidget(self.table)

        # Avertissements éventuels
        self.lbl_warnings = QLabel("")
        self.lbl_warnings.setStyleSheet("color: #E65100; font-size: 10px;")
        self.lbl_warnings.setWordWrap(True)
        self.lbl_warnings.setVisible(False)
        table_layout.addWidget(self.lbl_warnings)

        grp_table.setLayout(table_layout)
        layout.addWidget(grp_table)

        # Bouton lancer calcul
        self.btn_calculate = QPushButton("▶  Lancer le calcul sur ce réseau")
        self.btn_calculate.setEnabled(False)
        self.btn_calculate.setStyleSheet(
            "QPushButton { background-color: #4CAF50; color: white; font-weight: bold; "
            "padding: 10px; border-radius: 4px; font-size: 12px; }"
            "QPushButton:hover { background-color: #45a049; }"
            "QPushButton:disabled { background-color: #BDBDBD; color: #666; }"
        )
        self.btn_calculate.clicked.connect(self._on_calculate)
        layout.addWidget(self.btn_calculate)

        layout.addStretch()

    def _make_stat_label(self, title: str, value: str) -> QWidget:
        """Crée un widget de statistique (titre + valeur en gras)."""
        w = QWidget()
        lyt = QVBoxLayout(w)
        lyt.setSpacing(2)
        lyt.setContentsMargins(4, 4, 4, 4)

        lbl_t = QLabel(title)
        lbl_t.setStyleSheet("font-size: 10px; color: #666;")
        lbl_t.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lbl_v = QLabel(value)
        lbl_v.setStyleSheet("font-size: 12px; font-weight: bold; color: #1565C0;")
        lbl_v.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_v.setObjectName(f"stat_{title}")

        lyt.addWidget(lbl_t)
        lyt.addWidget(lbl_v)
        w.setMinimumWidth(90)

        # Stocker la référence valeur pour mise à jour
        setattr(w, '_value_label', lbl_v)
        return w

    def _update_stat(self, widget: QWidget, value: str):
        widget._value_label.setText(value)

    # ── Actions ────────────────────────────────────────────────────────────

    def _on_import(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Importer le réseau AEP-Hydra",
            self._last_dir,
            "Excel (*.xlsx);;Tous (*)"
        )
        if not path:
            return

        self._last_dir = os.path.dirname(path)

        try:
            nodes, pipes = NetworkImporter.import_from_excel(path)
        except NetworkImportError as e:
            logging.error(f"Erreur d'import du fichier '{path}': {e}")
            QMessageBox.critical(self, "Erreur d'import", str(e))
            return
        except Exception as e:
            logging.exception(f"Erreur inattendue lors de l'import de '{path}':")
            QMessageBox.critical(self, "Erreur inattendue", f"Une erreur imprévue est survenue. Consultez le fichier aep_hydra.log pour les détails.\n\n{e}")
            return

        warnings = NetworkImporter.validate_series_connectivity(pipes)
        self._pipes = pipes
        self._nodes = nodes
        self._populate_table(pipes)
        self._update_summary(pipes)

        short_name = os.path.basename(path)
        self.lbl_file.setText(f"✅  {short_name}  ({len(pipes)} conduite(s), {len(nodes)} nœud(s))")
        self.lbl_file.setStyleSheet("color: #2E7D32; font-size: 10px; font-weight: bold;")

        if warnings:
            self.lbl_warnings.setText("⚠ " + "\n⚠ ".join(warnings))
            self.lbl_warnings.setVisible(True)
            for warning in warnings:
                logging.warning(f"Avertissement réseau ('{short_name}'): {warning}")
        else:
            self.lbl_warnings.setVisible(False)

        self.btn_calculate.setEnabled(True)

    def _on_download_template(self):
        """Copie le template Excel dans le dossier choisi par l'utilisateur."""
        dest_dir = QFileDialog.getExistingDirectory(
            self, "Choisir le dossier de destination", self._last_dir
        )
        if not dest_dir:
            return

        import shutil
        # Cherche le template dans le dossier examples du projet
        here = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(os.path.dirname(here))
        template_src = os.path.join(project_root, "examples", "template_reseau.xlsx")

        if not os.path.isfile(template_src):
            QMessageBox.warning(
                self, "Template introuvable",
                f"Le fichier template n'a pas été trouvé :\n{template_src}\n\n"
                "Veuillez contacter le support."
            )
            return

        dest_path = os.path.join(dest_dir, "template_reseau.xlsx")
        try:
            shutil.copy2(template_src, dest_path)
            QMessageBox.information(
                self, "Modèle copié",
                f"Le modèle vierge a été copié dans :\n{dest_path}"
            )
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de copier le modèle :\n{e}")

    def _on_calculate(self):
        if self._pipes and self._nodes:
            self.network_loaded.emit(self._pipes, self._nodes)

    # ── Mise à jour UI ─────────────────────────────────────────────────────

    def _populate_table(self, pipes: List[Pipe]):
        self.table.setRowCount(len(pipes))
        for row, pipe in enumerate(pipes):
            values = [
                pipe.id,
                f"{pipe.length_m:.1f}",
                f"{pipe.dn_mm:.0f}",
                f"{pipe.di_mm:.1f}",
                pipe.material,
                f"{pipe.elevation_start_m:.2f}",
                f"{pipe.elevation_end_m:.2f}",
                f"{pipe.c_hazen_williams:.0f}",
            ]
            for col, val in enumerate(values):
                item = QTableWidgetItem(val)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                # Colorier les lignes avec des DN différents
                if col == 2 and row > 0:
                    prev_dn = pipes[row - 1].dn_mm
                    if abs(pipe.dn_mm - prev_dn) > 1:
                        item.setBackground(QColor("#FFF3E0"))
                self.table.setItem(row, col, item)

    def _update_summary(self, pipes: List[Pipe]):
        total_l = sum(p.length_m for p in pipes)
        dn_min  = min(p.dn_mm for p in pipes)
        dn_max  = max(p.dn_mm for p in pipes)
        z_min   = min(min(p.elevation_start_m, p.elevation_end_m) for p in pipes)
        z_max   = max(max(p.elevation_start_m, p.elevation_end_m) for p in pipes)
        mats    = list(dict.fromkeys(p.material for p in pipes))

        self._update_stat(self.lbl_n_pipes, str(len(pipes)))
        self._update_stat(self.lbl_total_length, f"{total_l:.0f} m")
        self._update_stat(self.lbl_dn_range, f"DN{dn_min:.0f} / DN{dn_max:.0f}")
        self._update_stat(self.lbl_elev_range, f"{z_min:.1f} – {z_max:.1f} m")
        self._update_stat(self.lbl_materials, "\n".join(mats))

    # ── Accesseurs ─────────────────────────────────────────────────────────

    def get_pipes(self) -> List[Pipe]:
        return self._pipes

    def get_nodes(self) -> List[Node]:
        return self._nodes

    def has_network(self) -> bool:
        return bool(self._pipes)

    def get_state(self) -> dict:
        """Sérialise l'état pour sauvegarde projet (chemin uniquement)."""
        return {
            "last_dir": self._last_dir,
            "pipes": [p.to_dict() for p in self._pipes],
            "nodes": [n.to_dict() for n in self._nodes],
        }

    def set_state(self, state: dict):
        """Restaure l'état depuis une sauvegarde projet."""
        self._last_dir = state.get("last_dir", os.path.expanduser("~"))
        pipes_data = state.get("pipes", [])
        nodes_data = state.get("nodes", [])

        if pipes_data:
            try:
                from models.pipe import Pipe as PipeModel
                from models.node import Node as NodeModel
                self._pipes = [PipeModel(**{k: v for k, v in pd.items()
                                            if k in PipeModel.__dataclass_fields__})
                               for pd in pipes_data]
                self._nodes = [NodeModel(**nd) for nd in nodes_data]
                self._populate_table(self._pipes)
                self._update_summary(self._pipes)
                self.btn_calculate.setEnabled(True)
                self.lbl_file.setText(f"✅  Réseau restauré ({len(self._pipes)} conduites)")
                self.lbl_file.setStyleSheet("color: #2E7D32; font-size: 10px; font-weight: bold;")
            except Exception as e:
                self.lbl_file.setText(f"⚠ Restauration partielle : {e}")
