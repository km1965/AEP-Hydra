"""
AEP-Hydra — Catalogue des ballons anti-bélier (hydropneumatiques)
Données normalisées : volumes, pré-charge, pressions, DN raccordement
"""

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class TankSpec:
    """Spécification d'un ballon anti-bélier"""
    volume_total_l: float
    volume_air_initial_l: float
    precharge_bar: float
    pression_max_bar: float
    pression_min_bar: float
    orifice_dn_mm: float
    type_membrane: str
    hauteur_m: float
    weight_kg: float

    @property
    def volume_total_m3(self) -> float:
        return self.volume_total_l / 1000.0

    @property
    def volume_air_initial_m3(self) -> float:
        return self.volume_air_initial_l / 1000.0

    @property
    def available_volume_m3(self) -> float:
        """Volume d'eau mobilisable"""
        return self.volume_total_m3 - self.volume_air_initial_l * self.pression_min_bar / self.pression_max_bar / 1000.0


class TankCatalog:
    """Catalogue des ballons anti-bélier — données de référence"""

    @staticmethod
    def get_all() -> List[TankSpec]:
        return [
            TankSpec(
                volume_total_l=25, volume_air_initial_l=12.5,
                precharge_bar=1.0, pression_max_bar=10, pression_min_bar=1.5,
                orifice_dn_mm=32, type_membrane="membrane",
                hauteur_m=0.45, weight_kg=3.5,
            ),
            TankSpec(
                volume_total_l=50, volume_air_initial_l=25,
                precharge_bar=1.5, pression_max_bar=10, pression_min_bar=2.0,
                orifice_dn_mm=32, type_membrane="membrane",
                hauteur_m=0.55, weight_kg=5.0,
            ),
            TankSpec(
                volume_total_l=100, volume_air_initial_l=50,
                precharge_bar=1.5, pression_max_bar=10, pression_min_bar=2.0,
                orifice_dn_mm=40, type_membrane="membrane",
                hauteur_m=0.70, weight_kg=8.0,
            ),
            TankSpec(
                volume_total_l=200, volume_air_initial_l=100,
                precharge_bar=2.0, pression_max_bar=10, pression_min_bar=2.5,
                orifice_dn_mm=50, type_membrane="membrane",
                hauteur_m=0.85, weight_kg=12.0,
            ),
            TankSpec(
                volume_total_l=300, volume_air_initial_l=150,
                precharge_bar=2.0, pression_max_bar=10, pression_min_bar=3.0,
                orifice_dn_mm=50, type_membrane="membrane",
                hauteur_m=1.00, weight_kg=16.0,
            ),
            TankSpec(
                volume_total_l=500, volume_air_initial_l=250,
                precharge_bar=2.0, pression_max_bar=10, pression_min_bar=3.0,
                orifice_dn_mm=63, type_membrane="membrane",
                hauteur_m=1.20, weight_kg=22.0,
            ),
            TankSpec(
                volume_total_l=750, volume_air_initial_l=375,
                precharge_bar=2.0, pression_max_bar=10, pression_min_bar=3.0,
                orifice_dn_mm=80, type_membrane="membrane",
                hauteur_m=1.40, weight_kg=30.0,
            ),
            TankSpec(
                volume_total_l=1000, volume_air_initial_l=500,
                precharge_bar=2.0, pression_max_bar=16, pression_min_bar=3.0,
                orifice_dn_mm=100, type_membrane="membrane",
                hauteur_m=1.60, weight_kg=40.0,
            ),
            TankSpec(
                volume_total_l=1500, volume_air_initial_l=750,
                precharge_bar=2.0, pression_max_bar=16, pression_min_bar=3.0,
                orifice_dn_mm=100, type_membrane="membrane",
                hauteur_m=1.85, weight_kg=55.0,
            ),
            TankSpec(
                volume_total_l=2000, volume_air_initial_l=1000,
                precharge_bar=2.0, pression_max_bar=16, pression_min_bar=3.0,
                orifice_dn_mm=100, type_membrane="vessie",
                hauteur_m=2.10, weight_kg=70.0,
            ),
            TankSpec(
                volume_total_l=3000, volume_air_initial_l=1500,
                precharge_bar=2.5, pression_max_bar=16, pression_min_bar=4.0,
                orifice_dn_mm=150, type_membrane="vessie",
                hauteur_m=2.40, weight_kg=100.0,
            ),
            TankSpec(
                volume_total_l=5000, volume_air_initial_l=2500,
                precharge_bar=2.5, pression_max_bar=16, pression_min_bar=4.0,
                orifice_dn_mm=150, type_membrane="vessie",
                hauteur_m=2.80, weight_kg=150.0,
            ),
        ]

    @staticmethod
    def get_by_volume(volume_l: float) -> Optional[TankSpec]:
        """Recherche par volume nominal"""
        for t in TankCatalog.get_all():
            if abs(t.volume_total_l - volume_l) < 0.01:
                return t
        return None

    @staticmethod
    def get_volumes() -> List[float]:
        """Liste des volumes disponibles (L)"""
        return [t.volume_total_l for t in TankCatalog.get_all()]
