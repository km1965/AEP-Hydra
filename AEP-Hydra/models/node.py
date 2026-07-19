"""
AEP-Hydra — Modèle Nœud de réseau
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class Node:
    """Nœud du réseau de conduites"""

    id: str
    name: str
    elevation_m: float
    node_type: str = "jonction"

    def is_reservoir(self) -> bool:
        return self.node_type == "reservoir"

    def is_pump_station(self) -> bool:
        return self.node_type == "station"

    def is_junction(self) -> bool:
        return self.node_type == "jonction"

    def is_tank(self) -> bool:
        return self.node_type == "tank"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "elevation_m": self.elevation_m,
            "node_type": self.node_type,
        }
