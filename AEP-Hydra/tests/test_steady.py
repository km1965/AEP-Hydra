"""
AEP-Hydra — Tests unitaires Régime permanent
"""

import unittest
import sys
import os
import math

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from hydraulic.steady.hazen_williams import HazenWilliams
from hydraulic.steady.colebrook import ColebrookWhite
from hydraulic.steady.darcy_weisbach import DarcyWeisbach
from hydraulic.steady.energy_line import EnergyLine
from hydraulic.steady.solver_steady import SteadyStateSolver


class TestHazenWilliams(unittest.TestCase):

    def test_head_loss(self):
        hl = HazenWilliams.head_loss(length_m=1000, flow_rate_m3s=0.1,
                                     c_coefficient=130, diameter_m=0.3)
        self.assertGreater(hl, 0)
        self.assertLess(hl, 200)

    def test_velocity(self):
        v = HazenWilliams.velocity(flow_rate_m3s=0.1, diameter_m=0.3)
        expected = 0.1 / (math.pi * 0.3 ** 2 / 4.0)
        self.assertAlmostEqual(v, expected, places=3)

    def test_flow_rate_from_head_loss(self):
        q = HazenWilliams.flow_rate_from_head_loss(
            length_m=1000, head_loss_m=10, c_coefficient=130, diameter_m=0.3
        )
        self.assertGreater(q, 0)
        self.assertLess(q, 1)

    def test_compute(self):
        result = HazenWilliams.compute(length_m=1000, flow_rate_m3s=0.1,
                                       c_coefficient=130, diameter_m=0.3)
        self.assertGreater(result.head_loss_m, 0)
        self.assertGreater(result.velocity_ms, 0)
        self.assertEqual(result.method, "Hazen-Williams")

    def test_zero_flow(self):
        self.assertEqual(HazenWilliams.head_loss(1000, 0, 130, 0.3), 0.0)


class TestColebrookWhite(unittest.TestCase):

    def test_friction_factor_smooth(self):
        f = ColebrookWhite.friction_factor(reynolds=1e6, relative_roughness=0.0)
        self.assertGreater(f, 0)
        self.assertLess(f, 0.05)

    def test_friction_factor_rough(self):
        f = ColebrookWhite.friction_factor(reynolds=1e6, relative_roughness=0.01)
        self.assertGreater(f, 0.01)

    def test_laminar(self):
        f = ColebrookWhite.friction_factor(reynolds=1000, relative_roughness=0.01)
        expected = 64.0 / 1000
        self.assertAlmostEqual(f, expected, places=4)

    def test_swamee_jain(self):
        f = ColebrookWhite.swamee_jain(reynolds=1e6, relative_roughness=0.001)
        self.assertGreater(f, 0)


class TestDarcyWeisbach(unittest.TestCase):

    def test_head_loss(self):
        hl = DarcyWeisbach.head_loss(
            length_m=1000, diameter_m=0.3, velocity_ms=2.0, friction_factor=0.02
        )
        expected = 0.02 * (1000 / 0.3) * (2.0 ** 2) / (2 * 9.81)
        self.assertAlmostEqual(hl, expected, places=2)

    def test_head_loss_from_flow(self):
        hl = DarcyWeisbach.head_loss_from_flow(
            length_m=1000, diameter_m=0.3, flow_rate_m3s=0.1,
            roughness_epsilon_m=0.045e-3, viscosity_m2s=1e-6
        )
        self.assertGreater(hl, 0)

    def test_compute(self):
        result = DarcyWeisbach.compute(
            length_m=1000, diameter_m=0.3, flow_rate_m3s=0.1,
            roughness_epsilon_m=0.045e-3
        )
        self.assertGreater(result.head_loss_m, 0)
        self.assertGreater(result.velocity_ms, 0)
        self.assertGreater(result.friction_factor, 0)

    def test_zero_flow(self):
        self.assertEqual(
            DarcyWeisbach.head_loss(1000, 0.3, 0.0, 0.02), 0.0
        )


class TestEnergyLine(unittest.TestCase):

    def test_hgl(self):
        hgl = EnergyLine.hydraulic_grade_line(elevation_m=100, pressure_bar=5.0)
        expected = 100 + 5 * 1e5 / (998.2 * 9.81)
        self.assertAlmostEqual(hgl, expected, places=1)

    def test_egl(self):
        egl = EnergyLine.energy_grade_line(elevation_m=100, pressure_bar=5.0, velocity_ms=2.0)
        expected_hgl = 100 + 5 * 1e5 / (998.2 * 9.81)
        expected_vel = 2.0 ** 2 / (2 * 9.81)
        self.assertAlmostEqual(egl, expected_hgl + expected_vel, places=1)

    def test_pressure_from_hgl(self):
        p = EnergyLine.pressure_from_hgl(elevation_m=100, hgl_m=150)
        expected = (150 - 100) * 998.2 * 9.81 / 1e5
        self.assertAlmostEqual(p, expected, places=1)

    def test_profile(self):
        profile = EnergyLine.profile(
            pipe_length_m=2000, elevation_start_m=100, elevation_end_m=120,
            pressure_start_bar=5.0, flow_rate_m3s=0.1, diameter_m=0.3,
            head_loss_total_m=10, n_points=10
        )
        self.assertEqual(len(profile), 11)
        self.assertEqual(profile[0].distance_m, 0)
        self.assertEqual(profile[-1].distance_m, 2000)

    def test_min_max_pressure(self):
        profile = EnergyLine.profile(
            pipe_length_m=2000, elevation_start_m=100, elevation_end_m=150,
            pressure_start_bar=5.0, flow_rate_m3s=0.1, diameter_m=0.3,
            head_loss_total_m=20, n_points=20
        )
        min_pt = EnergyLine.min_pressure_point(profile)
        max_pt = EnergyLine.max_pressure_point(profile)
        self.assertLessEqual(min_pt.pressure_bar, max_pt.pressure_bar)

    def test_validate_pressure(self):
        profile = EnergyLine.profile(
            pipe_length_m=2000, elevation_start_m=100, elevation_end_m=120,
            pressure_start_bar=5.0, flow_rate_m3s=0.1, diameter_m=0.3,
            head_loss_total_m=10, n_points=20
        )
        errors = EnergyLine.validate_pressure(profile, min_pressure_bar=0.5, max_pressure_bar=25)
        self.assertIsInstance(errors, list)


class TestSteadyStateSolver(unittest.TestCase):

    def test_solve_direct_flow_hw(self):
        result = SteadyStateSolver.solve_direct_flow(
            length_m=2000, diameter_m=0.3, c_hazen_williams=130,
            elevation_start_m=100, elevation_end_m=120,
            pressure_start_bar=5.0, flow_rate_m3s=0.1, method="HW",
            roughness_epsilon_m=0.045e-3,
        )
        self.assertIsNotNone(result)
        self.assertGreater(result.velocity_ms, 0)
        self.assertGreater(result.head_loss_hw_m, 0)

    def test_solve_direct_flow_dw(self):
        result = SteadyStateSolver.solve_direct_flow(
            length_m=2000, diameter_m=0.3, c_hazen_williams=130,
            elevation_start_m=100, elevation_end_m=120,
            pressure_start_bar=5.0, flow_rate_m3s=0.1, method="DW",
            roughness_epsilon_m=0.045e-3,
        )
        self.assertIsNotNone(result)
        self.assertGreater(result.head_loss_dw_m, 0)

    def test_energy_profile_generated(self):
        result = SteadyStateSolver.solve_direct_flow(
            length_m=2000, diameter_m=0.3, c_hazen_williams=130,
            elevation_start_m=100, elevation_end_m=120,
            pressure_start_bar=5.0, flow_rate_m3s=0.1, method="HW",
            roughness_epsilon_m=0.045e-3,
        )
        self.assertGreater(len(result.energy_profile), 0)


if __name__ == "__main__":
    unittest.main()
