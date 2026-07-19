"""
AEP-Hydra — Méthode des Caractéristiques (MOC)
Résolution du water hammer en conduites élastiques
C+ : H_P = H_A + (c/g)(V_P - V_A) - h_f
C- : H_P = H_B - (c/g)(V_P - V_B) + h_f
"""

import math
import numpy as np
from dataclasses import dataclass, field
from typing import List, Optional, Callable


@dataclass
class MOCGrid:
    """Grille de discrétisation MOC"""
    n_segments: int
    delta_x: float
    delta_t: float
    total_length: float
    celerity: float
    cfl: float


@dataclass
class MOCTimeStep:
    """Pas de temps MOC"""
    time_s: float
    head: np.ndarray
    velocity: np.ndarray
    pressure_bar: np.ndarray


@dataclass
class MOCResult:
    """Résultat complet de la simulation MOC"""
    grid: MOCGrid
    time_steps: List[MOCTimeStep]
    max_pressure_bar: float
    min_pressure_bar: float
    max_head_m: float
    min_head_m: float
    max_pressure_time_s: float
    min_pressure_time_s: float
    max_pressure_location_m: float
    min_pressure_location_m: float
    warnings: List[str] = field(default_factory=list)


class MethodOfCharacteristics:
    """Méthode des Caractéristiques (MOC) pour le water hammer"""

    GRAVITY = 9.81
    DENSITY = 998.2

    @staticmethod
    def create_grid(total_length: float, n_segments: int,
                    celerity: float) -> MOCGrid:
        """Crée la grille de discrétisation"""
        delta_x = total_length / n_segments
        delta_t = delta_x / celerity
        cfl = celerity * delta_t / delta_x
        return MOCGrid(
            n_segments=n_segments,
            delta_x=delta_x,
            delta_t=delta_t,
            total_length=total_length,
            celerity=celerity,
            cfl=cfl,
        )

    @staticmethod
    def initial_condition(grid: MOCGrid, velocity_0: float,
                          head_0: float) -> MOCTimeStep:
        """Condition initiale uniforme"""
        n = grid.n_segments + 1
        return MOCTimeStep(
            time_s=0.0,
            head=np.full(n, head_0),
            velocity=np.full(n, velocity_0),
            pressure_bar=np.full(n, MethodOfCharacteristics._head_to_pressure(head_0, 0.0)),
        )

    @staticmethod
    def solve(
        total_length: float,
        celerity: float,
        diameter_m: float,
        velocity_0: float,
        head_upstream: float,
        head_downstream: float,
        friction_factor: float = 0.02,
        simulation_time_s: float = 10.0,
        n_segments: int = 50,
        upstream_bc: Optional[Callable] = None,
        downstream_bc: Optional[Callable] = None,
        elevation_start_m: float = 0.0,
        elevation_end_m: float = 0.0,
    ) -> MOCResult:
        """Résout le water hammer par MOC
        
        Args:
            total_length: Longueur conduite (m)
            celerity: Célérité onde (m/s)
            diameter_m: Diamètre intérieur (m)
            velocity_0: Vitesse initiale (m/s)
            head_upstream: Charge amont (m) — réservoir
            head_downstream: Charge aval (m) — réservoir
            friction_factor: Facteur de Darcy
            simulation_time_s: Temps de simulation (s)
            n_segments: Nombre de segments
            upstream_bc: Condition limite amont (optionnel)
            downstream_bc: Condition limite aval (optionnel)
            elevation_start_m: Cote d'altitude au départ (m)
            elevation_end_m: Cote d'altitude à l'arrivée (m)
        """
        grid = MethodOfCharacteristics.create_grid(total_length, n_segments, celerity)
        dt = grid.delta_t
        dx = grid.delta_x
        c = celerity
        g = MethodOfCharacteristics.GRAVITY
        n_steps = int(simulation_time_s / dt)

        B = c / (g * MethodOfCharacteristics.DENSITY * math.pi * diameter_m ** 2 / 4.0)

        h = np.zeros(grid.n_segments + 1)
        v = np.zeros(grid.n_segments + 1)
        h[:] = head_downstream
        v[:] = velocity_0

        # Interpolation des altitudes des nœuds le long du profil
        elevations = np.array([
            elevation_start_m + (i / n_segments) * (elevation_end_m - elevation_start_m)
            for i in range(grid.n_segments + 1)
        ])

        time_steps = [MOCTimeStep(
            time_s=0.0,
            head=h.copy(),
            velocity=v.copy(),
            pressure_bar=np.array([MethodOfCharacteristics._head_to_pressure(hi, elevations[xi])
                                   for xi, hi in enumerate(h)]),
        )]

        max_p = 0.0
        min_p = 999.0
        max_t = 0.0
        min_t = 0.0
        max_loc = 0.0
        min_loc = 0.0

        for step in range(1, n_steps + 1):
            t = step * dt
            h_new = h.copy()
            v_new = v.copy()

            for i in range(1, grid.n_segments):
                r = friction_factor * dx * v[i-1] * abs(v[i-1]) / (g * diameter_m * 2)

                C_plus = h[i-1] + (c / g) * v[i-1] - r
                C_minus = h[i+1] - (c / g) * v[i+1] + r

                v_new[i] = (C_plus - C_minus) / (2 * c / g)
                h_new[i] = (C_plus + C_minus) / 2.0

            if upstream_bc is not None:
                h_new[0], v_new[0] = upstream_bc(t, h_new[1], v_new[1], c, g)
            else:
                h_new[0] = head_upstream
                v_new[0] = v_new[1] + (g / c) * (h_new[1] - head_upstream)

            if downstream_bc is not None:
                h_new[-1], v_new[-1] = downstream_bc(t, h_new[-2], v_new[-2], c, g)
            else:
                h_new[-1] = head_downstream
                v_new[-1] = v_new[-2] - (g / c) * (h_new[-2] - head_downstream)

            h = h_new
            v = v_new

            pressure = np.array([
                MethodOfCharacteristics._head_to_pressure(h[i], elevations[i])
                for i in range(len(h))
            ])

            ts = MOCTimeStep(
                time_s=t,
                head=h.copy(),
                velocity=v.copy(),
                pressure_bar=pressure.copy(),
            )
            time_steps.append(ts)

            step_max_p = np.max(pressure)
            step_min_p = np.min(pressure)
            if step_max_p > max_p:
                max_p = step_max_p
                max_t = t
                max_loc = np.argmax(pressure) * dx
            if step_min_p < min_p:
                min_p = step_min_p
                min_t = t
                min_loc = np.argmin(pressure) * dx

        warnings = []
        if grid.cfl > 1.0:
            warnings.append(f"CFL > 1 ({grid.cfl:.3f}) — instable !")

        return MOCResult(
            grid=grid,
            time_steps=time_steps,
            max_pressure_bar=max_p,
            min_pressure_bar=max_p if min_p > max_p else min_p,
            max_head_m=np.max([np.max(ts.head) for ts in time_steps]),
            min_head_m=np.min([np.min(ts.head) for ts in time_steps]),
            max_pressure_time_s=max_t,
            min_pressure_time_s=min_t,
            max_pressure_location_m=max_loc,
            min_pressure_location_m=min_loc,
            warnings=warnings,
        )

    @staticmethod
    def _head_to_pressure(head_m: float, elevation_m: float) -> float:
        """Convertit la charge en pression (bar)
        
        P = (H - z) * rho * g
        """
        rho_g = MethodOfCharacteristics.DENSITY * MethodOfCharacteristics.GRAVITY
        p_pa = (head_m - elevation_m) * rho_g
        return max(p_pa / 1e5, 0.0)
