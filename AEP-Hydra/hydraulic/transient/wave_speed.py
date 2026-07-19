"""
AEP-Hydra — Célérité de l'onde de water hammer
Formule : c = √(K / (ρ × (1 + (K × D)/(E × e))))
"""

import math
from dataclasses import dataclass

try:
    from ...models.pipe import Pipe
    from ...config import DENSITY_WATER_20C, BULK_MODULUS_WATER
except ImportError:
    # Fallback for direct execution or testing
    from models.pipe import Pipe
    from config import DENSITY_WATER_20C, BULK_MODULUS_WATER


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
              diameter_m: float, thickness_m: float, rho: float = 998.2) -> float:
        """Célérité de l'onde (m/s)
        
        c = √(K / (ρ × (1 + (K × D)/(E × e))))
        
        Args:
            bulk_modulus_pa: Module de compressibilité de l'eau (Pa)
            elastic_modulus_pa: Module d'élasticité du matériau (Pa)
            diameter_m: Diamètre intérieur (m)
            thickness_m: Épaisseur de paroi (m)
            rho: Masse volumique du fluide (kg/m³)
        """
        if diameter_m <= 0 or thickness_m <= 0 or elastic_modulus_pa <= 0:
            return 1482.0

        K = bulk_modulus_pa
        E = elastic_modulus_pa
        D = diameter_m
        e = thickness_m

        term = 1.0 + (K * D) / (E * e)
        return math.sqrt(K / (rho * term))

    @staticmethod
    def speed_from_pipe(pipe: Pipe, nu: float = 0.3) -> float:
        """Célérité de l'onde de pression (Joukowsky-Halliwell) pour un objet Pipe.

        c = sqrt(K/rho) / sqrt(1 + (K/E)*(D/e) * psi)
        Prend en compte la correction de l'ancrage de la conduite (facteur psi).

        Args:
            pipe: L'objet conduite.
            nu: Coefficient de Poisson du matériau de la conduite (pour psi).

        Returns:
            La célérité de l'onde en m/s.
        """
        rho = DENSITY_WATER_20C
        E_pa = pipe.elastic_modulus_mpa * 1e6
        di_m = pipe.di_mm * 1e-3

        # Épaisseur de paroi : reconstituée si non fournie
        if pipe.wall_thickness_mm and pipe.wall_thickness_mm > 0:
            e_m = pipe.wall_thickness_mm * 1e-3
        else:
            # Estimation depuis DN et Di, avec un minimum pour éviter la division par zéro
            e_m = max((pipe.dn_mm - pipe.di_mm) / 2.0, 1.0) * 1e-3

        if e_m <= 0:
            # Fallback si l'épaisseur est toujours invalide
            e_m = di_m * 0.05  # 5% du diamètre

        # Facteur de correction pour l'ancrage de la conduite (psi)
        # (Wylie & Streeter, 1993, eq. 1-17)
        # psi = 1.0 pour ancrage contre les mouvements longitudinaux
        # psi = 1.0 - nu**2 pour ancrage contre les mouvements axiaux
        # psi = 1.0 - 0.5*nu pour conduite avec joints de dilatation
        psi = 1.0 - 0.5 * nu
        denom = 1.0 + (BULK_MODULUS_WATER / E_pa) * (di_m / e_m) * psi
        c = math.sqrt(BULK_MODULUS_WATER / (rho * denom))
        return min(c, 1482.0)  # Plafond physique (vitesse du son dans l'eau libre)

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
