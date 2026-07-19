"""
AEP-Hydra — Modèle Vanne
"""

from dataclasses import dataclass


def _import_config():
    try:
        import config
        return config
    except ImportError:
        from .. import config
        return config


@dataclass
class Valve:
    """Vanne de conduite AEP"""

    id: str
    type: str
    kv: float
    closure_time_s: float = 5.0
    closure_type: str = "lineaire"
    position_open: float = 1.0

    def tau(self, time_s: float) -> float:
        """Facteur d'ouverture τ(t) ∈ [0, 1]"""
        if self.closure_time_s <= 0:
            return 0.0
        t_ratio = time_s / self.closure_time_s
        if t_ratio >= 1.0:
            return 0.0
        if t_ratio <= 0.0:
            return 1.0
        if self.closure_type == "rapide":
            return 1.0 - t_ratio ** 2
        elif self.closure_type == "lente":
            return (1.0 - t_ratio) ** 2
        else:
            return 1.0 - t_ratio

    def head_loss(self, flow_rate_m3s: float, area_pipe_m2: float) -> float:
        """Perte de charge à travers la vanne (m)"""
        cfg = _import_config()
        if self.position_open <= 0 or area_pipe_m2 <= 0:
            return 0.0
        k_valve = self.kv / (self.position_open ** 2 + 0.001)
        velocity = flow_rate_m3s / area_pipe_m2
        return k_valve * velocity ** 2 / (2 * cfg.GRAVITY)

    def effective_area(self, area_pipe_m2: float) -> float:
        """Section effective de la vanne (m²)"""
        return area_pipe_m2 * self.position_open

    def flow_coefficient(self) -> float:
        """Coefficient de débit Kv"""
        return self.kv

    @property
    def is_open(self) -> bool:
        return self.position_open >= 0.99

    @property
    def is_closed(self) -> bool:
        return self.position_open <= 0.01

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "type": self.type,
            "kv": self.kv,
            "closure_time_s": self.closure_time_s,
            "closure_type": self.closure_type,
            "position_open": self.position_open,
        }
