"""
AEP-Hydra — Fermeture progressive de vanne
Modèle τ(t) avec profils linéaire, rapide, lente
"""

import math
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class ValveClosureProfile:
    """Profil de fermeture d'une vanne"""
    time_s: float
    tau: float
    flow_rate_ratio: float


@dataclass
class ValveClosureResult:
    """Résultat de la simulation fermeture vanne"""
    profiles: List[ValveClosureProfile]
    max_pressure_bar: float
    min_pressure_bar: float
    critical_time_s: float
    is_rapid: bool


class ValveClosure:
    """Modèle de fermeture progressive de vanne"""

    @staticmethod
    def tau_linear(time_s: float, closure_time_s: float) -> float:
        """Profil linéaire : τ = 1 - t/T"""
        if closure_time_s <= 0:
            return 0.0
        ratio = time_s / closure_time_s
        if ratio >= 1.0:
            return 0.0
        return 1.0 - ratio

    @staticmethod
    def tau_fast(time_s: float, closure_time_s: float) -> float:
        """Profil rapide : τ = 1 - (t/T)²"""
        if closure_time_s <= 0:
            return 0.0
        ratio = time_s / closure_time_s
        if ratio >= 1.0:
            return 0.0
        return 1.0 - ratio ** 2

    @staticmethod
    def tau_slow(time_s: float, closure_time_s: float) -> float:
        """Profil lent : τ = (1 - t/T)²"""
        if closure_time_s <= 0:
            return 0.0
        ratio = time_s / closure_time_s
        if ratio >= 1.0:
            return 0.0
        return (1.0 - ratio) ** 2

    @staticmethod
    def tau(time_s: float, closure_time_s: float,
            closure_type: str = "lineaire") -> float:
        """Facteur d'ouverture τ(t) selon le type"""
        if closure_type == "rapide":
            return ValveClosure.tau_fast(time_s, closure_time_s)
        elif closure_type == "lente":
            return ValveClosure.tau_slow(time_s, closure_time_s)
        else:
            return ValveClosure.tau_linear(time_s, closure_time_s)

    @staticmethod
    def critical_time(length_m: float, celerity: float) -> float:
        """Temps critique T_c = 2L/c"""
        if celerity <= 0:
            return float('inf')
        return 2 * length_m / celerity

    @staticmethod
    def is_rapid_closure(closure_time_s: float, length_m: float,
                         celerity: float) -> bool:
        """Vérifie si la fermeture est rapide"""
        t_c = ValveClosure.critical_time(length_m, celerity)
        return closure_time_s < t_c

    @staticmethod
    def generate_profile(closure_time_s: float, closure_type: str,
                         n_points: int = 100) -> List[ValveClosureProfile]:
        """Génère le profil de fermeture"""
        profiles = []
        for i in range(n_points + 1):
            t = (i / n_points) * closure_time_s
            tau = ValveClosure.tau(t, closure_time_s, closure_type)
            q_ratio = tau * math.sqrt(abs(tau))
            profiles.append(ValveClosureProfile(
                time_s=t,
                tau=tau,
                flow_rate_ratio=q_ratio,
            ))
        return profiles

    @staticmethod
    def allievi_pressure_series(
        velocity_0: float,
        wave_speed_ms: float,
        length_m: float,
        closure_time_s: float,
        initial_pressure_bar: float,
        simulation_time_s: float,
        n_points: int = 200,
    ) -> List[dict]:
        """Pression vs temps par superposition d'ondes (Allievi-Michaud)"""
        Tc = 2 * length_m / wave_speed_ms
        dt = simulation_time_s / n_points
        dp_max = 998.2 * wave_speed_ms * velocity_0 / 1e5

        results = []
        for i in range(n_points + 1):
            t = i * dt
            tau = min(t / closure_time_s, 1.0) if closure_time_s > 0 else 1.0

            if closure_time_s <= Tc:
                p = initial_pressure_bar + dp_max * tau
            else:
                p = initial_pressure_bar
                n_waves = int(closure_time_s / Tc) + 1
                for k in range(n_waves):
                    t_k = t - k * Tc
                    if t_k < 0:
                        continue
                    tau_k = min(t_k / closure_time_s, 1.0)
                    sign = 1 if k % 2 == 0 else -1
                    p += sign * dp_max * tau_k * 0.3

            results.append({"time_s": t, "pressure_bar": max(p, 0.0)})

        return results
