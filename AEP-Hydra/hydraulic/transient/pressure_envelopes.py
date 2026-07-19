"""
AEP-Hydra — Enveloppes de pression min/max
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from .moc import MOCResult


@dataclass
class PressureEnvelopes:
    """Contient les profils d'enveloppe de pression min/max."""
    distance_m: np.ndarray
    elevation_m: np.ndarray
    min_pressure_bar: np.ndarray
    max_pressure_bar: np.ndarray

    @staticmethod
    def from_moc_result(result: MOCResult) -> "PressureEnvelopes":
        """Calcule les enveloppes à partir d'un résultat de simulation MOC."""
        all_pressures = np.array([ts.pressure_bar for ts in result.time_steps])
        min_p = np.min(all_pressures, axis=0)
        max_p = np.max(all_pressures, axis=0)
        return PressureEnvelopes(result.distance_profile_m, result.elevation_profile_m, min_p, max_p)