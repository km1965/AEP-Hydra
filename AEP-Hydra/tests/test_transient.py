"""
AEP-Hydra — Tests unitaires Régime transitoire
"""

import unittest
import sys
import os
import math

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from hydraulic.transient.wave_speed import WaveSpeed
from hydraulic.transient.joukowsky import Joukowsky
from hydraulic.transient.moc import MethodOfCharacteristics
from hydraulic.transient.tank_boundary import TankBoundary
from hydraulic.transient.valve_closure import ValveClosure
from hydraulic.transient.simplified_model import SimplifiedModel


class TestWaveSpeed(unittest.TestCase):

    def test_speed_steel(self):
        c = WaveSpeed.speed_steel(diameter_m=0.3097, thickness_m=0.0071)
        self.assertGreater(c, 800)
        self.assertLess(c, 1500)

    def test_speed_pehd(self):
        c = WaveSpeed.speed_pehd(diameter_m=0.2132, thickness_m=0.0184)
        self.assertGreater(c, 200)
        self.assertLess(c, 600)

    def test_speed_prv(self):
        c = WaveSpeed.speed_prv(diameter_m=0.1808, thickness_m=0.0096)
        self.assertGreater(c, 300)
        self.assertLess(c, 700)

    def test_speed_pvc(self):
        c = WaveSpeed.speed_pvc(diameter_m=0.20, thickness_m=0.01)
        self.assertGreater(c, 200)
        self.assertLess(c, 600)

    def test_speed_cast_iron(self):
        c = WaveSpeed.speed_cast_iron(diameter_m=0.3, thickness_m=0.008)
        self.assertGreater(c, 800)
        self.assertLess(c, 1500)

    def test_compute(self):
        result = WaveSpeed.compute(
            diameter_m=0.3, thickness_m=0.008,
            elastic_modulus_mpa=210000, material="Acier"
        )
        self.assertEqual(result.material, "Acier")
        self.assertGreater(result.wave_speed_ms, 800)

    def test_courant_condition(self):
        dt = WaveSpeed.courant_condition(celerity_ms=1200, delta_x_m=100)
        self.assertAlmostEqual(dt, 100 / 1200, places=5)

    def test_invalid_input(self):
        c = WaveSpeed.speed(bulk_modulus_pa=2.19e9, elastic_modulus_pa=210e9,
                            diameter_m=0, thickness_m=0)
        self.assertEqual(c, 1482)


class TestJoukowsky(unittest.TestCase):

    def test_pressure_surge(self):
        dp = Joukowsky.pressure_surge(wave_speed_ms=1200, delta_velocity_ms=2.0)
        expected = 998.2 * 1200 * 2.0 / 1e5
        self.assertAlmostEqual(dp, expected, places=1)

    def test_head_surge(self):
        dh = Joukowsky.head_surge(wave_speed_ms=1200, delta_velocity_ms=2.0)
        expected = 1200 * 2.0 / 9.81
        self.assertAlmostEqual(dh, expected, places=1)

    def test_compute(self):
        result = Joukowsky.compute(
            wave_speed_ms=1200, velocity_initial_ms=2.0,
            velocity_final_ms=0.0, initial_pressure_bar=5.0
        )
        self.assertGreater(result.delta_pressure_bar, 0)
        self.assertGreater(result.max_pressure_bar, 5.0)
        self.assertLess(result.min_pressure_bar, 5.0)

    def test_closure_time_threshold(self):
        tc = Joukowsky.closure_time_threshold(pipe_length_m=2000, wave_speed_ms=1200)
        expected = 2 * 2000 / 1200
        self.assertAlmostEqual(tc, expected, places=2)

    def test_rapid_closure(self):
        self.assertTrue(Joukowsky.is_rapid_closure(2.0, 2000, 1200))
        self.assertFalse(Joukowsky.is_rapid_closure(10.0, 2000, 1200))

    def test_allievi_pressure(self):
        p = Joukowsky.allievi_pressure(
            wave_speed_ms=1200, pipe_length_m=2000,
            closure_time_s=10, velocity_initial_ms=2.0,
            initial_pressure_bar=5.0, time_s=5.0
        )
        self.assertGreater(p, 0)


class TestMethodOfCharacteristics(unittest.TestCase):

    def test_create_grid(self):
        grid = MethodOfCharacteristics.create_grid(total_length=2000, n_segments=50, celerity=1200)
        self.assertEqual(grid.n_segments, 50)
        self.assertEqual(grid.total_length, 2000)
        self.assertAlmostEqual(grid.delta_x, 40.0)
        self.assertAlmostEqual(grid.delta_t, 40.0 / 1200)
        self.assertAlmostEqual(grid.cfl, 1.0)

    def test_initial_condition(self):
        grid = MethodOfCharacteristics.create_grid(2000, 50, 1200)
        ic = MethodOfCharacteristics.initial_condition(grid, velocity_0=2.0, head_0=150)
        self.assertEqual(len(ic.head), 51)
        self.assertEqual(len(ic.velocity), 51)

    def test_solve_simple(self):
        result = MethodOfCharacteristics.solve(
            total_length=2000, celerity=1200, diameter_m=0.3,
            velocity_0=2.0, head_upstream=150, head_downstream=120,
            friction_factor=0.015, simulation_time_s=1.0, n_segments=20,
            elevation_start_m=0.0, elevation_end_m=0.0
        )
        self.assertIsNotNone(result)
        self.assertGreater(len(result.time_steps), 1)
        self.assertGreater(result.max_pressure_bar, 0)

    def test_cfl_condition(self):
        result = MethodOfCharacteristics.solve(
            total_length=2000, celerity=1200, diameter_m=0.3,
            velocity_0=2.0, head_upstream=150, head_downstream=120,
            friction_factor=0.015, simulation_time_s=0.5, n_segments=20,
            elevation_start_m=0.0, elevation_end_m=0.0
        )
        self.assertAlmostEqual(result.grid.cfl, 1.0, places=1)

    def test_pressure_calculation_with_elevation(self):
        # Vérifie que la pression est calculée avec l'altitude z et non la distance x
        result = MethodOfCharacteristics.solve(
            total_length=2000, celerity=1200, diameter_m=0.3,
            velocity_0=2.0, head_upstream=150, head_downstream=120,
            friction_factor=0.015, simulation_time_s=1.0, n_segments=20,
            elevation_start_m=50.0, elevation_end_m=100.0
        )
        
        # À t=0, la conduite est initialisée à head_downstream = 120.0 m partout
        # À l'origine (x=0, z=50), la pression initiale devrait donc être d'environ (120.0 - 50.0) * rho * g
        p_init_upstream = result.time_steps[0].pressure_bar[0]
        expected_upstream_t0 = (120.0 - 50.0) * 998.2 * 9.81 / 1e5
        self.assertAlmostEqual(p_init_upstream, expected_upstream_t0, places=2)

        # À l'extrémité (x=2000, z=100), la charge vaut 120m, la pression initiale devrait être d'environ 1.96 bar
        p_init_downstream = result.time_steps[0].pressure_bar[-1]
        expected_downstream = (120.0 - 100.0) * 998.2 * 9.81 / 1e5
        self.assertAlmostEqual(p_init_downstream, expected_downstream, places=2)

        # Au premier pas de temps (t > 0), la condition limite amont impose head_upstream = 150.0 m
        # À l'origine (x=0, z=50), la pression devrait maintenant être d'environ (150.0 - 50.0) * rho * g
        p_t1_upstream = result.time_steps[1].pressure_bar[0]
        expected_upstream_t1 = (150.0 - 50.0) * 998.2 * 9.81 / 1e5
        self.assertAlmostEqual(p_t1_upstream, expected_upstream_t1, places=2)




class TestTankBoundary(unittest.TestCase):

    def test_creation(self):
        tank = TankBoundary(
            volume_total_m3=0.5, volume_air_initial_m3=0.25,
            precharge_bar=2.0, elevation_m=130, polytropic_index=1.4
        )
        self.assertIsNotNone(tank)

    def test_update(self):
        tank = TankBoundary(
            volume_total_m3=0.5, volume_air_initial_m3=0.25,
            precharge_bar=2.0, elevation_m=130, polytropic_index=1.4
        )
        state = tank.update(dt=0.01, flow_rate_m3s=0.01)
        self.assertGreater(state.pressure_bar, 0)
        self.assertGreater(state.head_m, 0)

    def test_polytropic_compression(self):
        tank = TankBoundary(
            volume_total_m3=0.5, volume_air_initial_m3=0.25,
            precharge_bar=2.0, elevation_m=130, polytropic_index=1.4
        )
        state = tank.update(dt=0.1, flow_rate_m3s=0.05)
        self.assertGreater(state.pressure_bar, 2.0)


class TestValveClosure(unittest.TestCase):

    def test_generate_profile_lineaire(self):
        profile = ValveClosure.generate_profile(closure_time_s=5.0, closure_type="lineaire", n_points=10)
        self.assertEqual(len(profile), 11)
        self.assertAlmostEqual(profile[0].tau, 1.0)
        self.assertAlmostEqual(profile[10].tau, 0.0)

    def test_generate_profile_rapide(self):
        profile = ValveClosure.generate_profile(closure_time_s=5.0, closure_type="rapide", n_points=10)
        self.assertEqual(len(profile), 11)

    def test_generate_profile_lente(self):
        profile = ValveClosure.generate_profile(closure_time_s=5.0, closure_type="lente", n_points=10)
        self.assertEqual(len(profile), 11)

    def test_critical_time(self):
        tc = ValveClosure.critical_time(length_m=2000, celerity=1200)
        expected = 2 * 2000 / 1200
        self.assertAlmostEqual(tc, expected, places=2)

    def test_is_rapid(self):
        self.assertTrue(ValveClosure.is_rapid_closure(2.0, 2000, 1200))
        self.assertFalse(ValveClosure.is_rapid_closure(10.0, 2000, 1200))


class TestSimplifiedModel(unittest.TestCase):

    def test_compute(self):
        result = SimplifiedModel.compute(length_m=2000, wave_speed_ms=1200, velocity_0=2.0)
        self.assertGreater(result.fundamental_frequency_hz, 0)
        self.assertGreater(result.period_s, 0)
        self.assertGreater(result.max_pressure_surge_bar, 0)
        self.assertGreater(result.critical_closure_time_s, 0)

    def test_frequency(self):
        result = SimplifiedModel.compute(length_m=2000, wave_speed_ms=1200, velocity_0=2.0)
        expected_freq = 1200 / (4 * 2000)
        self.assertAlmostEqual(result.fundamental_frequency_hz, expected_freq, places=4)

    def test_period(self):
        result = SimplifiedModel.compute(length_m=2000, wave_speed_ms=1200, velocity_0=2.0)
        expected_T = 4 * 2000 / 1200
        self.assertAlmostEqual(result.period_s, expected_T, places=2)


if __name__ == "__main__":
    unittest.main()
