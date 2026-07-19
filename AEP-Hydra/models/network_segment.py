"""
AEP-Hydra — Segment de réseau en série (multi-tronçons)
Agrège N conduites consécutives pour le profil en long variable.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List, Tuple, Optional

try:
    from models.pipe import Pipe
    from models.node import Node
except ImportError:
    from ..models.pipe import Pipe
    from ..models.node import Node


@dataclass
class SegmentSummary:
    """Résumé hydraulique du segment en série"""
    total_length_m: float
    total_head_loss_hw_m: float
    total_head_loss_dw_m: float
    min_di_mm: float
    max_di_mm: float
    materials: List[str]
    n_pipes: int
    elevation_start_m: float
    elevation_end_m: float
    elevation_delta_m: float


class NetworkSegment:
    """Ensemble de conduites en série représentant un profil en long variable."""

    def __init__(self, pipes: List[Pipe], nodes: Optional[List[Node]] = None):
        if not pipes:
            raise ValueError("Un NetworkSegment doit contenir au moins une conduite.")
        self.pipes = pipes
        self.nodes = nodes or []

    # ── Profil en long ─────────────────────────────────────────────────────

    def build_elevation_profile(self) -> List[Tuple[float, float]]:
        """Retourne la liste (distance_cumulée_m, altitude_m) pour tout le linéaire.

        Inclut le point de départ, toutes les jonctions, et le point d'arrivée.
        """
        profile: List[Tuple[float, float]] = []
        cumul = 0.0
        for i, pipe in enumerate(self.pipes):
            if i == 0:
                profile.append((0.0, pipe.elevation_start_m))
            cumul += pipe.length_m
            profile.append((cumul, pipe.elevation_end_m))
        return profile

    def interpolate_elevation(self, distance_m: float) -> float:
        """Interpole l'altitude NGF à une distance donnée depuis l'amont."""
        cumul = 0.0
        for pipe in self.pipes:
            pipe_end = cumul + pipe.length_m
            if distance_m <= pipe_end:
                ratio = (distance_m - cumul) / pipe.length_m
                return pipe.elevation_start_m + ratio * (
                    pipe.elevation_end_m - pipe.elevation_start_m
                )
            cumul = pipe_end
        # Au-delà → retourne l'altitude du point aval
        return self.pipes[-1].elevation_end_m

    # ── Propriétés globales ────────────────────────────────────────────────

    @property
    def total_length_m(self) -> float:
        return sum(p.length_m for p in self.pipes)

    @property
    def elevation_start_m(self) -> float:
        return self.pipes[0].elevation_start_m

    @property
    def elevation_end_m(self) -> float:
        return self.pipes[-1].elevation_end_m

    @property
    def min_di_mm(self) -> float:
        return min(p.di_mm for p in self.pipes)

    @property
    def max_di_mm(self) -> float:
        return max(p.di_mm for p in self.pipes)

    @property
    def materials(self) -> List[str]:
        seen = []
        for p in self.pipes:
            if p.material not in seen:
                seen.append(p.material)
        return seen

    # ── Calculs hydrauliques ───────────────────────────────────────────────

    def set_flow_rate(self, flow_rate_m3s: float) -> None:
        """Applique un débit uniforme (série) à toutes les conduites."""
        for pipe in self.pipes:
            pipe.flow_rate_m3s = flow_rate_m3s

    def total_head_loss_hw(self) -> float:
        return sum(p.head_loss_hazen_williams() for p in self.pipes)

    def total_head_loss_dw(self, friction_factors: Optional[List[float]] = None) -> float:
        if friction_factors and len(friction_factors) == len(self.pipes):
            return sum(p.head_loss_darcy_weisbach(f) for p, f in
                       zip(self.pipes, friction_factors))
        return sum(p.head_loss_darcy_weisbach() for p in self.pipes)

    def compute_hgl_profile(
        self,
        head_upstream_m: float,
        method: str = "HW",
    ) -> List[Tuple[float, float, float]]:
        """Calcule la ligne piézométrique (HGL) sur le profil en long.

        Args:
            head_upstream_m: Charge piézométrique en tête de réseau (m)
            method: 'HW' (Hazen-Williams) ou 'DW' (Darcy-Weisbach)

        Returns:
            Liste de (distance_m, hgl_m, pression_bar) à chaque nœud
        """
        result: List[Tuple[float, float, float]] = []
        rho_g = 998.2 * 9.81
        current_head = head_upstream_m
        cumul = 0.0

        # Point amont
        z0 = self.pipes[0].elevation_start_m
        p0 = max(0.0, (current_head - z0) * rho_g / 1e5)
        result.append((0.0, current_head, p0))

        for pipe in self.pipes:
            hl = (pipe.head_loss_hazen_williams() if method == "HW"
                  else pipe.head_loss_darcy_weisbach())
            current_head -= hl
            cumul += pipe.length_m
            z = pipe.elevation_end_m
            p = max(0.0, (current_head - z) * rho_g / 1e5)
            result.append((cumul, current_head, p))

        return result

    def summary(self) -> SegmentSummary:
        return SegmentSummary(
            total_length_m=self.total_length_m,
            total_head_loss_hw_m=self.total_head_loss_hw(),
            total_head_loss_dw_m=self.total_head_loss_dw(),
            min_di_mm=self.min_di_mm,
            max_di_mm=self.max_di_mm,
            materials=self.materials,
            n_pipes=len(self.pipes),
            elevation_start_m=self.elevation_start_m,
            elevation_end_m=self.elevation_end_m,
            elevation_delta_m=self.elevation_end_m - self.elevation_start_m,
        )
