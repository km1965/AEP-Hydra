"""
AEP-Hydra — Panneau paramètres régime transitoire
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QGroupBox,
    QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox, QPushButton, QLabel
)
from PyQt6.QtCore import pyqtSignal


class TransientPanel(QWidget):
    """Panneau de saisie des paramètres du régime transitoire"""

    calculate_clicked = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        grp_calc = QGroupBox("Calcul régime transitoire")
        form = QFormLayout()

        self.combo_method = QComboBox()
        self.combo_method.addItems(["Joukowsky (simplifié)", "MOC (Méthode des Caractéristiques)"])
        form.addRow("Méthode:", self.combo_method)

        self.combo_scenario = QComboBox()
        self.combo_scenario.addItems([
            "Fermeture vanne rapide",
            "Fermeture vanne lente",
            "Arrêt pompe brutal",
            "Démarrage pompe",
        ])
        self.combo_scenario.currentTextChanged.connect(self._on_scenario_changed)
        form.addRow("Scénario:", self.combo_scenario)

        self.spin_sim_time = QDoubleSpinBox()
        self.spin_sim_time.setRange(1, 120)
        self.spin_sim_time.setValue(10)
        self.spin_sim_time.setSuffix(" s")
        form.addRow("Temps simulation:", self.spin_sim_time)

        self.spin_n_segments = QSpinBox()
        self.spin_n_segments.setRange(10, 500)
        self.spin_n_segments.setValue(50)
        form.addRow("Segments MOC:", self.spin_n_segments)

        self.spin_elev_end_add = QDoubleSpinBox()
        self.spin_elev_end_add.setRange(0, 1000)
        self.spin_elev_end_add.setValue(30.0)
        self.spin_elev_end_add.setSuffix(" m")
        form.addRow("Charge aval additionnelle (réservoir):", self.spin_elev_end_add)

        grp_calc.setLayout(form)
        layout.addWidget(grp_calc)

        grp_valve = QGroupBox("Vanne")
        form2 = QFormLayout()

        self.combo_valve_type = QComboBox()
        self.combo_valve_type.addItems(["Butterfly", "Sphère", "Vanne papillon"])
        form2.addRow("Type vanne:", self.combo_valve_type)

        self.spin_closure_time = QDoubleSpinBox()
        self.spin_closure_time.setRange(0.1, 60)
        self.spin_closure_time.setValue(5.0)
        self.spin_closure_time.setSuffix(" s")
        self.spin_closure_time.valueChanged.connect(self._update_critical_info)
        form2.addRow("Temps fermeture Tc:", self.spin_closure_time)

        self.combo_closure_profile = QComboBox()
        self.combo_closure_profile.addItems(["Linéaire", "Rapide", "Lente"])
        form2.addRow("Profil fermeture:", self.combo_closure_profile)

        grp_valve.setLayout(form2)
        layout.addWidget(grp_valve)

        grp_info = QGroupBox("Analyse criticité")
        info_layout = QVBoxLayout()
        self.lbl_critical = QLabel("Tc critique = -- s | Fermeture: --")
        self.lbl_critical.setStyleSheet("font-weight: bold;")
        info_layout.addWidget(self.lbl_critical)
        grp_info.setLayout(info_layout)
        layout.addWidget(grp_info)

        self.btn_calculate = QPushButton("Lancer le calcul régime transitoire")
        self.btn_calculate.setStyleSheet(
            "QPushButton { background-color: #f57c00; color: white; font-weight: bold; "
            "padding: 8px; border-radius: 4px; }"
            "QPushButton:hover { background-color: #ef6c00; }"
        )
        self.btn_calculate.clicked.connect(self._on_calculate)
        layout.addWidget(self.btn_calculate)

        layout.addStretch()

    def _on_scenario_changed(self, scenario):
        if "rapide" in scenario.lower():
            self.spin_closure_time.setValue(1.0)
        elif "lent" in scenario.lower():
            self.spin_closure_time.setValue(15.0)
        elif "arrêt" in scenario.lower():
            self.spin_closure_time.setValue(3.0)
        elif "démarrage" in scenario.lower():
            self.spin_closure_time.setValue(5.0)

    def _update_critical_info(self):
        pass

    def update_critical_info(self, tc_critical: float):
        tc = self.spin_closure_time.value()
        rapid = tc < tc_critical
        self.lbl_critical.setText(
            f"Tc critique = {tc_critical:.2f} s | "
            f"Fermeture: {'⚡ RAPIDE' if rapid else '🐢 LENTE'} | "
            f"Facteur: {tc_critical / tc:.2f}x"
        )
        self.lbl_critical.setStyleSheet(
            "font-weight: bold; color: red;" if rapid else "font-weight: bold; color: green;"
        )

    def get_params(self) -> dict:
        return {
            "method": "joukowsky" if "Joukowsky" in self.combo_method.currentText() else "moc",
            "scenario": self.combo_scenario.currentText(),
            "simulation_time_s": self.spin_sim_time.value(),
            "n_segments": self.spin_n_segments.value(),
            "elev_end_add_m": self.spin_elev_end_add.value(),
            "valve_type": self.combo_valve_type.currentText(),
            "closure_time_s": self.spin_closure_time.value(),
            "closure_profile": self.combo_closure_profile.currentText().lower(),
        }

    def _on_calculate(self):
        self.calculate_clicked.emit(self.get_params())

    def set_params(self, params: dict):
        method = params.get("method", "joukowsky")
        idx = 0 if method == "joukowsky" else 1
        self.combo_method.setCurrentIndex(idx)

        scenario = params.get("scenario", "")
        idx = self.combo_scenario.findText(scenario)
        if idx >= 0:
            self.combo_scenario.setCurrentIndex(idx)

        self.spin_sim_time.setValue(params.get("simulation_time_s", 10))
        self.spin_n_segments.setValue(params.get("n_segments", 50))
        self.spin_elev_end_add.setValue(params.get("elev_end_add_m", 30.0))

        valve = params.get("valve_type", "Butterfly")
        idx = self.combo_valve_type.findText(valve)
        if idx >= 0:
            self.combo_valve_type.setCurrentIndex(idx)

        self.spin_closure_time.setValue(params.get("closure_time_s", 5.0))

        profile = params.get("closure_profile", "lineaire")
        for i in range(self.combo_closure_profile.count()):
            if self.combo_closure_profile.itemText(i).lower() == profile:
                self.combo_closure_profile.setCurrentIndex(i)
                break
