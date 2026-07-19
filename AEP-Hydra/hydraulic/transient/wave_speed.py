"""
AEP-Hydra — Célérité de l'onde de water hammer
Formule : c = √(K / (ρ × (1 + (K × D)/(E × e))))
"""

import math
from dataclasses import dataclass


@dataclass
class WaveSpeedResult:
    """Résultat du calcul de célérité"""
    wave_speed_ms: float
    bulk_modulus_pa: float
    elastic_modulus_pa: float
    diameter_m: float
    thickness_m: float
    material: str


class WaveSpeed:
    """Calcul de la célérité de l'onde hydraulique"""

    @staticmethod
    def speed(bulk_modulus_pa: float, elastic_modulus_pa: float,
              diameter_m: float, thickness_m: float) -> float:
        """Célérité de l'onde (m/s)
        
        c = √(K / (ρ × (1 + (K × D)/(E × e))))
        
        Args:
            bulk_modulus_pa: Module de compressibilité de l'eau (Pa)
            elastic_modulus_pa: Module d'élasticité du matériau (Pa)
            diameter_m: Diamètre intérieur (m)
            thickness_m: Épaisseur de paroi (m)
        """
        if diameter_m <= 0 or thickness_m <= 0 or elastic_modulus_pa <= 0:
            return 1482.0

        K = bulk_modulus_pa
        E = elastic_modulus_pa
        D = diameter_m
        e = thickness_m
        rho = 998.2

        term = 1.0 + (K * D) / (E * e)
        return math.sqrt(K / (rho * term))

    @staticmethod
    def speed_from_material(diameter_m: float, thickness_m: float,
                            elastic_modulus_mpa: float,
                            bulk_modulus_gpa: float = 2.19) -> float:
        """Célérité à partir des données material"""
        K_pa = bulk_modulus_gpa * 1e9
        E_pa = elastic_modulus_mpa * 1e6
        return WaveSpeed.speed(K_pa, E_pa, diameter_m, thickness_m)

    @staticmethod
    def speed_steel(diameter_m: float, thickness_m: float) -> float:
        """Célérité pour conduite en acier"""
        return WaveSpeed.speed_from_material(diameter_m, thickness_m, 210000)

    @staticmethod
    def speed_pehd(diameter_m: float, thickness_m: float) -> float:
        """Célérité pour conduite en PEHD"""
        return WaveSpeed.speed_from_material(diameter_m, thickness_m, 800)

    @staticmethod
    def speed_cast_iron(diameter_m: float, thickness_m: float) -> float:
        """Célérité pour conduite en fonte ductile"""
        return WaveSpeed.speed_from_material(diameter_m, thickness_m, 170000)

    @staticmethod
    def speed_pvc(diameter_m: float, thickness_m: float) -> float:
        """Célérité pour conduite en PVC"""
        return WaveSpeed.speed_from_material(diameter_m, thickness_m, 3000)

    @staticmethod
    def speed_prv(diameter_m: float, thickness_m: float) -> float:
        """Célérité pour conduite en PRV"""
        return WaveSpeed.speed_from_material(diameter_m, thickness_m, 3500)

    @staticmethod
    def compute(diameter_m: float, thickness_m: float,
                elastic_modulus_mpa: float, material: str = "") -> WaveSpeedResult:
        """Calcul complet de la célérité"""
        c = WaveSpeed.speed_from_material(diameter_m, thickness_m, elastic_modulus_mpa)
        return WaveSpeedResult(
            wave_speed_ms=c,
            bulk_modulus_pa=2.19e9,
            elastic_modulus_pa=elastic_modulus_mpa * 1e6,
            diameter_m=diameter_m,
            thickness_m=thickness_m,
            material=material,
        )

    @staticmethod
    def typical_values() -> dict:
        """Valeurs typiques de célérité par matériau"""
        return {
            "Acier soudé": (1000, 1200),
            "PEHD": (300, 400),
            "Fonte ductile": (1000, 1100),
            "PVC-U": (300, 500),
            "PVC-O": (350, 500),
            "PRV": (350, 500),
            "Béton précontraint": (900, 1000),
        }

    @staticmethod
    def courant_condition(celerity_ms: float, delta_x_m: float) -> float:
        """Pas de temps Critique (condition de Courant CFL)
        
        Δt = Δx / c
        """
        if celerity_ms <= 0:
            return 0.0
        return delta_x_m / celerity_ms
