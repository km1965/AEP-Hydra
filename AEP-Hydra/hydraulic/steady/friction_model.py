"""
AEP-Hydra — Modèles de pertes de charge par frottement (Stratégies)
"""

from abc import ABC, abstractmethod

from .hazen_williams import HazenWilliams
from .darcy_weisbach import DarcyWeisbach


class FrictionModel(ABC):
    """Classe de base abstraite pour un modèle de calcul de pertes de charge."""

    @abstractmethod
    def head_loss(self, flow_rate_m3s: float) -> float:
        """Calcule la perte de charge (m) pour un débit donné (m³/s)."""
        pass


class HazenWilliamsModel(FrictionModel):
    """Stratégie de calcul des pertes de charge avec la formule de Hazen-Williams."""

    def __init__(self, length_m: float, diameter_m: float, c_hw: float):
        self.length_m = length_m
        self.diameter_m = diameter_m
        self.c_hw = c_hw

    def head_loss(self, flow_rate_m3s: float) -> float:
        if flow_rate_m3s <= 0:
            return 0.0
        return HazenWilliams.head_loss(
            self.length_m, flow_rate_m3s, self.c_hw, self.diameter_m
        )


class DarcyWeisbachModel(FrictionModel):
    """Stratégie de calcul des pertes de charge avec la formule de Darcy-Weisbach."""

    def __init__(self, length_m: float, diameter_m: float,
                 roughness_epsilon_m: float, viscosity_m2s: float):
        self.length_m = length_m
        self.diameter_m = diameter_m
        self.roughness_epsilon_m = roughness_epsilon_m
        self.viscosity_m2s = viscosity_m2s

    def head_loss(self, flow_rate_m3s: float) -> float:
        if flow_rate_m3s <= 0:
            return 0.0
        return DarcyWeisbach.head_loss_from_flow(
            self.length_m, self.diameter_m, flow_rate_m3s,
            self.roughness_epsilon_m, self.viscosity_m2s
        )