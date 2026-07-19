"""
AEP-Hydra — Modèle Ballon Anti-Bélier (Hydropneumatique)
"""

import math
from dataclasses import dataclass


@dataclass
class HydropneumaticTank:
    """Ballon anti-bélier (tank hydropneumatique)"""

    id: str
    name: str
    volume_total_m3: float
    volume_air_initial_m3: float
    precharge_bar: float
    max_pressure_bar: float
    min_pressure_bar: float
    elevation_m: float
    orifice_dn_mm: float
    polytropic_index: float = 1.4

    def air_pressure(self, volume_air: float) -> float:
        """Pression de l'air (bar) — loi polytope P×V^n = P₀×V₀^n"""
        if volume_air <= 0:
            return self.max_pressure_bar
        return self.precharge_bar * (self.volume_air_initial_m3 / volume_air) ** self.polytropic_index

    def air_volume(self, pressure_bar: float) -> float:
        """Volume d'air pour une pression donnée (m³)"""
        if pressure_bar <= 0:
            return self.volume_total_m3
        return self.volume_air_initial_m3 * (self.precharge_bar / pressure_bar) ** (1 / self.polytropic_index)

    def available_volume_m3(self) -> float:
        """Volume d'eau mobilisable (m³)"""
        v_air_max = self.air_volume(self.min_pressure_bar)
        v_air_min = self.air_volume(self.max_pressure_bar)
        return v_air_max - v_air_min

    def water_volume(self, pressure_bar: float) -> float:
        """Volume d'eau dans le ballon (m³)"""
        v_air = self.air_volume(pressure_bar)
        return self.volume_total_m3 - v_air

    def time_to_empty(self, flow_rate_m3s: float) -> float:
        """Temps de vidange (s)"""
        if flow_rate_m3s <= 0:
            return float('inf')
        return self.available_volume_m3() / flow_rate_m3s

    def pressure_ratio(self) -> float:
        """Ratio P_max / P_min"""
        if self.min_pressure_bar <= 0:
            return 1.0
        return self.max_pressure_bar / self.min_pressure_bar

    def initial_air_fraction(self) -> float:
        """Fraction d'air initiale"""
        if self.volume_total_m3 <= 0:
            return 0.0
        return self.volume_air_initial_m3 / self.volume_total_m3

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "volume_total_m3": self.volume_total_m3,
            "volume_air_initial_m3": self.volume_air_initial_m3,
            "precharge_bar": self.precharge_bar,
            "max_pressure_bar": self.max_pressure_bar,
            "min_pressure_bar": self.min_pressure_bar,
            "elevation_m": self.elevation_m,
            "orifice_dn_mm": self.orifice_dn_mm,
            "polytropic_index": self.polytropic_index,
        }

    @classmethod
    def from_tank_spec(cls, spec, elevation_m: float = 0.0, name: str = None):
        """Crée un ballon à partir des spécifications du catalogue"""
        if name is None:
            name = f"Ballon {int(spec.volume_total_l)}L"
        return cls(
            id=f"tank_{int(spec.volume_total_l)}",
            name=name,
            volume_total_m3=spec.volume_total_m3,
            volume_air_initial_m3=spec.volume_air_initial_m3,
            precharge_bar=spec.precharge_bar,
            max_pressure_bar=spec.pression_max_bar,
            min_pressure_bar=spec.pression_min_bar,
            elevation_m=elevation_m,
            orifice_dn_mm=spec.orifice_dn_mm,
            polytropic_index=1.4,
        )
