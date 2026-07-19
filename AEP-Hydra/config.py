"""
AEP-Hydra — Constantes physiques et configuration
"""

import os

# === PHYSIQUE ===
GRAVITY = 9.81                    # g (m/s²)
DENSITY_WATER_20C = 998.2         # ρ eau à 20°C (kg/m³)
VISCOSITY_KINEMATIC_20C = 1.004e-6  # ν eau à 20°C (m²/s)
BULK_MODULUS_WATER = 2.19e9       # K eau (Pa) = 2.19 GPa
SOUND_SPEED_WATER = 1482          # Vitesse du son dans l'eau à 20°C (m/s)

# === CONVERSIONS ===
BAR_TO_PA = 1e5                   # 1 bar = 100 000 Pa
PA_TO_BAR = 1e-5
MM_TO_M = 1e-3
M_TO_MM = 1e3
LPS_TO_M3S = 1e-3                 # 1 L/s = 0.001 m³/s
M3H_TO_M3S = 1.0 / 3600.0        # 1 m³/h = 1/3600 m³/s
LPM_TO_M3S = 1e-3 / 60.0         # 1 L/min = 1/(60×1000) m³/s

# === HAZEN-WILLIAMS ===
HW_EXPONENT_Q = 1.852
HW_EXPONENT_D = 4.87
HW_COEFFICIENT = 10.67            # Formule SI

# === BASE DE DONNÉES ===
DB_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILENAME = "aep_hydra.db"
DB_PATH = os.path.join(DB_DIR, DB_FILENAME)

# === LIMITES TECHNIQUES AEP ===
MIN_VELOCITY_MS = 0.5             # Vitesse minimale (m/s)
MAX_VELOCITY_MS = 3.0             # Vitesse maximale (m/s)
MIN_PRESSURE_BAR = 0.5            # Pression minimale de service (bar)
MAX_PRESSURE_BAR = 25.0           # Pression maximale de service (bar)
MAX_HL_RATIO = 0.3                # Perte de charge max / élévation (ratio)

# === BALLON ANTI-BÉLIER ===
POLYTROPIC_AIR = 1.4              # Indice polytrope adiabatique
POLYTROPIC_WATER = 1.0            # Indice polytrope isotherme
