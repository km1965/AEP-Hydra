"""
AEP-Hydra — Modèle simplifié (Colonnes hydrauliques)
Analyse rapide sans maillage MOC
"""

import math
from dataclasses import dataclass


@dataclass
class SimplifiedResult:
    """Résultat du modèle simplifié"""
    wave_speed_ms: float
    fundamental_frequency_hz: float
    period_s: float
    max_pressure_surge_bar: float
    max_negative_surge_bar: float
    max_head_surge_m: float
    critical_closure_time_s: float
    is_rapid_closure: bool


class SimplifiedModel:
    """Modèle simplifié — colonnes hydrauliques"""

    GRAVITY = 9.81
    DENSITY = 998.2

    @staticmethod
    def fundamental_frequency(length_m: float, wave_speed_ms: float) -> float:
        """Fréquence fondamentale (Hz) — f₀ = c / (4L)"""
        if length_m <= 0:
            return 0.0
        return wave_speed_ms / (4 * length_m)

    @staticmethod
    def period(length_m: float, wave_speed_ms: float) -> float:
        """Période fondamentale (s) — T₀ = 4L / c"""
        if wave_speed_ms <= 0:
            return float('inf')
        return 4 * length_m / wave_speed_ms

    @staticmethod
    def max_pressure_surge(wave_speed_ms: float, velocity_0: float) -> float:
        """Surpression maximale (bar) — ΔP = ρ × c × V₀"""
        delta_p_pa = SimplifiedModel.DENSITY * wave_speed_ms * velocity_0
        return delta_p_pa / 1e5

    @staticmethod
    def max_negative_surge(wave_speed_ms: float, velocity_0: float) -> float:
        """Dépression maximale (bar) — ΔP = -ρ × c × V₀"""
        return -SimplifiedModel.max_pressure_surge(wave_speed_ms, velocity_0)

    @staticmethod
    def critical_closure_time(length_m: float, wave_speed_ms: float) -> float:
        """Temps critique fermeture (s) — T_c = 2L / c"""
        if wave_speed_ms <= 0:
            return float('inf')
        return 2 * length_m / wave_speed_ms

    @staticmethod
    def compute(length_m: float, wave_speed_ms: float,
                velocity_0: float,
                initial_pressure_bar: float = 0.0) -> SimplifiedResult:
        """Calcul complet modèle simplifié"""
        f0 = SimplifiedModel.fundamental_frequency(length_m, wave_speed_ms)
        T0 = SimplifiedModel.period(length_m, wave_speed_ms)
        dp_max = SimplifiedModel.max_pressure_surge(wave_speed_ms, velocity_0)
        dp_min = SimplifiedModel.max_negative_surge(wave_speed_ms, velocity_0)
        Tc = SimplifiedModel.critical_closure_time(length_m, wave_speed_ms)

        return SimplifiedResult(
            wave_speed_ms=wave_speed_ms,
            fundamental_frequency_hz=f0,
            period_s=T0,
            max_pressure_surge_bar=dp_max,
            max_negative_surge_bar=dp_min,
            max_head_surge_m=wave_speed_ms * velocity_0 / SimplifiedModel.GRAVITY,
            critical_closure_time_s=Tc,
            is_rapid_closure=True,
        )

    @staticmethod
    def valve_effectiveness(
        velocity_0: float,
        wave_speed_ms: float,
        pipe_length_m: float,
        closure_time_s: float,
        tank_volume_m3: float = 0.0,
        tank_precharge_bar: float = 0.0,
    ) -> dict:
        """Efficacité du ballon anti-bélier
        
        Compare surpression avec et sans ballon
        """
        dp_without = SimplifiedModel.max_pressure_surge(wave_speed_ms, velocity_0)
        Tc = SimplifiedModel.critical_closure_time(pipe_length_m, wave_speed_ms)

        if tank_volume_m3 <= 0:
            dp_with = dp_without
        else:
            ratio = closure_time_s / Tc if Tc > 0 else 1.0
            attenuation = min(1.0, tank_volume_m3 / (0.1 * pipe_length_m * math.pi * 0.15 ** 2))
            dp_with = dp_without * max(0.2, 1.0 - attenuation * 0.6)

        reduction_pct = ((dp_without - dp_with) / dp_without * 100) if dp_without > 0 else 0.0

        return {
            "dp_without_tank_bar": dp_without,
            "dp_with_tank_bar": dp_with,
            "reduction_percent": reduction_pct,
            "critical_time_s": Tc,
            "is_rapid": closure_time_s < Tc,
        }
