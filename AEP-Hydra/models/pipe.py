"""
AEP-Hydra — Modèle Conduite de refoulement
"""

import math
from dataclasses import dataclass, field


def _import_config():
    try:
        import config
        return config
    except ImportError:
        from .. import config
        return config


def _import_water():
    try:
        from database.water_properties import WaterProperties
        return WaterProperties
    except ImportError:
        from ..database.water_properties import WaterProperties
        return WaterProperties


@dataclass
class Pipe:
    """Conduite de refoulement AEP"""

    id: str
    length_m: float
    dn_mm: float
    di_mm: float
    material: str
    c_hazen_williams: float
    roughness_epsilon_mm: float
    elastic_modulus_mpa: float
    elevation_start_m: float = 0.0
    elevation_end_m: float = 0.0
    flow_rate_m3s: float = 0.0
    pressure_start_bar: float = 0.0
    wall_thickness_mm: float = 0.0

    @property
    def area_m2(self) -> float:
        di_m = self.di_mm * 1e-3
        return math.pi * di_m ** 2 / 4.0

    @property
    def internal_diameter_m(self) -> float:
        return self.di_mm * 1e-3

    @property
    def velocity_ms(self) -> float:
        if self.area_m2 > 0:
            return self.flow_rate_m3s / self.area_m2
        return 0.0

    @property
    def elevation_delta_m(self) -> float:
        return self.elevation_start_m - self.elevation_end_m

    @property
    def reynolds_number(self) -> float:
        WaterProperties = _import_water()
        water = WaterProperties.interpolate(20.0)
        if water.kinematic_viscosity_m2_s > 0:
            return self.velocity_ms * self.internal_diameter_m / water.kinematic_viscosity_m2_s
        return 0.0

    def head_loss_hazen_williams(self) -> float:
        cfg = _import_config()
        if self.flow_rate_m3s <= 0:
            return 0.0
        di_m = self.internal_diameter_m
        num = cfg.HW_COEFFICIENT * self.length_m * self.flow_rate_m3s ** cfg.HW_EXPONENT_Q
        den = self.c_hazen_williams ** cfg.HW_EXPONENT_Q * di_m ** cfg.HW_EXPONENT_D
        return num / den

    def head_loss_darcy_weisbach(self, friction_factor: float = None) -> float:
        cfg = _import_config()
        if self.flow_rate_m3s <= 0 or self.velocity_ms <= 0:
            return 0.0
        if friction_factor is None:
            friction_factor = self._swamee_jain_friction()
        return friction_factor * (self.length_m / self.internal_diameter_m) * (self.velocity_ms ** 2) / (2 * cfg.GRAVITY)

    def _swamee_jain_friction(self) -> float:
        re = self.reynolds_number
        if re <= 0:
            return 0.02
        eps_m = self.roughness_epsilon_mm * 1e-3
        d_m = self.internal_diameter_m
        log_term = eps_m / (3.7 * d_m) + 5.74 / (re ** 0.9)
        if log_term <= 0:
            return 0.02
        return 0.25 / (math.log10(log_term) ** 2)

    def head_loss_singularity(self, k: float) -> float:
        cfg = _import_config()
        return k * self.velocity_ms ** 2 / (2 * cfg.GRAVITY)

    def velocity_head(self) -> float:
        cfg = _import_config()
        return self.velocity_ms ** 2 / (2 * cfg.GRAVITY)

    def pressure_at_distance(self, x: float, method: str = "HW") -> float:
        cfg = _import_config()
        if x <= 0:
            return self.pressure_start_bar
        ratio = x / self.length_m
        total_hl = self.head_loss_hazen_williams() if method == "HW" else self.head_loss_darcy_weisbach()
        hl_at_x = total_hl * ratio
        z_at_x = self.elevation_start_m + ratio * (self.elevation_end_m - self.elevation_start_m)
        h_gl = (self.pressure_start_bar * cfg.BAR_TO_PA / (998.2 * cfg.GRAVITY)) + self.elevation_start_m + self.velocity_head()
        p_at_x = (h_gl - hl_at_x - z_at_x - self.velocity_head()) * 998.2 * cfg.GRAVITY / cfg.BAR_TO_PA
        return max(p_at_x, 0.0)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "length_m": self.length_m,
            "dn_mm": self.dn_mm,
            "di_mm": self.di_mm,
            "material": self.material,
            "c_hazen_williams": self.c_hazen_williams,
            "roughness_epsilon_mm": self.roughness_epsilon_mm,
            "elastic_modulus_mpa": self.elastic_modulus_mpa,
            "elevation_start_m": self.elevation_start_m,
            "elevation_end_m": self.elevation_end_m,
            "flow_rate_m3s": self.flow_rate_m3s,
            "pressure_start_bar": self.pressure_start_bar,
            "velocity_ms": self.velocity_ms,
            "reynolds_number": self.reynolds_number,
        }
