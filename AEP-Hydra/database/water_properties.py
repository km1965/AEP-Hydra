"""
AEP-Hydra — Propriétés physiques de l'eau
Données : température, densité, viscosité, module de compressibilité
"""

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class WaterState:
    """État thermodynamique de l'eau"""
    temperature_c: float
    density_kg_m3: float
    dynamic_viscosity_pa_s: float
    kinematic_viscosity_m2_s: float
    bulk_modulus_gpa: float
    vapor_pressure_bar: float
    sound_speed_ms: float

    @property
    def bulk_modulus_pa(self) -> float:
        """Module de compressibilité en Pa"""
        return self.bulk_modulus_gpa * 1e9


class WaterProperties:
    """Propriétés physiques de l'eau — tableau de référence"""

    @staticmethod
    def get_all() -> List[WaterState]:
        return [
            WaterState(
                temperature_c=5,
                density_kg_m3=999.9,
                dynamic_viscosity_pa_s=1.519e-3,
                kinematic_viscosity_m2_s=1.519e-6,
                bulk_modulus_gpa=2.05,
                vapor_pressure_bar=0.00872,
                sound_speed_ms=1407,
            ),
            WaterState(
                temperature_c=10,
                density_kg_m3=999.7,
                dynamic_viscosity_pa_s=1.307e-3,
                kinematic_viscosity_m2_s=1.307e-6,
                bulk_modulus_gpa=2.11,
                vapor_pressure_bar=0.01228,
                sound_speed_ms=1447,
            ),
            WaterState(
                temperature_c=15,
                density_kg_m3=999.1,
                dynamic_viscosity_pa_s=1.139e-3,
                kinematic_viscosity_m2_s=1.139e-6,
                bulk_modulus_gpa=2.15,
                vapor_pressure_bar=0.01705,
                sound_speed_ms=1481,
            ),
            WaterState(
                temperature_c=20,
                density_kg_m3=998.2,
                dynamic_viscosity_pa_s=1.002e-3,
                kinematic_viscosity_m2_s=1.004e-6,
                bulk_modulus_gpa=2.19,
                vapor_pressure_bar=0.02339,
                sound_speed_ms=1482,
            ),
            WaterState(
                temperature_c=25,
                density_kg_m3=997.0,
                dynamic_viscosity_pa_s=0.890e-3,
                kinematic_viscosity_m2_s=0.893e-6,
                bulk_modulus_gpa=2.23,
                vapor_pressure_bar=0.03169,
                sound_speed_ms=1497,
            ),
            WaterState(
                temperature_c=30,
                density_kg_m3=995.6,
                dynamic_viscosity_pa_s=0.798e-3,
                kinematic_viscosity_m2_s=0.801e-6,
                bulk_modulus_gpa=2.26,
                vapor_pressure_bar=0.04246,
                sound_speed_ms=1510,
            ),
        ]

    @staticmethod
    def get_by_temperature(temp_c: float) -> Optional[WaterState]:
        """Recherche exacte par température"""
        for w in WaterProperties.get_all():
            if abs(w.temperature_c - temp_c) < 0.01:
                return w
        return None

    @staticmethod
    def interpolate(temp_c: float) -> WaterState:
        """Interpolation linéaire entre deux températures"""
        states = WaterProperties.get_all()
        if temp_c <= states[0].temperature_c:
            return states[0]
        if temp_c >= states[-1].temperature_c:
            return states[-1]

        for i in range(len(states) - 1):
            w1 = states[i]
            w2 = states[i + 1]
            if w1.temperature_c <= temp_c <= w2.temperature_c:
                t = (temp_c - w1.temperature_c) / (w2.temperature_c - w1.temperature_c)
                return WaterState(
                    temperature_c=temp_c,
                    density_kg_m3=w1.density_kg_m3 + t * (w2.density_kg_m3 - w1.density_kg_m3),
                    dynamic_viscosity_pa_s=w1.dynamic_viscosity_pa_s + t * (w2.dynamic_viscosity_pa_s - w1.dynamic_viscosity_pa_s),
                    kinematic_viscosity_m2_s=w1.kinematic_viscosity_m2_s + t * (w2.kinematic_viscosity_m2_s - w1.kinematic_viscosity_m2_s),
                    bulk_modulus_gpa=w1.bulk_modulus_gpa + t * (w2.bulk_modulus_gpa - w1.bulk_modulus_gpa),
                    vapor_pressure_bar=w1.vapor_pressure_bar + t * (w2.vapor_pressure_bar - w1.vapor_pressure_bar),
                    sound_speed_ms=w1.sound_speed_ms + t * (w2.sound_speed_ms - w1.sound_speed_ms),
                )
        return states[-1]
