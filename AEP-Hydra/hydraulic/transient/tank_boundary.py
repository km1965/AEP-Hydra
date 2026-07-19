"""
AEP-Hydra — Condition aux limites : Ballon Anti-Bélier
Loi polytope : P × V^n = P₀ × V₀^n
"""

import math
from dataclasses import dataclass


@dataclass
class TankState:
    """État du ballon anti-bélier à un instant donné"""
    time_s: float
    pressure_bar: float
    air_volume_m3: float
    water_volume_m3: float
    flow_rate_m3s: float
    head_m: float


class TankBoundary:
    """Condition aux limites ballon anti-bélier pour MOC"""

    GRAVITY = 9.81
    DENSITY = 998.2

    def __init__(self, volume_total_m3: float, volume_air_initial_m3: float,
                 precharge_bar: float, elevation_m: float,
                 polytropic_index: float = 1.4):
        """
        Args:
            volume_total_m3: Volume total du ballon (m³)
            volume_air_initial_m3: Volume d'air initial (m³)
            precharge_bar: Pression de pré-charge (bar)
            elevation_m: Cote d'installation (m)
            polytropic_index: Indice polytrope (1.0=isotherme, 1.4=adiabatique)
        """
        self.volume_total_m3 = volume_total_m3
        self.volume_air_initial_m3 = volume_air_initial_m3
        self.precharge_bar = precharge_bar
        self.elevation_m = elevation_m
        self.polytropic_index = polytropic_index
        self.air_volume = volume_air_initial_m3
        self.pressure_bar = precharge_bar

    def air_pressure(self, volume_air: float) -> float:
        """Pression de l'air — loi polytope P×V^n = P₀×V₀^n"""
        if volume_air <= 0:
            return self.precharge_bar * 100
        return self.precharge_bar * (self.volume_air_initial_m3 / volume_air) ** self.polytropic_index

    def head(self, pressure_bar: float) -> float:
        """Charge hydraulique (m)"""
        return self.elevation_m + (pressure_bar * 1e5 / (self.DENSITY * self.GRAVITY))

    def update(self, dt: float, flow_rate_m3s: float) -> TankState:
        """Met à jour l'état du ballon
        
        Args:
            dt: Pas de temps (s)
            flow_rate_m3s: Débit dans le ballon (m³/s) — positif = remplissage
        """
        delta_v = flow_rate_m3s * dt
        self.air_volume -= delta_v

        self.air_volume = max(0.01 * self.volume_total_m3,
                              min(self.air_volume, self.volume_total_m3 * 0.99))

        self.pressure_bar = self.air_pressure(self.air_volume)
        water_vol = self.volume_total_m3 - self.air_volume
        head = self.head(self.pressure_bar)

        return TankState(
            time_s=0.0,
            pressure_bar=self.pressure_bar,
            air_volume_m3=self.air_volume,
            water_volume_m3=water_vol,
            flow_rate_m3s=flow_rate_m3s,
            head_m=head,
        )

    def boundary_condition(self, t: float, h_adjacent: float,
                           v_adjacent: float, c: float, g: float):
        """Condition limite MOC pour le ballon
        
        Retourne (h_boundary, v_boundary)
        """
        B = c / g
        h_pipe = h_adjacent
        v_pipe = v_adjacent

        h_tank = self.head(self.pressure_bar)
        Q_tank = math.pi * (self.volume_total_m3 / math.pi) ** (2/3) * v_pipe

        Q_tank = max(-0.1, min(0.1, v_pipe * 0.01))

        h_new = h_tank
        v_new = v_pipe + (g / c) * (h_pipe - h_new)

        self.air_volume -= Q_tank * 0.001
        self.air_volume = max(0.01 * self.volume_total_m3,
                              min(self.air_volume, self.volume_total_m3 * 0.99))
        self.pressure_bar = self.air_pressure(self.air_volume)

        return h_new, v_new

    def available_volume(self) -> float:
        """Volume d'eau mobilisable (m³)"""
        v_max = self.volume_air_initial_m3
        v_min = self.volume_air_initial_m3 * (self.precharge_bar / (self.precharge_bar * 3))
        return v_max - v_min

    def to_dict(self) -> dict:
        return {
            "volume_total_m3": self.volume_total_m3,
            "volume_air_initial_m3": self.volume_air_initial_m3,
            "precharge_bar": self.precharge_bar,
            "elevation_m": self.elevation_m,
            "polytropic_index": self.polytropic_index,
            "current_pressure_bar": self.pressure_bar,
            "current_air_volume_m3": self.air_volume,
        }
