"""
AEP-Hydra — Surpression de Joukowsky
Formule : ΔH = c × ΔV / g   ou   ΔP = ρ × c × ΔV
"""

import math
from dataclasses import dataclass


@dataclass
class JoukowskyResult:
    """Résultat du calcul Joukowsky"""
    delta_pressure_bar: float
    delta_head_m: float
    wave_speed_ms: float
    delta_velocity_ms: float
    max_pressure_bar: float
    min_pressure_bar: float


class Joukowsky:
    """Calcul de la surpression de Joukowsky (fermeture instantanée)"""

    GRAVITY = 9.81
    DENSITY = 998.2

    @staticmethod
    def pressure_surge(wave_speed_ms: float, delta_velocity_ms: float) -> float:
        """Surpression (bar) — ΔP = ρ × c × ΔV
        
        Args:
            wave_speed_ms: Célérité de l'onde (m/s)
            delta_velocity_ms: Variation de vitesse (m/s) = V_final - V_initial
        """
        delta_p_pa = Joukowsky.DENSITY * wave_speed_ms * abs(delta_velocity_ms)
        return delta_p_pa / 1e5

    @staticmethod
    def head_surge(wave_speed_ms: float, delta_velocity_ms: float) -> float:
        """Surcharge de charge (m) — ΔH = c × ΔV / g"""
        return wave_speed_ms * abs(delta_velocity_ms) / Joukowsky.GRAVITY

    @staticmethod
    def compute(wave_speed_ms: float, velocity_initial_ms: float,
                velocity_final_ms: float,
                initial_pressure_bar: float) -> JoukowskyResult:
        """Calcul complet Joukowsky"""
        delta_v = velocity_final_ms - velocity_initial_ms
        dp = Joukowsky.pressure_surge(wave_speed_ms, delta_v)
        dh = Joukowsky.head_surge(wave_speed_ms, delta_v)

        if delta_v < 0:
            max_p = initial_pressure_bar + dp
            min_p = initial_pressure_bar - dp
        else:
            max_p = initial_pressure_bar + dp
            min_p = initial_pressure_bar - dp

        return JoukowskyResult(
            delta_pressure_bar=dp,
            delta_head_m=dh,
            wave_speed_ms=wave_speed_ms,
            delta_velocity_ms=delta_v,
            max_pressure_bar=max(max_p, initial_pressure_bar),
            min_pressure_bar=min(min_p, initial_pressure_bar),
        )

    @staticmethod
    def closure_time_threshold(pipe_length_m: float, wave_speed_ms: float) -> float:
        """Temps critique de fermeture (s) — T_c = 2L/c
        
        Si T_fermeture < T_c → fermeture rapide (Joukowsky applicable)
        Si T_fermeture > T_c → fermeture lente
        """
        if wave_speed_ms <= 0:
            return float('inf')
        return 2 * pipe_length_m / wave_speed_ms

    @staticmethod
    def is_rapid_closure(closure_time_s: float, pipe_length_m: float,
                         wave_speed_ms: float) -> bool:
        """Vérifie si la fermeture est rapide (T < 2L/c)"""
        t_critical = Joukowsky.closure_time_threshold(pipe_length_m, wave_speed_ms)
        return closure_time_s < t_critical

    @staticmethod
    def allievi_pressure(wave_speed_ms: float, pipe_length_m: float,
                         closure_time_s: float, velocity_initial_ms: float,
                         initial_pressure_bar: float,
                         time_s: float) -> float:
        """Pression Allievi-Michaud (fermeture progressive linéaire)
        
        Basée sur la superposition des ondes successives
        """
        if closure_time_s <= 0 or velocity_initial_ms <= 0:
            return initial_pressure_bar

        t_crit = 2 * pipe_length_m / wave_speed_ms
        tau = time_s / closure_time_s
        if tau > 1:
            tau = 1.0

        dp_max = Joukowsky.pressure_surge(wave_speed_ms, velocity_initial_ms)

        if closure_time_s <= t_crit:
            return initial_pressure_bar + dp_max * tau

        n_waves = int(closure_time_s / t_crit) + 1
        pressure = initial_pressure_bar
        for k in range(n_waves):
            t_k = time_s - k * t_crit
            if t_k < 0:
                continue
            tau_k = t_k / closure_time_s
            if tau_k > 1:
                tau_k = 1.0
            sign = 1 if k % 2 == 0 else -1
            pressure += sign * dp_max * tau_k / n_waves

        return max(pressure, 0.0)
