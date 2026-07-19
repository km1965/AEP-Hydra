"""
AEP-Hydra — MOC Multi-Tronçons
Résolution du water hammer sur N conduites en série avec raccordements d'impédance.

Physique :
  À chaque jonction entre tronçon j et j+1 :
    - Condition C+ (depuis l'amont) : CP_j  = H[j,N] + B_j * Q[j,N]
    - Condition C- (depuis l'aval) : CM_j+1 = H[j+1,0] - B_{j+1} * Q[j+1,0]
  Continuité du débit : Q_P = Q_P (même débit aux deux côtés)
  Conservation de la charge :
    H_P = (CP_j * B_{j+1} + CM_{j+1} * B_j) / (B_j + B_{j+1})
    Q_P = (CP_j - H_P) / B_j

Référence : Wylie & Streeter, "Fluid Transients in Systems", 1993.
"""

from __future__ import annotations

import math
import numpy as np
from dataclasses import dataclass, field
from typing import List, Optional, Callable, Tuple

try:
    from models.pipe import Pipe
    from models.warnings import AppWarning, WarningCode
    from hydraulic.steady.colebrook import ColebrookWhite
    from config import GRAVITY, DENSITY_WATER_20C as DENSITY, BULK_MODULUS_WATER, VISCOSITY_KINEMATIC_20C
except ImportError:
    from ...models.pipe import Pipe
    from ...models.warnings import AppWarning, WarningCode
    from ..steady.colebrook import ColebrookWhite
    from ...config import GRAVITY, DENSITY_WATER_20C as DENSITY, BULK_MODULUS_WATER, VISCOSITY_KINEMATIC_20C

from .moc import MOCResult, MOCGrid, MOCTimeStep
from .wave_speed import WaveSpeed

GRAVITY  = GRAVITY
DENSITY  = DENSITY


@dataclass
class PipeSegmentGrid:
    """Grille de discrétisation pour un tronçon individuel"""
    pipe: Pipe
    n_segments: int       # nombre de mailles dans ce tronçon
    delta_x: float        # pas spatial (m)
    celerity: float       # célérité de l'onde (m/s)
    impedance: float      # B = c / (g * A)  [m·s/m³]
    friction_r: float     # R = f*dx/(2*g*D*A²)  [s²/m⁵]


def _wave_speed(pipe: Pipe) -> float:
    """Wrapper pour appeler le calcul de célérité centralisé."""
    return WaveSpeed.speed_from_pipe(pipe)


def _build_grids(pipes: List[Pipe], dt_common: float) -> List[PipeSegmentGrid]:
    """Construit les grilles pour chaque tronçon avec le Δt commun."""
    grids: List[PipeSegmentGrid] = []
    for pipe in pipes:
        c = WaveSpeed.speed_from_pipe(pipe)
        A = pipe.area_m2
        # N segments = arrondi tel que L/(N*c) ≈ dt_common
        n = max(1, round(pipe.length_m / (c * dt_common)))
        dx = pipe.length_m / n
        B  = c / (GRAVITY * A)          # impédance hydraulique
        # Le terme de friction R sera calculé dynamiquement dans la boucle MOC.
        # On initialise avec une valeur moyenne.
        f_init = 0.015
        R  = f_init * dx / (2.0 * GRAVITY * pipe.di_mm * 1e-3 * A * A)
        grids.append(PipeSegmentGrid(
            pipe=pipe,
            n_segments=n,
            delta_x=dx,
            celerity=c,
            impedance=B,
            friction_r=R,
        ))
    return grids


def _compute_dt_common(pipes: List[Pipe]) -> float:
    """Calcule le Δt commun optimal (CFL ≈ 1 sur tous les tronçons)."""
    dt_candidates = []
    for pipe in pipes:
        c = WaveSpeed.speed_from_pipe(pipe)
        # N entre 10 et 200
        for n in range(10, 201):
            dx = pipe.length_m / n
            dt_candidates.append(dx / c)
    # On veut un Δt commun qui soit un diviseur approximatif de tous les dt_j
    # Stratégie simple : prendre le minimum des dt à N=20
    dt_vals = []
    for pipe in pipes: 
        c = WaveSpeed.speed_from_pipe(pipe)
        n_try = max(10, min(100, int(pipe.length_m / 10)))
        dt_vals.append(pipe.length_m / (n_try * c))
    return min(dt_vals)


class MultiPipeMOC:
    """Méthode des Caractéristiques multi-tronçons (conduites en série).

    Résout le water hammer en prenant en compte les discontinuités d'impédance
    à chaque jonction entre deux conduites de caractéristiques différentes.
    """

    @staticmethod
    def solve(
        pipes: List[Pipe],
        flow_rate_m3s: float,
        head_upstream: float,
        head_downstream: float,
        simulation_time_s: float = 10.0,
        upstream_bc: Optional[Callable] = None,
        downstream_bc: Optional[Callable] = None,
    ) -> MOCResult:
        """Résout le transitoire sur N conduites en série.

        Args:
            pipes:             Liste de conduites dans l'ordre amont→aval
            flow_rate_m3s:    Débit initial (m³/s), uniforme (série)
            head_upstream:    Charge au réservoir amont (m)
            head_downstream:  Charge au réservoir aval  (m)
            simulation_time_s: Durée de simulation (s)
            upstream_bc:      Condition aux limites amont optionnelle
            downstream_bc:    Condition aux limites aval optionnelle

        Returns:
            MOCResult compatible avec l'affichage existant
        """
        if not pipes:
            raise ValueError("La liste de conduites est vide.")

        # ── Δt commun ───────────────────────────────────────────────────
        dt = _compute_dt_common(pipes)
        grids = _build_grids(pipes, dt)
        n_steps = max(1, int(simulation_time_s / dt))

        # ── Initialisation des grilles H et Q ───────────────────────────
        # H[j][i], Q[j][i] : charge et débit sur chaque tronçon
        H_segs: List[np.ndarray] = []
        Q_segs: List[np.ndarray] = []
        elev_segs: List[np.ndarray] = []

        for g in grids:
            n_pts = g.n_segments + 1
            H_segs.append(np.full(n_pts, head_downstream))
            Q_segs.append(np.full(n_pts, flow_rate_m3s))
            # Altitudes interpolées sur ce tronçon
            z_start = g.pipe.elevation_start_m
            z_end   = g.pipe.elevation_end_m
            elev_segs.append(np.linspace(z_start, z_end, n_pts))

        # ── Profil global pour les résultats ────────────────────────────
        total_n_pts = sum(g.n_segments + 1 for g in grids) - (len(grids) - 1)
        total_length = sum(p.length_m for p in pipes)

        # distance cumulée de chaque nœud global
        dist_global = _build_global_distance(grids)
        elev_global = _build_global_elevation(grids, elev_segs)

        def _pressure_global(H_segs, elev_segs) -> np.ndarray:
            """Calcule la pression globale en bar sur tout le linéaire."""
            rho_g = DENSITY_WATER_20C * GRAVITY
            out = []
            for j, (H, elev, g) in enumerate(zip(H_segs, elev_segs, grids)):
                start = 0 if j == 0 else 1  # évite double-comptage à la jonction
                for i in range(start, g.n_segments + 1):
                    p = max(0.0, (H[i] - elev[i]) * rho_g / 1e5)
                    out.append(p)
            return np.array(out)

        # Pas de temps initial (t=0)
        p0 = _pressure_global(H_segs, elev_segs)
        time_steps = [MOCTimeStep(
            time_s=0.0,
            head=_flatten_heads(H_segs, grids),
            velocity=np.full(total_n_pts, flow_rate_m3s / grids[0].pipe.area_m2),
            pressure_bar=p0,
        )]

        max_p = float(np.max(p0))
        min_p = float(np.min(p0))
        max_t = min_t = 0.0
        max_loc = min_loc = 0.0

        # ── Boucle temporelle ───────────────────────────────────────────
        for step in range(1, n_steps + 1):
            t = step * dt
            H_new = [h.copy() for h in H_segs]
            Q_new = [q.copy() for q in Q_segs]

            # ── Nœuds internes de chaque tronçon ────────────────────────
            for j, g in enumerate(grids):
                c  = g.celerity
                B  = g.impedance
                dx = g.delta_x
                H  = H_segs[j]
                Q  = Q_segs[j]
                A  = g.pipe.area_m2
                D  = g.pipe.di_mm * 1e-3
                eps_rel = (g.pipe.roughness_epsilon_mm * 1e-3) / D if D > 0 else 0

                for i in range(1, g.n_segments):
                    # Calcul dynamique du coefficient de frottement f
                    # pour les caractéristiques C+ et C-
                    v_p = Q[i-1] / A
                    re_p = abs(v_p) * D / VISCOSITY_KINEMATIC_20C
                    f_p = ColebrookWhite.friction_factor(re_p, eps_rel)
                    R_p = f_p * dx / (2.0 * GRAVITY * D * A * A)
                    Rq_p = R_p * Q[i-1] * abs(Q[i-1])

                    v_m = Q[i+1] / A
                    re_m = abs(v_m) * D / VISCOSITY_KINEMATIC_20C
                    f_m = ColebrookWhite.friction_factor(re_m, eps_rel)
                    R_m = f_m * dx / (2.0 * GRAVITY * D * A * A)
                    Rq_m = R_m * Q[i+1] * abs(Q[i+1])

                    CP = H[i-1] + B * Q[i-1] - Rq_p
                    CM = H[i+1] - B * Q[i+1] + Rq_m
                    H_new[j][i] = (CP + CM) * 0.5
                    Q_new[j][i] = (CP - CM) / (2.0 * B)

            # ── Condition limite amont (réservoir) ───────────────────────
            if upstream_bc is not None:
                H_new[0][0], Q_new[0][0] = upstream_bc(
                    t, H_new[0][1], Q_new[0][1], grids[0].celerity, GRAVITY
                )
            else:
                H_new[0][0] = head_upstream
                B0 = grids[0].impedance
                Rq0 = grids[0].friction_r * Q_segs[0][1] * abs(Q_segs[0][1])
                CM0 = H_segs[0][1] - B0 * Q_segs[0][1] + Rq0
                Q_new[0][0] = (head_upstream - CM0) / B0

            # ── Jonctions entre tronçons ─────────────────────────────────
            for j in range(len(grids) - 1):
                gA = grids[j]
                gB = grids[j + 1]
                HA = H_segs[j]
                QA = Q_segs[j]
                HB = H_segs[j + 1]
                QB = Q_segs[j + 1]

                # C+ depuis tronçon amont (i = N_j = dernier point)
                Rq_A = gA.friction_r * QA[-2] * abs(QA[-2])
                CP_A = HA[-2] + gA.impedance * QA[-2] - Rq_A

                # C- depuis tronçon aval (i = 0 = premier point)
                Rq_B = gB.friction_r * QB[1] * abs(QB[1])
                CM_B = HB[1] - gB.impedance * QB[1] + Rq_B

                # Raccordement d'impédance (Wylie & Streeter eq. 6.19)
                BA, BB = gA.impedance, gB.impedance
                H_P = (CP_A * BB + CM_B * BA) / (BA + BB)
                Q_P = (CP_A - H_P) / BA

                H_new[j][-1]  = H_P
                Q_new[j][-1]  = Q_P
                H_new[j+1][0] = H_P
                Q_new[j+1][0] = Q_P

            # ── Condition limite aval (réservoir) ────────────────────────
            if downstream_bc is not None:
                H_new[-1][-1], Q_new[-1][-1] = downstream_bc(
                    t, H_new[-1][-2], Q_new[-1][-2], grids[-1].celerity, GRAVITY
                )
            else:
                H_new[-1][-1] = head_downstream
                Bdn = grids[-1].impedance
                Rq_dn = grids[-1].friction_r * Q_segs[-1][-2] * abs(Q_segs[-1][-2])
                CP_dn = H_segs[-1][-2] + Bdn * Q_segs[-1][-2] - Rq_dn
                Q_new[-1][-1] = (CP_dn - head_downstream) / Bdn

            H_segs = H_new
            Q_segs = Q_new

            # ── Sauvegarde du pas ────────────────────────────────────────
            pressure = _pressure_global(H_segs, elev_segs)
            h_flat   = _flatten_heads(H_segs, grids)
            A_avg    = grids[0].pipe.area_m2   # section de référence
            v_flat   = np.array([
                q / grids[j].pipe.area_m2
                for j, g in enumerate(grids)
                for i, q in enumerate(
                    Q_segs[j][0:1] if j == 0 else Q_segs[j][1:]
                )
            ])

            ts = MOCTimeStep(
                time_s=t,
                head=h_flat,
                velocity=np.full(len(h_flat), flow_rate_m3s / A_avg),
                pressure_bar=pressure,
            )
            time_steps.append(ts)

            step_max = float(np.max(pressure))
            step_min = float(np.min(pressure))
            if step_max > max_p:
                max_p   = step_max
                max_t   = t
                idx_max = int(np.argmax(pressure))
                max_loc = dist_global[idx_max] if idx_max < len(dist_global) else total_length
            if step_min < min_p:
                min_p   = step_min
                min_t   = t
                idx_min = int(np.argmin(pressure))
                min_loc = dist_global[idx_min] if idx_min < len(dist_global) else 0.0

        # ── Grille synthétique pour MOCResult ────────────────────────────
        dx_avg = total_length / max(1, total_n_pts - 1)
        c_avg  = float(np.mean([g.celerity for g in grids]))
        grid_synth = MOCGrid(
            n_segments=total_n_pts - 1,
            delta_x=dx_avg,
            delta_t=dt,
            total_length=total_length,
            celerity=c_avg,
            cfl=c_avg * dt / dx_avg if dx_avg > 0 else 1.0,
        )

        warnings: List[AppWarning] = []
        for g in grids:
            actual_dt = g.delta_x / g.celerity
            cfl = g.celerity * dt / g.delta_x
            if cfl > 1.05:
                warnings.append(AppWarning(
                    code=WarningCode.CFL_EXCEEDED,
                    message=f"Tronçon '{g.pipe.id}' : CFL={cfl:.3f} > 1 — instabilité possible.",
                    source_id=g.pipe.id)
                )

        return MOCResult(
            grid=grid_synth,
            time_steps=time_steps,
            max_pressure_bar=max_p,
            min_pressure_bar=min_p,
            max_head_m=float(np.max([np.max(ts.head) for ts in time_steps])),
            min_head_m=float(np.min([np.min(ts.head) for ts in time_steps])),
            max_pressure_time_s=max_t,
            min_pressure_time_s=min_t,
            max_pressure_location_m=max_loc,
            min_pressure_location_m=min_loc,
            distance_profile_m=dist_global,
            elevation_profile_m=elev_global,
            warnings=warnings,
        )


# ── Utilitaires ─────────────────────────────────────────────────────────────

def _flatten_heads(H_segs: List[np.ndarray], grids: List[PipeSegmentGrid]) -> np.ndarray:
    """Concatène les tableaux de charge en évitant les doublons aux jonctions."""
    out = []
    for j, (H, g) in enumerate(zip(H_segs, grids)):
        start = 0 if j == 0 else 1
        out.extend(H[start:].tolist())
    return np.array(out)


def _build_global_distance(grids: List[PipeSegmentGrid]) -> np.ndarray:
    """Tableau de distances cumulées pour chaque nœud global."""
    out = []
    cumul = 0.0
    for j, g in enumerate(grids):
        start = 0 if j == 0 else 1
        for i in range(start, g.n_segments + 1):
            out.append(cumul + i * g.delta_x)
        cumul += g.pipe.length_m
    return np.array(out)


def _build_global_elevation(
    grids: List[PipeSegmentGrid],
    elev_segs: List[np.ndarray],
) -> np.ndarray:
    """Tableau d'altitudes pour chaque nœud global."""
    out = []
    for j, (g, elev) in enumerate(zip(grids, elev_segs)):
        start = 0 if j == 0 else 1
        out.extend(elev[start:].tolist())
    return np.array(out)


def get_wave_speeds(pipes: List[Pipe]) -> List[float]:
    """Retourne la célérité de l'onde pour chaque conduite (utile pour affichage)."""
    return [WaveSpeed.speed_from_pipe(p) for p in pipes]
