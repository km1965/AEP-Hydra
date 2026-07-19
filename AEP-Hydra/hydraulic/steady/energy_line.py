"""
AEP-Hydra — Ligne d'énergie (EGL/HGL)
EGL : Z + P/(ρg) + V²/(2g)
HGL : Z + P/(ρg)
"""

import math
from dataclasses import dataclass
from typing import List


@dataclass
class EnergyLinePoint:
    """Point sur la ligne d'énergie"""
    distance_m: float
    elevation_m: float
    pressure_bar: float
    velocity_ms: float
    hgl_m: float
    egl_m: float
    head_loss_m: float


class EnergyLine:
    """Calcul de la ligne d'énergie et de la ligne piézométrique"""

    GRAVITY = 9.81
    DENSITY = 998.2
    BAR_TO_PA = 1e5

    @staticmethod
    def hydraulic_grade_line(elevation_m: float, pressure_bar: float) -> float:
        """Ligne piézométrique HGL = Z + P/(ρg) (m)"""
        return elevation_m + (pressure_bar * EnergyLine.BAR_TO_PA / (EnergyLine.DENSITY * EnergyLine.GRAVITY))

    @staticmethod
    def energy_grade_line(elevation_m: float, pressure_bar: float,
                          velocity_ms: float) -> float:
        """Ligne d'énergie totale EGL = Z + P/(ρg) + V²/(2g) (m)"""
        hgl = EnergyLine.hydraulic_grade_line(elevation_m, pressure_bar)
        velocity_head = velocity_ms ** 2 / (2 * EnergyLine.GRAVITY)
        return hgl + velocity_head

    @staticmethod
    def pressure_from_hgl(elevation_m: float, hgl_m: float) -> float:
        """Pression (bar) à partir de la HGL"""
        p_pa = (hgl_m - elevation_m) * EnergyLine.DENSITY * EnergyLine.GRAVITY
        return p_pa / EnergyLine.BAR_TO_PA

    @staticmethod
    def profile(pipe_length_m: float, elevation_start_m: float,
                elevation_end_m: float, pressure_start_bar: float,
                flow_rate_m3s: float, diameter_m: float,
                head_loss_total_m: float,
                n_points: int = 20) -> List[EnergyLinePoint]:
        """Profil HGL/EGL le long de la conduite
        
        Args:
            pipe_length_m: Longueur conduite (m)
            elevation_start_m: Cote amont (m)
            elevation_end_m: Cote aval (m)
            pressure_start_bar: Pression amont (bar)
            flow_rate_m3s: Débit (m³/s)
            diameter_m: Diamètre intérieur (m)
            head_loss_total_m: Perte de charge totale (m)
            n_points: Nombre de points
        """
        dx = pipe_length_m / n_points
        area = math.pi * diameter_m ** 2 / 4.0
        velocity = flow_rate_m3s / area if area > 0 else 0.0
        velocity_head = velocity ** 2 / (2 * EnergyLine.GRAVITY)

        points = []
        for i in range(n_points + 1):
            x = i * dx
            ratio = i / n_points

            z = elevation_start_m + ratio * (elevation_end_m - elevation_start_m)
            hl = head_loss_total_m * ratio

            hgl_start = EnergyLine.hydraulic_grade_line(elevation_start_m, pressure_start_bar)
            hgl_at_x = hgl_start - hl
            p_at_x = EnergyLine.pressure_from_hgl(z, hgl_at_x)
            egl_at_x = hgl_at_x + velocity_head

            points.append(EnergyLinePoint(
                distance_m=x,
                elevation_m=z,
                pressure_bar=max(p_at_x, 0.0),
                velocity_ms=velocity,
                hgl_m=hgl_at_x,
                egl_m=egl_at_x,
                head_loss_m=hl,
            ))
        return points

    @staticmethod
    def min_pressure_point(points: List[EnergyLinePoint]) -> EnergyLinePoint:
        """Point de pression minimale"""
        return min(points, key=lambda p: p.pressure_bar)

    @staticmethod
    def max_pressure_point(points: List[EnergyLinePoint]) -> EnergyLinePoint:
        """Point de pression maximale"""
        return max(points, key=lambda p: p.pressure_bar)

    @staticmethod
    def validate_pressure(points: List[EnergyLinePoint],
                          min_pressure_bar: float = 0.5,
                          max_pressure_bar: float = 25.0) -> List[str]:
        """Vérifie les contraintes de pression"""
        errors = []
        min_pt = EnergyLine.min_pressure_point(points)
        max_pt = EnergyLine.max_pressure_point(points)

        if min_pt.pressure_bar < min_pressure_bar:
            errors.append(
                f"Pression trop basse: {min_pt.pressure_bar:.2f} bar "
                f"à {min_pt.distance_m:.0f}m (min requis: {min_pressure_bar} bar)"
            )
        if max_pt.pressure_bar > max_pressure_bar:
            errors.append(
                f"Pression trop haute: {max_pt.pressure_bar:.2f} bar "
                f"à {max_pt.distance_m:.0f}m (max autorisé: {max_pressure_bar} bar)"
            )
        return errors
