"""
AEP-Hydra — Catalogue des conduites AEP
Données Normalisées : DN, épaisseurs, coefficients
"""

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class PipeSpec:
    """Spécification normalisée d'une conduite AEP"""
    dn_mm: float
    dext_mm: float
    e_mm: float
    di_calc_mm: float
    material: str
    pn_bar: float
    c_hazen_williams: float
    roughness_epsilon_mm: float
    elastic_modulus_mpa: float
    weight_kg_m: float
    cost_eur_m: float

    @property
    def area_m2(self) -> float:
        """Section intérieure (m²)"""
        import math
        di_m = self.di_calc_mm * 1e-3
        return math.pi * di_m ** 2 / 4.0

    @property
    def internal_diameter_m(self) -> float:
        return self.di_calc_mm * 1e-3

    @property
    def external_diameter_m(self) -> float:
        return self.dext_mm * 1e-3

    @property
    def thickness_m(self) -> float:
        return self.e_mm * 1e-3


class PipeCatalog:
    """Catalogue des conduites AEP — données normalisées"""

    @staticmethod
    def get_all() -> List[PipeSpec]:
        """Retourne toutes les conduites du catalogue"""
        return (
            PipeCatalog._acier_soude()
            + PipeCatalog._pehd()
            + PipeCatalog._fonte_ductile()
            + PipeCatalog._pvc_u()
            + PipeCatalog._prv()
        )

    @staticmethod
    def get_by_material(material: str) -> List[PipeSpec]:
        """Filtre par matériau"""
        return [p for p in PipeCatalog.get_all() if p.material == material]

    @staticmethod
    def get_by_dn(dn_mm: float) -> List[PipeSpec]:
        """Filtre par diamètre nominal"""
        return [p for p in PipeCatalog.get_all() if p.dn_mm == dn_mm]

    @staticmethod
    def find(dn_mm: float, material: str) -> Optional[PipeSpec]:
        """Recherche par DN et matériau"""
        for p in PipeCatalog.get_all():
            if p.dn_mm == dn_mm and p.material == material:
                return p
        return None

    @staticmethod
    def _acier_soude() -> List[PipeSpec]:
        """Acier soudé — conformité NF EN 10255 / ISO 65"""
        data = [
            # (DN, Dext, e, di, PN, C_HW, epsilon, E, poids, coût)
            (100, 114.3, 4.0, 106.3, 16, 130, 0.045, 210000, 10.8, 25),
            (150, 165.1, 5.0, 155.1, 16, 130, 0.045, 210000, 19.3, 35),
            (200, 219.1, 6.3, 206.5, 16, 130, 0.045, 210000, 32.6, 50),
            (250, 273.0, 6.3, 260.4, 16, 130, 0.045, 210000, 41.1, 65),
            (300, 323.9, 7.1, 309.7, 16, 130, 0.045, 210000, 55.2, 80),
            (350, 355.6, 8.0, 339.6, 16, 130, 0.045, 210000, 68.6, 95),
            (400, 406.4, 8.8, 388.8, 16, 130, 0.045, 210000, 86.1, 115),
            (450, 457.2, 10.0, 437.2, 16, 130, 0.045, 210000, 110.0, 140),
            (500, 508.0, 10.0, 488.0, 16, 130, 0.045, 210000, 122.0, 160),
            (600, 609.6, 10.0, 589.6, 16, 130, 0.045, 210000, 147.0, 200),
            (700, 711.2, 10.0, 691.2, 16, 130, 0.045, 210000, 172.0, 250),
            (800, 812.8, 10.0, 792.8, 16, 130, 0.045, 210000, 197.0, 300),
            (900, 914.4, 10.0, 894.4, 10, 130, 0.045, 210000, 222.0, 360),
            (1000, 1016.0, 10.0, 996.0, 10, 130, 0.045, 210000, 247.0, 420),
        ]
        return [
            PipeSpec(
                dn_mm=d[0], dext_mm=d[1], e_mm=d[2], di_calc_mm=d[3],
                material="Acier soudé", pn_bar=d[4], c_hazen_williams=d[5],
                roughness_epsilon_mm=d[6], elastic_modulus_mpa=d[7],
                weight_kg_m=d[8], cost_eur_m=d[9],
            )
            for d in data
        ]

    @staticmethod
    def _pehd() -> List[PipeSpec]:
        """PEHD — Polyéthylène Haute Densité — conformité NF EN 12200 / ISO 4427"""
        data = [
            (63, 63.0, 5.8, 51.4, 16, 140, 0.007, 800, 1.7, 8),
            (90, 90.0, 7.2, 75.6, 16, 140, 0.007, 800, 3.0, 12),
            (110, 110.0, 8.1, 93.8, 16, 140, 0.007, 800, 4.1, 16),
            (125, 125.0, 9.2, 106.6, 16, 140, 0.007, 800, 5.3, 20),
            (160, 160.0, 11.8, 136.4, 16, 140, 0.007, 800, 8.6, 28),
            (200, 200.0, 14.7, 170.6, 16, 140, 0.007, 800, 13.4, 38),
            (225, 225.0, 16.6, 191.8, 16, 140, 0.007, 800, 17.0, 48),
            (250, 250.0, 18.4, 213.2, 16, 140, 0.007, 800, 20.9, 58),
            (315, 315.0, 23.2, 268.6, 16, 140, 0.007, 800, 33.3, 85),
            (355, 355.0, 26.1, 302.8, 16, 140, 0.007, 800, 42.2, 105),
            (400, 400.0, 29.4, 341.2, 16, 140, 0.007, 800, 53.4, 130),
            (450, 450.0, 33.1, 383.8, 16, 140, 0.007, 800, 67.6, 160),
            (500, 500.0, 36.8, 426.4, 16, 140, 0.007, 800, 83.7, 200),
            (560, 560.0, 41.2, 477.6, 16, 140, 0.007, 800, 104.4, 240),
            (630, 630.0, 46.3, 537.4, 16, 140, 0.007, 800, 131.2, 300),
        ]
        return [
            PipeSpec(
                dn_mm=d[0], dext_mm=d[1], e_mm=d[2], di_calc_mm=d[3],
                material="PEHD", pn_bar=d[4], c_hazen_williams=d[5],
                roughness_epsilon_mm=d[6], elastic_modulus_mpa=d[7],
                weight_kg_m=d[8], cost_eur_m=d[9],
            )
            for d in data
        ]

    @staticmethod
    def _fonte_ductile() -> List[PipeSpec]:
        """Fonte ductile — conformité NF EN 545 / ISO 2531"""
        data = [
            (80, 98.0, 6.0, 86.0, 16, 130, 0.26, 170000, 14.5, 30),
            (100, 118.0, 6.3, 105.4, 16, 130, 0.26, 170000, 18.7, 38),
            (150, 170.0, 7.2, 155.6, 16, 130, 0.26, 170000, 30.3, 55),
            (200, 222.0, 8.1, 205.8, 16, 130, 0.26, 170000, 44.4, 75),
            (250, 274.0, 9.0, 256.0, 16, 130, 0.26, 170000, 60.2, 100),
            (300, 326.0, 9.9, 306.2, 16, 130, 0.26, 170000, 77.7, 125),
            (350, 378.0, 10.8, 356.4, 16, 130, 0.26, 170000, 96.9, 155),
            (400, 429.0, 11.7, 405.6, 16, 130, 0.26, 170000, 117.0, 185),
            (450, 480.0, 12.6, 454.8, 16, 130, 0.26, 170000, 138.5, 220),
            (500, 532.0, 13.5, 505.0, 16, 130, 0.26, 170000, 162.0, 260),
            (600, 635.0, 15.3, 604.4, 16, 130, 0.26, 170000, 217.0, 340),
            (700, 738.0, 16.2, 705.6, 10, 130, 0.26, 170000, 260.0, 420),
            (800, 842.0, 17.1, 807.8, 10, 130, 0.26, 170000, 311.0, 510),
            (900, 945.0, 18.0, 909.0, 10, 130, 0.26, 170000, 365.0, 610),
            (1000, 1048.0, 18.9, 1010.2, 10, 130, 0.26, 170000, 422.0, 720),
        ]
        return [
            PipeSpec(
                dn_mm=d[0], dext_mm=d[1], e_mm=d[2], di_calc_mm=d[3],
                material="Fonte ductile", pn_bar=d[4], c_hazen_williams=d[5],
                roughness_epsilon_mm=d[6], elastic_modulus_mpa=d[7],
                weight_kg_m=d[8], cost_eur_m=d[9],
            )
            for d in data
        ]

    @staticmethod
    def _pvc_u() -> List[PipeSpec]:
        """PVC-U rigide — conformité NF EN 1452 / ISO 4422"""
        data = [
            (63, 63.0, 3.0, 57.0, 16, 150, 0.0025, 3000, 0.9, 5),
            (90, 90.0, 3.5, 83.0, 16, 150, 0.0025, 3000, 1.6, 8),
            (110, 110.0, 4.2, 101.6, 16, 150, 0.0025, 3000, 2.3, 10),
            (125, 125.0, 4.8, 115.4, 16, 150, 0.0025, 3000, 3.0, 12),
            (160, 160.0, 6.2, 147.6, 16, 150, 0.0025, 3000, 5.0, 18),
            (200, 200.0, 7.7, 184.6, 16, 150, 0.0025, 3000, 7.7, 25),
            (250, 250.0, 9.6, 230.8, 16, 150, 0.0025, 3000, 12.0, 35),
            (315, 315.0, 12.1, 290.8, 16, 150, 0.0025, 3000, 19.1, 55),
            (355, 355.0, 13.6, 327.8, 10, 150, 0.0025, 3000, 24.1, 68),
            (400, 400.0, 15.3, 369.4, 10, 150, 0.0025, 3000, 30.6, 82),
        ]
        return [
            PipeSpec(
                dn_mm=d[0], dext_mm=d[1], e_mm=d[2], di_calc_mm=d[3],
                material="PVC-U", pn_bar=d[4], c_hazen_williams=d[5],
                roughness_epsilon_mm=d[6], elastic_modulus_mpa=d[7],
                weight_kg_m=d[8], cost_eur_m=d[9],
            )
            for d in data
        ]

    @staticmethod
    def _prv() -> List[PipeSpec]:
        """PRV — Plastique Renforcé de Vinyle — conformité NF EN 1452"""
        data = [
            # (DN, Dext, e, di, PN, C_HW, epsilon, E, poids, coût)
            (63, 63.0, 3.2, 56.6, 20, 150, 0.003, 3500, 1.0, 7),
            (90, 90.0, 4.3, 81.4, 20, 150, 0.003, 3500, 1.9, 10),
            (110, 110.0, 5.3, 99.4, 20, 150, 0.003, 3500, 2.8, 13),
            (125, 125.0, 6.0, 113.0, 20, 150, 0.003, 3500, 3.6, 16),
            (160, 160.0, 7.7, 144.6, 16, 150, 0.003, 3500, 5.9, 22),
            (200, 200.0, 9.6, 180.8, 16, 150, 0.003, 3500, 9.2, 30),
            (250, 250.0, 11.9, 226.2, 16, 150, 0.003, 3500, 14.3, 42),
            (315, 315.0, 15.0, 285.0, 16, 150, 0.003, 3500, 22.6, 62),
            (355, 355.0, 16.9, 321.2, 16, 150, 0.003, 3500, 28.6, 78),
            (400, 400.0, 19.1, 361.8, 16, 150, 0.003, 3500, 36.4, 95),
            (450, 450.0, 21.5, 407.0, 10, 150, 0.003, 3500, 46.0, 115),
            (500, 500.0, 23.9, 452.2, 10, 150, 0.003, 3500, 56.7, 140),
        ]
        return [
            PipeSpec(
                dn_mm=d[0], dext_mm=d[1], e_mm=d[2], di_calc_mm=d[3],
                material="PRV", pn_bar=d[4], c_hazen_williams=d[5],
                roughness_epsilon_mm=d[6], elastic_modulus_mpa=d[7],
                weight_kg_m=d[8], cost_eur_m=d[9],
            )
            for d in data
        ]
