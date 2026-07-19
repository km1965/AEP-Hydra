"""
AEP-Hydra — Facteur de frottement Colebrook-White
Formule implicite : 1/√f = -2×log₁₀(ε/(3.7D) + 2.51/(Re×√f))
Résolution : Newton-Raphson + formule explicite Swamee-Jain
"""

import math
from typing import Optional


class ColebrookWhite:
    """Facteur de frottement de Darcy — Colebrook-White"""

    @staticmethod
    def friction_factor(reynolds: float, relative_roughness: float,
                        max_iter: int = 50, tol: float = 1e-8) -> float:
        """Facteur de frottement Darcy f (implicite, résolu par Newton-Raphson)
        
        1/√f = -2 × log₁₀(ε/(3.7D) + 2.51/(Re×√f))
        """
        if reynolds <= 0:
            return 0.0
        if reynolds < 2300:
            return 64.0 / reynolds

        f = ColebrookWhite.swamee_jain(reynolds, relative_roughness)

        for _ in range(max_iter):
            f_old = f
            sqrt_f = math.sqrt(f)
            term1 = relative_roughness / 3.7
            term2 = 2.51 / (reynolds * sqrt_f)
            log_arg = term1 + term2
            if log_arg <= 0:
                break
            f_new = 1.0 / (-2.0 * math.log10(log_arg)) ** 2
            f = f_new
            if abs(f - f_old) < tol:
                break

        return f

    @staticmethod
    def swamee_jain(reynolds: float, relative_roughness: float) -> float:
        """Formule explicite Swamee-Jain (approximation Colebrook)
        
        f = 0.25 / [log₁₀(ε/(3.7D) + 5.74/Re^0.9)]²
        """
        if reynolds <= 0:
            return 0.0
        if reynolds < 2300:
            return 64.0 / reynolds

        log_term = relative_roughness / 3.7 + 5.74 / (reynolds ** 0.9)
        if log_term <= 0:
            return 0.02
        return 0.25 / (math.log10(log_term) ** 2)

    @staticmethod
    def haaland(reynolds: float, relative_roughness: float) -> float:
        """Formule de Haaland (explicite, très précise)
        
        1/√f = -1.8×log₁₀[(ε/(3.7D))^1.11 + 6.9/Re]
        """
        if reynolds <= 0:
            return 0.0
        if reynolds < 2300:
            return 64.0 / reynolds

        term1 = (relative_roughness / 3.7) ** 1.11
        term2 = 6.9 / reynolds
        log_arg = term1 + term2
        if log_arg <= 0:
            return 0.02
        return 1.0 / (-1.8 * math.log10(log_arg)) ** 2

    @staticmethod
    def explicit_friction(reynolds: float, roughness_epsilon_m: float,
                          diameter_m: float) -> float:
        """Calcule f avec les données brutes (pas besoin de ratio)"""
        if diameter_m <= 0:
            return 0.02
        relative_roughness = roughness_epsilon_m / diameter_m
        return ColebrookWhite.friction_factor(reynolds, relative_roughness)

    @staticmethod
    def moody_chart_data(roughness_epsilon_m: float, diameter_m: float,
                         re_min: float = 1000, re_max: float = 1e8,
                         n_points: int = 50) -> list:
        """Génère les données pour le diagramme de Moody"""
        import numpy as np
        re_values = np.logspace(math.log10(re_min), math.log10(re_max), n_points)
        relative_roughness = roughness_epsilon_m / diameter_m

        data = []
        for re in re_values:
            f = ColebrookWhite.friction_factor(re, relative_roughness)
            data.append({"reynolds": re, "friction_factor": f})
        return data
