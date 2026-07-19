"""
AEP-Hydra — Pertes de charge Darcy-Weisbach
Formule : h_f = f × (L/D) × V²/(2g)
"""

import math
from dataclasses import dataclass
from typing import Optional

from .colebrook import ColebrookWhite


@dataclass
class DarcyWeisbachResult:
    """Résultat du calcul Darcy-Weisbach"""
    head_loss_m: float
    velocity_ms: float
    reynolds_number: float
    friction_factor: float
    relative_roughness: float
    method: str = "Darcy-Weisbach"


class DarcyWeisbach:
    """Calcul des pertes de charge par frottement — Darcy-Weisbach"""

    GRAVITY = 9.81

    @staticmethod
    def head_loss(length_m: float, diameter_m: float,
                  velocity_ms: float, friction_factor: float) -> float:
        """Perte de charge par frottement (m)
        
        h_f = f × (L/D) × V²/(2g)
        """
        if velocity_ms <= 0 or diameter_m <= 0:
            return 0.0
        return friction_factor * (length_m / diameter_m) * (velocity_ms ** 2) / (2 * DarcyWeisbach.GRAVITY)

    @staticmethod
    def head_loss_from_flow(length_m: float, diameter_m: float,
                            flow_rate_m3s: float, roughness_epsilon_m: float,
                            viscosity_m2s: float = 1.004e-6) -> float:
        """Perte de charge à partir du débit (calcul automatique de f)"""
        if flow_rate_m3s <= 0 or diameter_m <= 0:
            return 0.0
        area = math.pi * diameter_m ** 2 / 4.0
        velocity = flow_rate_m3s / area
        re = velocity * diameter_m / viscosity_m2s
        relative_roughness = roughness_epsilon_m / diameter_m
        f = ColebrookWhite.friction_factor(re, relative_roughness)
        return DarcyWeisbach.head_loss(length_m, diameter_m, velocity, f)

    @staticmethod
    def flow_rate_from_head_loss(length_m: float, diameter_m: float,
                                 head_loss_m: float, roughness_epsilon_m: float,
                                 viscosity_m2s: float = 1.004e-6,
                                 max_iter: int = 50) -> float:
        """Débit à partir de la perte de charge (itératif)"""
        if head_loss_m <= 0 or length_m <= 0 or diameter_m <= 0:
            return 0.0

        from scipy.optimize import brentq

        def residual(q):
            return DarcyWeisbach.head_loss_from_flow(
                length_m, diameter_m, q, roughness_epsilon_m, viscosity_m2s
            ) - head_loss_m

        q_approx = HazenWilliamsApprox(length_m, head_loss_m, 130, diameter_m)
        try:
            return brentq(residual, q_approx * 0.01, q_approx * 10)
        except ValueError:
            return 0.0

    @staticmethod
    def compute(length_m: float, diameter_m: float, flow_rate_m3s: float,
                roughness_epsilon_m: float, viscosity_m2s: float = 1.004e-6) -> DarcyWeisbachResult:
        """Calcul complet Darcy-Weisbach"""
        area = math.pi * diameter_m ** 2 / 4.0
        velocity = flow_rate_m3s / area if area > 0 else 0.0
        re = velocity * diameter_m / viscosity_m2s if viscosity_m2s > 0 else 0.0
        relative_roughness = roughness_epsilon_m / diameter_m if diameter_m > 0 else 0.0
        f = ColebrookWhite.friction_factor(re, relative_roughness)
        hl = DarcyWeisbach.head_loss(length_m, diameter_m, velocity, f)

        return DarcyWeisbachResult(
            head_loss_m=hl,
            velocity_ms=velocity,
            reynolds_number=re,
            friction_factor=f,
            relative_roughness=relative_roughness,
        )

    @staticmethod
    def head_loss_profile(length_m: float, diameter_m: float,
                          flow_rate_m3s: float, roughness_epsilon_m: float,
                          viscosity_m2s: float = 1.004e-6,
                          n_points: int = 20) -> list:
        """Profil de perte de charge le long de la conduite"""
        dx = length_m / n_points
        total_hl = DarcyWeisbach.head_loss_from_flow(
            length_m, diameter_m, flow_rate_m3s, roughness_epsilon_m, viscosity_m2s
        )
        area = math.pi * diameter_m ** 2 / 4.0
        velocity = flow_rate_m3s / area if area > 0 else 0.0

        results = []
        for i in range(n_points + 1):
            x = i * dx
            ratio = i / n_points
            hl = total_hl * ratio
            results.append({
                "distance_m": x,
                "head_loss_m": hl,
                "velocity_ms": velocity,
                "ratio": ratio,
            })
        return results


def HazenWilliamsApprox(length_m, head_loss_m, c, diameter_m):
    """Approximation rapide par Hazen-Williams pour initialiser DW"""
    if head_loss_m <= 0 or length_m <= 0:
        return 0.0
    from ..config import HW_COEFFICIENT, HW_EXPONENT_Q, HW_EXPONENT_D
    num = head_loss_m * c ** 1.852 * diameter_m ** 4.87
    den = HW_COEFFICIENT * length_m
    return (num / den) ** (1 / 1.852)
