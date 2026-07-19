"""
AEP-Hydra — Modèles de données pour les avertissements
"""

from dataclasses import dataclass
from enum import Enum, auto
from typing import Optional


class WarningCode(Enum):
    """Codes pour les avertissements machine-lisibles."""
    UNKNOWN = auto()
    CFL_EXCEEDED = auto()
    CONNECTIVITY_GAP = auto()


@dataclass
class AppWarning:
    """Représente un avertissement structuré."""
    code: WarningCode
    message: str
    source_id: Optional[str] = None  # ex: ID de la conduite
    value: Optional[float] = None    # ex: valeur du CFL