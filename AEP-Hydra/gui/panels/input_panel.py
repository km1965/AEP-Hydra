"""
AEP-Hydra — Panneau de saisie des paramètres conduite
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QGroupBox,
    QComboBox, QDoubleSpinBox, QLabel, QPushButton, QLineEdit
)
from PyQt6.QtCore import pyqtSignal


class InputPanel(QWidget):
    """Panneau de saisie des paramètres de la conduite"""

    params_changed = pyqtSignal(dict)

    MATERIALS = {
        "Acier soudé": {"c": 130, "eps": 0.045, "E": 210000},
        "PEHD": {"c": 140, "eps": 0.007, "E": 800},
        "Fonte ductile": {"c": 130, "eps": 0.26, "E": 170000},
        "PVC-U": {"c": 150, "eps": 0.0025, "E": 3000},
        "PVC-O": {"c": 150, "eps": 0.0025, "E": 4000},
        "PRV": {"c": 150, "eps": 0.003, "E": 3500},
        "Amiante-ciment": {"c": 140, "eps": 0.03, "E": 35000},
        "Béton précontraint": {"c": 130, "eps": 0.3, "E": 35000},
    }

    DN_OPTIONS = {
        63: {"dext": 63.0, "e": {"Acier soudé": 3.2, "PEHD": 5.8, "PVC-U": 3.0, "PRV": 3.2}},
        90: {"dext": 90.0, "e": {"Acier soudé": 3.6, "PEHD": 7.2, "PVC-U": 3.5, "PRV": 4.3}},
        110: {"dext": 110.0, "e": {"Acier soudé": 4.0, "PEHD": 8.1, "PVC-U": 4.2, "PRV": 5.3}},
        125: {"dext": 125.0, "e": {"Acier soudé": 4.5, "PEHD": 9.2, "PVC-U": 4.8, "PRV": 6.0}},
        160: {"dext": 160.0, "e": {"Acier soudé": 5.0, "PEHD": 11.8, "PVC-U": 6.2, "PRV": 7.7}},
        200: {"dext": 219.1, "e": {"Acier soudé": 6.3, "PEHD": 14.7, "PVC-U": 7.7, "PRV": 9.6}},
        250: {"dext": 273.0, "e": {"Acier soudé": 6.3, "PEHD": 18.4, "PVC-U": 9.6, "PRV": 11.9}},
        300: {"dext": 323.9, "e": {"Acier soudé": 7.1, "PEHD": 0, "PVC-U": 0, "PRV": 0}},
        315: {"dext": 315.0, "e": {"Acier soudé": 0, "PEHD": 23.2, "PVC-U": 12.1, "PRV": 15.0}},
        350: {"dext": 355.6, "e": {"Acier soudé": 8.0, "PEHD": 0, "PVC-U": 13.6, "PRV": 16.9}},
        400: {"dext": 406.4, "e": {"Acier soudé": 8.8, "PEHD": 29.4, "PVC-U": 15.3, "PRV": 19.1}},
        450: {"dext": 457.2, "e": {"Acier soudé": 10.0, "PEHD": 33.1, "PVC-U": 0, "PRV": 21.5}},
        500: {"dext": 508.0, "e": {"Acier soudé": 10.0, "PEHD": 36.8, "PVC-U": 0, "PRV": 23.9}},
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        grp_pipe = QGroupBox("Conduite de refoulement")
        form = QFormLayout()

        self.combo_material = QComboBox()
        self.combo_material.addItems(self.MATERIALS.keys())
        self.combo_material.currentTextChanged.connect(self._on_material_changed)
        form.addRow("Matériau:", self.combo_material)

        self.combo_dn = QComboBox()
        for dn in sorted(self.DN_OPTIONS.keys()):
            self.combo_dn.addItem(f"DN{dn}", dn)
        self.combo_dn.currentIndexChanged.connect(self._on_dn_changed)
        form.addRow("Diamètre nominal:", self.combo_dn)

        self.spin_length = QDoubleSpinBox()
        self.spin_length.setRange(10, 50000)
        self.spin_length.setValue(2000)
        self.spin_length.setSuffix(" m")
        form.addRow("Longueur:", self.spin_length)

        self.spin_elev_start = QDoubleSpinBox()
        self.spin_elev_start.setRange(-500, 5000)
        self.spin_elev_start.setValue(100)
        self.spin_elev_start.setSuffix(" m")
        form.addRow("Cote amont:", self.spin_elev_start)

        self.spin_elev_end = QDoubleSpinBox()
        self.spin_elev_end.setRange(-500, 5000)
        self.spin_elev_end.setValue(120)
        self.spin_elev_end.setSuffix(" m")
        form.addRow("Cote aval:", self.spin_elev_end)

        self.spin_flow = QDoubleSpinBox()
        self.spin_flow.setRange(0.001, 10)
        self.spin_flow.setValue(0.1)
        self.spin_flow.setDecimals(4)
        self.spin_flow.setSuffix(" m³/s")
        form.addRow("Débit:", self.spin_flow)

        self.spin_pressure_start = QDoubleSpinBox()
        self.spin_pressure_start.setRange(0, 100)
        self.spin_pressure_start.setValue(5.0)
        self.spin_pressure_start.setSuffix(" bar")
        form.addRow("Pression amont:", self.spin_pressure_start)

        self.spin_temp = QDoubleSpinBox()
        self.spin_temp.setRange(5, 30)
        self.spin_temp.setValue(20)
        self.spin_temp.setSuffix(" °C")
        form.addRow("Température eau:", self.spin_temp)

        grp_pipe.setLayout(form)
        layout.addWidget(grp_pipe)

        grp_calc = QGroupBox("Paramètres calcul")
        form2 = QFormLayout()

        self.combo_method = QComboBox()
        self.combo_method.addItems(["Hazen-Williams", "Darcy-Weisbach"])
        form2.addRow("Méthode:", self.combo_method)

        grp_calc.setLayout(form2)
        layout.addWidget(grp_calc)

        self.btn_calculate = QPushButton("Lancer le calcul régime permanent")
        self.btn_calculate.setStyleSheet(
            "QPushButton { background-color: #4CAF50; color: white; font-weight: bold; "
            "padding: 8px; border-radius: 4px; }"
            "QPushButton:hover { background-color: #45a049; }"
        )
        self.btn_calculate.clicked.connect(self._on_calculate)
        layout.addWidget(self.btn_calculate)

        layout.addStretch()
        self._on_material_changed()

    def _on_material_changed(self):
        mat = self.combo_material.currentText()
        props = self.MATERIALS.get(mat, {})
        self._current_c = props.get("c", 130)
        self._current_eps = props.get("eps", 0.045)
        self._current_E = props.get("E", 210000)

    def _on_dn_changed(self):
        dn = self.combo_dn.currentData()
        if dn:
            mat = self.combo_material.currentText()
            dn_info = self.DN_OPTIONS.get(dn, {})
            e = dn_info.get("e", {}).get(mat, 0)
            if e > 0:
                self._current_di = dn - 2 * e
            else:
                self._current_di = dn * 0.9
            self._current_dext = dn_info.get("dext", dn)

    def get_params(self) -> dict:
        dn = self.combo_dn.currentData() or 300
        mat = self.combo_material.currentText()
        dn_info = self.DN_OPTIONS.get(dn, {})
        e = dn_info.get("e", {}).get(mat, 7.1)
        di = dn - 2 * e if e > 0 else dn * 0.9

        return {
            "dn_mm": dn,
            "di_mm": di,
            "dext_mm": dn_info.get("dext", dn),
            "e_mm": e,
            "material": mat,
            "c_hazen_williams": self._current_c,
            "roughness_epsilon_mm": self._current_eps,
            "elastic_modulus_mpa": self._current_E,
            "length_m": self.spin_length.value(),
            "elevation_start_m": self.spin_elev_start.value(),
            "elevation_end_m": self.spin_elev_end.value(),
            "flow_rate_m3s": self.spin_flow.value(),
            "pressure_start_bar": self.spin_pressure_start.value(),
            "temperature_c": self.spin_temp.value(),
            "method": "HW" if "Hazen" in self.combo_method.currentText() else "DW",
        }

    def _on_calculate(self):
        self.params_changed.emit(self.get_params())

    def reset(self):
        self.combo_material.setCurrentIndex(0)
        self.combo_dn.setCurrentIndex(0)
        self.spin_length.setValue(2000)
        self.spin_elev_start.setValue(100)
        self.spin_elev_end.setValue(120)
        self.spin_flow.setValue(0.1)
        self.spin_pressure_start.setValue(5.0)
        self.spin_temp.setValue(20)
        self.combo_method.setCurrentIndex(0)
        self._on_material_changed()
        self._on_dn_changed()

    def set_params(self, params: dict):
        mat = params.get("material", "Acier soudé")
        idx_mat = self.combo_material.findText(mat)
        if idx_mat >= 0:
            self.combo_material.setCurrentIndex(idx_mat)

        dn = params.get("dn_mm", 300)
        for i in range(self.combo_dn.count()):
            if self.combo_dn.itemData(i) == dn:
                self.combo_dn.setCurrentIndex(i)
                break

        self.spin_length.setValue(params.get("length_m", 2000))
        self.spin_elev_start.setValue(params.get("elevation_start_m", 100))
        self.spin_elev_end.setValue(params.get("elevation_end_m", 120))
        self.spin_flow.setValue(params.get("flow_rate_m3s", 0.1))
        self.spin_pressure_start.setValue(params.get("pressure_start_bar", 5.0))
        self.spin_temp.setValue(params.get("temperature_c", 20))

        method = params.get("method", "HW")
        idx = 0 if method == "HW" else 1
        self.combo_method.setCurrentIndex(idx)

        self._on_material_changed()
        self._on_dn_changed()
