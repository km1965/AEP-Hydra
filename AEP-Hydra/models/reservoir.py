"""
AEP-Hydra — Modèle Réservoir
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
class Reservoir:
    """Réservoir de distribution AEP"""

    id: str
    name: str
    elevation_m: float
    water_level_m: float
    volume_m3: float
    pressure_bar: float = 0.0

    @property
    def hydraulic_head(self) -> float:
        """Charge hydraulique totale (m)"""
        cfg = _import_config()
        return self.elevation_m + (self.pressure_bar * cfg.BAR_TO_PA / (cfg.DENSITY_WATER_20C * cfg.GRAVITY))

    @property
    def surface_elevation(self) -> float:
        """Cote de surface libre (m)"""
        return self.elevation_m + self.water_level_m

    def is_empty(self) -> bool:
        return self.volume_m3 <= 0.0

    def is_full(self, max_volume_m3: float) -> bool:
        return self.volume_m3 >= max_volume_m3

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "elevation_m": self.elevation_m,
            "water_level_m": self.water_level_m,
            "volume_m3": self.volume_m3,
            "pressure_bar": self.pressure_bar,
        }
