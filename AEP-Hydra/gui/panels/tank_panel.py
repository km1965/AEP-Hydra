"""
AEP-Hydra — Panneau paramètres ballon anti-bélier
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QFormLayout, QGroupBox,
    QComboBox, QDoubleSpinBox, QPushButton, QLabel
)
from PyQt6.QtCore import pyqtSignal


class TankPanel(QWidget):
    """Panneau de saisie des paramètres du ballon anti-bélier"""

    params_changed = pyqtSignal(dict)

    TANK_OPTIONS = [
        {"label": "25 L", "vol": 0.025, "air": 0.0125, "pre": 1.0, "pmax": 10, "pmin": 1.5, "dn": 32},
        {"label": "50 L", "vol": 0.050, "air": 0.025, "pre": 1.5, "pmax": 10, "pmin": 2.0, "dn": 32},
        {"label": "100 L", "vol": 0.100, "air": 0.050, "pre": 1.5, "pmax": 10, "pmin": 2.0, "dn": 40},
        {"label": "200 L", "vol": 0.200, "air": 0.100, "pre": 2.0, "pmax": 10, "pmin": 2.5, "dn": 50},
        {"label": "300 L", "vol": 0.300, "air": 0.150, "pre": 2.0, "pmax": 10, "pmin": 3.0, "dn": 50},
        {"label": "500 L", "vol": 0.500, "air": 0.250, "pre": 2.0, "pmax": 10, "pmin": 3.0, "dn": 63},
        {"label": "750 L", "vol": 0.750, "air": 0.375, "pre": 2.0, "pmax": 10, "pmin": 3.0, "dn": 80},
        {"label": "1000 L", "vol": 1.000, "air": 0.500, "pre": 2.0, "pmax": 16, "pmin": 3.0, "dn": 100},
        {"label": "1500 L", "vol": 1.500, "air": 0.750, "pre": 2.0, "pmax": 16, "pmin": 3.0, "dn": 100},
        {"label": "2000 L", "vol": 2.000, "air": 1.000, "pre": 2.0, "pmax": 16, "pmin": 3.0, "dn": 100},
        {"label": "3000 L", "vol": 3.000, "air": 1.500, "pre": 2.5, "pmax": 16, "pmin": 4.0, "dn": 150},
        {"label": "5000 L", "vol": 5.000, "air": 2.500, "pre": 2.5, "pmax": 16, "pmin": 4.0, "dn": 150},
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        grp_tank = QGroupBox("Ballon anti-bélier (hydropneumatique)")
        form = QFormLayout()

        self.combo_tank = QComboBox()
        for t in self.TANK_OPTIONS:
            self.combo_tank.addItem(t["label"], t)
        self.combo_tank.currentIndexChanged.connect(self._on_tank_changed)
        form.addRow("Taille:", self.combo_tank)

        self.spin_precharge = QDoubleSpinBox()
        self.spin_precharge.setRange(0.5, 10)
        self.spin_precharge.setValue(2.0)
        self.spin_precharge.setSuffix(" bar")
        self.spin_precharge.valueChanged.connect(self._on_param_changed)
        form.addRow("Pré-charge:", self.spin_precharge)

        self.spin_pmax = QDoubleSpinBox()
        self.spin_pmax.setRange(1, 40)
        self.spin_pmax.setValue(10)
        self.spin_pmax.setSuffix(" bar")
        form.addRow("P max:", self.spin_pmax)

        self.spin_pmin = QDoubleSpinBox()
        self.spin_pmin.setRange(0.5, 10)
        self.spin_pmin.setValue(3.0)
        self.spin_pmin.setSuffix(" bar")
        form.addRow("P min:", self.spin_pmin)

        self.spin_elevation = QDoubleSpinBox()
        self.spin_elevation.setRange(-500, 5000)
        self.spin_elevation.setValue(130)
        self.spin_elevation.setSuffix(" m")
        form.addRow("Cote installation:", self.spin_elevation)

        self.spin_polytropic = QDoubleSpinBox()
        self.spin_polytropic.setRange(1.0, 1.4)
        self.spin_polytropic.setValue(1.4)
        self.spin_polytropic.setDecimals(2)
        self.spin_polytropic.setSingleStep(0.1)
        form.addRow("Indice polytrope n:", self.spin_polytropic)

        grp_tank.setLayout(form)
        layout.addWidget(grp_tank)

        grp_info = QGroupBox("Informations")
        info_layout = QVBoxLayout()
        self.lbl_info = QLabel("Volume mobilisable: -- L")
        info_layout.addWidget(self.lbl_info)
        grp_info.setLayout(info_layout)
        layout.addWidget(grp_info)

        layout.addStretch()
        self._on_tank_changed()

    def _on_tank_changed(self):
        data = self.combo_tank.currentData()
        if data:
            self.spin_precharge.setValue(data["pre"])
            self.spin_pmax.setValue(data["pmax"])
            self.spin_pmin.setValue(data["pmin"])
            self._update_info()

    def _on_param_changed(self):
        self._update_info()

    def _update_info(self):
        data = self.combo_tank.currentData()
        if not data:
            return
        vol = data["vol"]
        pre = self.spin_precharge.value()
        pmin = self.spin_pmin.value()
        n = self.spin_polytropic.value()
        vol_mobil = vol * (1 - (pmin / pre) ** (1/n))
        self.lbl_info.setText(
            f"Volume mobilisable: {vol_mobil * 1000:.0f} L\n"
            f"Volume air initial: {data['air'] * 1000:.0f} L\n"
            f"DN raccordement: DN{data['dn']}"
        )

    def get_params(self) -> dict:
        data = self.combo_tank.currentData()
        return {
            "volume_total_m3": data["vol"],
            "volume_air_initial_m3": data["air"],
            "precharge_bar": self.spin_precharge.value(),
            "max_pressure_bar": self.spin_pmax.value(),
            "min_pressure_bar": self.spin_pmin.value(),
            "elevation_m": self.spin_elevation.value(),
            "orifice_dn_mm": data["dn"],
            "polytropic_index": self.spin_polytropic.value(),
        }

    def reset(self):
        self.combo_tank.setCurrentIndex(0)
        self.spin_precharge.setValue(2.0)
        self.spin_pmax.setValue(10)
        self.spin_pmin.setValue(3.0)
        self.spin_elevation.setValue(130)
        self.spin_polytropic.setValue(1.4)
        self._on_tank_changed()

    def set_params(self, params: dict):
        vol = params.get("volume_total_m3", 0.5)
        for i in range(self.combo_tank.count()):
            data = self.combo_tank.itemData(i)
            if data and abs(data["vol"] - vol) < 0.001:
                self.combo_tank.setCurrentIndex(i)
                break

        self.spin_precharge.setValue(params.get("precharge_bar", 2.0))
        self.spin_pmax.setValue(params.get("max_pressure_bar", 10))
        self.spin_pmin.setValue(params.get("min_pressure_bar", 3.0))
        self.spin_elevation.setValue(params.get("elevation_m", 130))
        self.spin_polytropic.setValue(params.get("polytropic_index", 1.4))
        self._on_tank_changed()
