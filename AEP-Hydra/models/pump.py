"""
AEP-Hydra — Modèle Pompe
"""

from dataclasses import dataclass, field
from typing import Dict


def _import_config():
    try:
        import config
        return config
    except ImportError:
        from .. import config
        return config


@dataclass
class Pump:
    """Pompe de station de pompage"""

    id: str
    name: str
    h0_m: float
    coefficient_a: float
    q_max_m3s: float
    h_max_m: float
    power_kw: float
    speed_rpm: float
    efficiency_curve: Dict[float, float] = field(default_factory=dict)

    def head(self, flow_rate_m3s: float) -> float:
        """Hauteur manométrique H(Q) = H0 - A×Q²"""
        return self.h0_m - self.coefficient_a * flow_rate_m3s ** 2

    def efficiency(self, flow_rate_m3s: float) -> float:
        """Rendement pour un débit donné"""
        if not self.efficiency_curve:
            return 0.75
        q_list = sorted(self.efficiency_curve.keys())
        if flow_rate_m3s <= q_list[0]:
            return self.efficiency_curve[q_list[0]]
        if flow_rate_m3s >= q_list[-1]:
            return self.efficiency_curve[q_list[-1]]
        for i in range(len(q_list) - 1):
            if q_list[i] <= flow_rate_m3s <= q_list[i + 1]:
                t = (flow_rate_m3s - q_list[i]) / (q_list[i + 1] - q_list[i])
                e1 = self.efficiency_curve[q_list[i]]
                e2 = self.efficiency_curve[q_list[i + 1]]
                return e1 + t * (e2 - e1)
        return 0.75

    def power_consumed_kw(self, flow_rate_m3s: float) -> float:
        """Puissance consommée (kW)"""
        cfg = _import_config()
        eta = self.efficiency(flow_rate_m3s)
        if eta <= 0:
            return 0.0
        h = self.head(flow_rate_m3s)
        return cfg.DENSITY_WATER_20C * cfg.GRAVITY * flow_rate_m3s * h / (1000 * eta)

    def operating_point(self, system_head_curve) -> float:
        """Point de fonctionnement = intersection courbe pompe / courbe système"""
        from scipy.optimize import brentq
        def residual(q):
            return self.head(q) - system_head_curve(q)
        try:
            return brentq(residual, 0.001, self.q_max_m3s)
        except ValueError:
            return self.q_max_m3s * 0.5

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "h0_m": self.h0_m,
            "coefficient_a": self.coefficient_a,
            "q_max_m3s": self.q_max_m3s,
            "h_max_m": self.h_max_m,
            "power_kw": self.power_kw,
            "speed_rpm": self.speed_rpm,
        }
