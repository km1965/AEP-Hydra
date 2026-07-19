"""
AEP-Hydra — Modèle Réseau orienté (conduites de refoulement)
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict

from .pipe import Pipe
from .node import Node
from .pump import Pump
from .valve import Valve
from .reservoir import Reservoir
from .hydropneumatic_tank import HydropneumaticTank


@dataclass
class Network:
    """Réseau de conduites de refoulement AEP"""

    name: str
    pipes: List[Pipe] = field(default_factory=list)
    nodes: List[Node] = field(default_factory=list)
    pumps: List[Pump] = field(default_factory=list)
    valves: List[Valve] = field(default_factory=list)
    reservoirs: List[Reservoir] = field(default_factory=list)
    tanks: List[HydropneumaticTank] = field(default_factory=list)

    def add_pipe(self, pipe: Pipe) -> None:
        self.pipes.append(pipe)

    def add_node(self, node: Node) -> None:
        self.nodes.append(node)

    def add_pump(self, pump: Pump) -> None:
        self.pumps.append(pump)

    def add_valve(self, valve: Valve) -> None:
        self.valves.append(valve)

    def add_reservoir(self, reservoir: Reservoir) -> None:
        self.reservoirs.append(reservoir)

    def add_tank(self, tank: HydropneumaticTank) -> None:
        self.tanks.append(tank)

    def get_pipe(self, pipe_id: str) -> Optional[Pipe]:
        for p in self.pipes:
            if p.id == pipe_id:
                return p
        return None

    def get_node(self, node_id: str) -> Optional[Node]:
        for n in self.nodes:
            if n.id == node_id:
                return n
        return None

    def total_length(self) -> float:
        return sum(p.length_m for p in self.pipes)

    def total_head_loss_hw(self) -> float:
        return sum(p.head_loss_hazen_williams() for p in self.pipes)

    def total_head_loss_dw(self) -> float:
        return sum(p.head_loss_darcy_weisbach() for p in self.pipes)

    def min_pressure(self) -> float:
        pressures = []
        for p in self.pipes:
            if p.pressure_start_bar > 0:
                pressures.append(p.pressure_start_bar)
        return min(pressures) if pressures else 0.0

    def max_velocity(self) -> float:
        velocities = [p.velocity_ms for p in self.pipes if p.velocity_ms > 0]
        return max(velocities) if velocities else 0.0

    def validate(self) -> List[str]:
        """Valide la cohérence du réseau"""
        errors = []
        for p in self.pipes:
            if p.length_m <= 0:
                errors.append(f"Conduite {p.id}: longueur invalide ({p.length_m} m)")
            if p.di_mm <= 0:
                errors.append(f"Conduite {p.id}: diamètre invalide ({p.di_mm} mm)")
            if p.flow_rate_m3s < 0:
                errors.append(f"Conduite {p.id}: débit négatif ({p.flow_rate_m3s} m³/s)")
            v = p.velocity_ms
            if v > 3.0:
                errors.append(f"Conduite {p.id}: vitesse trop élevée ({v:.2f} m/s > 3 m/s)")
        return errors

    def summary(self) -> Dict:
        return {
            "name": self.name,
            "n_pipes": len(self.pipes),
            "n_nodes": len(self.nodes),
            "n_pumps": len(self.pumps),
            "n_valves": len(self.valves),
            "n_reservoirs": len(self.reservoirs),
            "n_tanks": len(self.tanks),
            "total_length_m": self.total_length(),
            "total_head_loss_hw_m": self.total_head_loss_hw(),
        }
