"""
AEP-Hydra — Catalogue des matériaux de conduites
Modules d'élasticité, densités, résistance à la corrosion
"""

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class MaterialSpec:
    """Propriétés d'un matériau de conduite"""
    name: str
    elastic_modulus_mpa: float
    density_kg_m3: float
    max_pn_bar: float
    corrosion_resistance: str
    description: str

    @property
    def elastic_modulus_gpa(self) -> float:
        return self.elastic_modulus_mpa / 1000.0


class MaterialCatalog:
    """Catalogue des matériaux — données de référence"""

    @staticmethod
    def get_all() -> List[MaterialSpec]:
        return [
            MaterialSpec(
                name="Acier soudé",
                elastic_modulus_mpa=210000,
                density_kg_m3=7850,
                max_pn_bar=40,
                corrosion_resistance="Faible",
                description="Acier au carbone soudé, revêtement possible",
            ),
            MaterialSpec(
                name="PEHD",
                elastic_modulus_mpa=800,
                density_kg_m3=955,
                max_pn_bar=16,
                corrosion_resistance="Excellente",
                description="Polyéthylène Haute Densité, souple, léger",
            ),
            MaterialSpec(
                name="Fonte ductile",
                elastic_modulus_mpa=170000,
                density_kg_m3=7100,
                max_pn_bar=40,
                corrosion_resistance="Moyen",
                description="Fonte à graphite nodulaire, robuste",
            ),
            MaterialSpec(
                name="PVC-U",
                elastic_modulus_mpa=3000,
                density_kg_m3=1400,
                max_pn_bar=16,
                corrosion_resistance="Excellente",
                description="Polychlorure de Vinyle non plastifié, rigide",
            ),
            MaterialSpec(
                name="PVC-O",
                elastic_modulus_mpa=4000,
                density_kg_m3=1450,
                max_pn_bar=25,
                corrosion_resistance="Excellente",
                description="PVC orienté, haute résistance mécanique",
            ),
            MaterialSpec(
                name="Amiante-ciment",
                elastic_modulus_mpa=35000,
                density_kg_m3=2100,
                max_pn_bar=25,
                corrosion_resistance="Excellente",
                description="Fibre de ciment, inerte chimiquement (amiante interdit)",
            ),
            MaterialSpec(
                name="Béton précontraint",
                elastic_modulus_mpa=35000,
                density_kg_m3=2400,
                max_pn_bar=20,
                corrosion_resistance="Bon",
                description="Conduites précontraintes, grands diamètres",
            ),
            MaterialSpec(
                name="Polyépropylène (PP)",
                elastic_modulus_mpa=1100,
                density_kg_m3=900,
                max_pn_bar=10,
                corrosion_resistance="Excellente",
                description="Thermorésistant, usage industriel",
            ),
            MaterialSpec(
                name="PRV",
                elastic_modulus_mpa=3500,
                density_kg_m3=1450,
                max_pn_bar=25,
                corrosion_resistance="Excellente",
                description="Plastique Renforcé de Vinyle, haute résistance mécanique, impact",
            ),
        ]

    @staticmethod
    def get_by_name(name: str) -> Optional[MaterialSpec]:
        """Recherche par nom exact"""
        for m in MaterialCatalog.get_all():
            if m.name.lower() == name.lower():
                return m
        return None

    @staticmethod
    def get_names() -> List[str]:
        """Liste des noms de matériaux"""
        return [m.name for m in MaterialCatalog.get_all()]
