"""
AEP-Hydra — Pertes de charge Hazen-Williams
Formule SI : h_f = 10.67 × L × Q^1.852 / (C^1.852 × D^4.87)
"""

import math
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class HazenWilliamsResult:
    """Résultat du calcul Hazen-Williams"""
    head_loss_m: float
    velocity_ms: float
    reynolds_number: float
    method: str = "Hazen-Williams"


class HazenWilliams:
    """Calcul des pertes de charge par frottement — Hazen-Williams"""

    COEFFICIENT = 10.67
    EXPONENT_Q = 1.852
    EXPONENT_D = 4.87
    EXPONENT_V = 1.852
    EXPONENT_D_V = 1.167

    @staticmethod
    def head_loss(length_m: float, flow_rate_m3s: float,
                  c_coefficient: float, diameter_m: float) -> float:
        """Perte de charge par frottement (m)
        
        h_f = 10.67 × L × Q^1.852 / (C^1.852 × D^4.87)
        """
        if flow_rate_m3s <= 0 or diameter_m <= 0:
            return 0.0
        num = HazenWilliams.COEFFICIENT * length_m * flow_rate_m3s ** HazenWilliams.EXPONENT_Q
        den = c_coefficient ** HazenWilliams.EXPONENT_Q * diameter_m ** HazenWilliams.EXPONENT_D
        return num / den

    @staticmethod
    def head_loss_from_velocity(length_m: float, velocity_ms: float,
                                c_coefficient: float, diameter_m: float) -> float:
        """Perte de charge à partir de la vitesse (m)
        
        h_f = 10.67 × L × V^1.852 / (C^1.852 × D^1.167)
        """
        if velocity_ms <= 0 or diameter_m <= 0:
            return 0.0
        num = HazenWilliams.COEFFICIENT * length_m * velocity_ms ** HazenWilliams.EXPONENT_V
        den = c_coefficient ** HazenWilliams.EXPONENT_Q * diameter_m ** HazenWilliams.EXPONENT_D_V
        return num / den

    @staticmethod
    def flow_rate_from_head_loss(length_m: float, head_loss_m: float,
                                 c_coefficient: float, diameter_m: float) -> float:
        """Débit à partir de la perte de charge (m³/s)
        
        Q = (h_f × C^1.852 × D^4.87 / (10.67 × L))^(1/1.852)
        """
        if head_loss_m <= 0 or length_m <= 0 or diameter_m <= 0:
            return 0.0
        den = HazenWilliams.COEFFICIENT * length_m
        num_inner = head_loss_m * c_coefficient ** HazenWilliams.EXPONENT_Q * diameter_m ** HazenWilliams.EXPONENT_D
        return (num_inner / den) ** (1 / HazenWilliams.EXPONENT_Q)

    @staticmethod
    def velocity(flow_rate_m3s: float, diameter_m: float) -> float:
        """Vitesse d'écoulement (m/s)"""
        if diameter_m <= 0:
            return 0.0
        area = math.pi * diameter_m ** 2 / 4.0
        return flow_rate_m3s / area

    @staticmethod
    def diameter_from_velocity(flow_rate_m3s: float, velocity_ms: float) -> float:
        """Diamètre requis pour une vitesse donnée (m)"""
        if velocity_ms <= 0:
            return 0.0
        area = flow_rate_m3s / velocity_ms
        return math.sqrt(4 * area / math.pi)

    @staticmethod
    def head_loss_profile(length_m: float, flow_rate_m3s: float,
                          c_coefficient: float, diameter_m: float,
                          n_points: int = 20) -> List[dict]:
        """Profil de perte de charge le long de la conduite"""
        dx = length_m / n_points
        results = []
        total_hl = HazenWilliams.head_loss(length_m, flow_rate_m3s, c_coefficient, diameter_m)
        velocity = HazenWilliams.velocity(flow_rate_m3s, diameter_m)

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

    @staticmethod
    def compute(length_m: float, flow_rate_m3s: float,
                c_coefficient: float, diameter_m: float) -> HazenWilliamsResult:
        """Calcul complet Hazen-Williams"""
        hl = HazenWilliams.head_loss(length_m, flow_rate_m3s, c_coefficient, diameter_m)
        v = HazenWilliams.velocity(flow_rate_m3s, diameter_m)
        re = v * diameter_m / 1.004e-6
        return HazenWilliamsResult(
            head_loss_m=hl,
            velocity_ms=v,
            reynolds_number=re,
        )
