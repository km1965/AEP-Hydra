"""
AEP-Hydra — Solveur Régime Permanent
Résolution conduite unique (Station de pompage → Réservoir)
Méthodes : Hazen-Williams / Darcy-Weisbach
"""

import math
from dataclasses import dataclass, field
from typing import List, Optional, Dict

from .hazen_williams import HazenWilliams
from .colebrook import ColebrookWhite
from .darcy_weisbach import DarcyWeisbach
from .energy_line import EnergyLine, EnergyLinePoint


@dataclass
class SteadyStateResult:
    """Résultat du régime permanent"""
    flow_rate_m3s: float
    velocity_ms: float
    head_loss_hw_m: float
    head_loss_dw_m: float
    pump_head_m: float
    pressure_start_bar: float
    pressure_end_bar: float
    min_pressure_bar: float
    max_pressure_bar: float
    min_pressure_location_m: float
    energy_profile: List[EnergyLinePoint] = field(default_factory=list)
    method_used: str = "Hazen-Williams"
    warnings: List[str] = field(default_factory=list)


class SteadyStateSolver:
    """Solveur régime permanent — conduite unique"""

    GRAVITY = 9.81
    DENSITY = 998.2
    BAR_TO_PA = 1e5

    @staticmethod
    def solve_station_to_reservoir(
        length_m: float,
        diameter_m: float,
        c_hazen_williams: float,
        roughness_epsilon_m: float,
        elevation_start_m: float,
        elevation_end_m: float,
        pressure_end_bar: float,
        pump_h0_m: float,
        pump_coefficient_a: float,
        method: str = "HW",
        viscosity_m2s: float = 1.004e-6,
    ) -> SteadyStateResult:
        """Résout le débit dans une conduite station → réservoir"""
        from scipy.optimize import brentq

        delta_z = elevation_start_m - elevation_end_m
        p_end_head = pressure_end_bar * SteadyStateSolver.BAR_TO_PA / (
            SteadyStateSolver.DENSITY * SteadyStateSolver.GRAVITY
        )

        def energy_equation(q):
            if q <= 0:
                return -pump_h0_m
            if method == "HW":
                hl = HazenWilliams.head_loss(length_m, q, c_hazen_williams, diameter_m)
            else:
                area = math.pi * diameter_m ** 2 / 4.0
                v = q / area
                re = v * diameter_m / viscosity_m2s
                rel_rough = roughness_epsilon_m / diameter_m
                f = ColebrookWhite.friction_factor(re, rel_rough)
                hl = DarcyWeisbach.head_loss(length_m, diameter_m, v, f)

            pump_head = pump_h0_m - pump_coefficient_a * q ** 2
            required_head = delta_z + hl + p_end_head
            return pump_head - required_head

        q_approx = HazenWilliams.flow_rate_from_head_loss(
            length_m, pump_h0_m * 0.8, c_hazen_williams, diameter_m
        )

        try:
            q_solution = brentq(energy_equation, 0.001, q_approx * 5)
        except ValueError:
            q_solution = q_approx

        v = HazenWilliams.velocity(q_solution, diameter_m)
        hl_hw = HazenWilliams.head_loss(length_m, q_solution, c_hazen_williams, diameter_m)
        area = math.pi * diameter_m ** 2 / 4.0
        re = v * diameter_m / viscosity_m2s
        rel_rough = roughness_epsilon_m / diameter_m
        f = ColebrookWhite.friction_factor(re, rel_rough)
        hl_dw = DarcyWeisbach.head_loss(length_m, diameter_m, v, f)
        pump_head = pump_h0_m - pump_coefficient_a * q_solution ** 2

        p_start = (pump_head + elevation_start_m) * SteadyStateSolver.DENSITY * SteadyStateSolver.GRAVITY / SteadyStateSolver.BAR_TO_PA

        profile = EnergyLine.profile(
            length_m, elevation_start_m, elevation_end_m,
            pressure_end_bar, q_solution, diameter_m, hl_hw
        )

        min_pt = EnergyLine.min_pressure_point(profile)
        max_pt = EnergyLine.max_pressure_point(profile)

        warnings = []
        if v < 0.5:
            warnings.append(f"Vitesse trop faible: {v:.2f} m/s (min 0.5 m/s)")
        if v > 3.0:
            warnings.append(f"Vitesse trop elevee: {v:.2f} m/s (max 3.0 m/s)")

        return SteadyStateResult(
            flow_rate_m3s=q_solution,
            velocity_ms=v,
            head_loss_hw_m=hl_hw,
            head_loss_dw_m=hl_dw,
            pump_head_m=pump_head,
            pressure_start_bar=p_start,
            pressure_end_bar=pressure_end_bar,
            min_pressure_bar=min_pt.pressure_bar,
            max_pressure_bar=max_pt.pressure_bar,
            min_pressure_location_m=min_pt.distance_m,
            energy_profile=profile,
            method_used="Hazen-Williams" if method == "HW" else "Darcy-Weisbach",
            warnings=warnings,
        )

    @staticmethod
    def solve_direct_flow(
        length_m: float,
        diameter_m: float,
        c_hazen_williams: float,
        elevation_start_m: float,
        elevation_end_m: float,
        pressure_start_bar: float,
        flow_rate_m3s: float,
        method: str = "HW",
        viscosity_m2s: float = 1.004e-6,
        roughness_epsilon_m: float = 0.0,
    ) -> SteadyStateResult:
        """Calcule les pressions pour un débit imposé"""
        area = math.pi * diameter_m ** 2 / 4.0
        v = flow_rate_m3s / area if area > 0 else 0.0

        if method == "HW":
            hl = HazenWilliams.head_loss(length_m, flow_rate_m3s, c_hazen_williams, diameter_m)
        else:
            hl = DarcyWeisbach.head_loss_from_flow(
                length_m, diameter_m, flow_rate_m3s, roughness_epsilon_m, viscosity_m2s
            )

        hgl_start = EnergyLine.hydraulic_grade_line(elevation_start_m, pressure_start_bar)
        hgl_end = hgl_start - hl
        p_end = EnergyLine.pressure_from_hgl(elevation_end_m, hgl_end)

        profile = EnergyLine.profile(
            length_m, elevation_start_m, elevation_end_m,
            pressure_start_bar, flow_rate_m3s, diameter_m, hl
        )

        min_pt = EnergyLine.min_pressure_point(profile)
        max_pt = EnergyLine.max_pressure_point(profile)

        return SteadyStateResult(
            flow_rate_m3s=flow_rate_m3s,
            velocity_ms=v,
            head_loss_hw_m=hl if method == "HW" else 0,
            head_loss_dw_m=hl if method == "DW" else 0,
            pump_head_m=0,
            pressure_start_bar=pressure_start_bar,
            pressure_end_bar=p_end,
            min_pressure_bar=min_pt.pressure_bar,
            max_pressure_bar=max_pt.pressure_bar,
            min_pressure_location_m=min_pt.distance_m,
            energy_profile=profile,
            method_used="Hazen-Williams" if method == "HW" else "Darcy-Weisbach",
        )
