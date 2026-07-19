"""
AEP-Hydra — Tests unitaires Modèles de données
"""

import unittest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from models.pipe import Pipe
from models.pump import Pump
from models.valve import Valve
from models.reservoir import Reservoir
from models.hydropneumatic_tank import HydropneumaticTank
from models.node import Node
from models.network import Network


class TestPipe(unittest.TestCase):

    def _make_pipe(self, **kwargs):
        defaults = dict(
            id="P1", material="Acier soudé", dn_mm=300, di_mm=309.7,
            length_m=2000, c_hazen_williams=130, roughness_epsilon_mm=0.045,
            elastic_modulus_mpa=210000, elevation_start_m=100, elevation_end_m=120,
            flow_rate_m3s=0.1, pressure_start_bar=5.0, wall_thickness_mm=7.1,
        )
        defaults.update(kwargs)
        return Pipe(**defaults)

    def test_creation(self):
        p = self._make_pipe()
        self.assertEqual(p.id, "P1")
        self.assertEqual(p.material, "Acier soudé")
        self.assertEqual(p.dn_mm, 300)

    def test_area_m2(self):
        p = self._make_pipe()
        expected = 3.14159 * (0.3097 ** 2) / 4.0
        self.assertAlmostEqual(p.area_m2, expected, places=6)

    def test_internal_diameter_m(self):
        p = self._make_pipe()
        self.assertAlmostEqual(p.internal_diameter_m, 0.3097, places=4)

    def test_velocity_ms(self):
        p = self._make_pipe(flow_rate_m3s=0.1)
        expected = 0.1 / p.area_m2
        self.assertAlmostEqual(p.velocity_ms, expected, places=3)

    def test_elevation_delta(self):
        p = self._make_pipe(elevation_start_m=150, elevation_end_m=100)
        self.assertEqual(p.elevation_delta_m, 50)

    def test_head_loss_hw(self):
        p = self._make_pipe()
        hl = p.head_loss_hazen_williams()
        self.assertGreater(hl, 0)

    def test_head_loss_dw(self):
        p = self._make_pipe()
        hl = p.head_loss_darcy_weisbach(friction_factor=0.02)
        self.assertGreater(hl, 0)

    def test_velocity_head(self):
        p = self._make_pipe()
        vh = p.velocity_head()
        expected = p.velocity_ms ** 2 / (2 * 9.81)
        self.assertAlmostEqual(vh, expected, places=4)

    def test_pressure_at_distance(self):
        p = self._make_pipe()
        p_start = p.pressure_at_distance(0)
        self.assertEqual(p_start, p.pressure_start_bar)
        p_mid = p.pressure_at_distance(1000)
        self.assertGreater(p_mid, 0)

    def test_to_dict(self):
        p = self._make_pipe()
        d = p.to_dict()
        self.assertIn("id", d)
        self.assertIn("material", d)
        self.assertEqual(d["id"], "P1")

    def test_zero_flow(self):
        p = self._make_pipe(flow_rate_m3s=0)
        self.assertEqual(p.velocity_ms, 0)
        self.assertEqual(p.head_loss_hazen_williams(), 0)


class TestPump(unittest.TestCase):

    def test_creation(self):
        p = Pump(id="P01", name="Pompe1", h0_m=60, coefficient_a=5000,
                 q_max_m3s=0.05, h_max_m=60, power_kw=15, speed_rpm=2900)
        self.assertEqual(p.id, "P01")
        self.assertEqual(p.h0_m, 60)

    def test_head(self):
        p = Pump(id="P01", name="P01", h0_m=60, coefficient_a=5000,
                 q_max_m3s=0.05, h_max_m=60, power_kw=15, speed_rpm=2900)
        h = p.head(0.02)
        expected = 60 - 5000 * 0.02 ** 2
        self.assertAlmostEqual(h, expected, places=4)

    def test_efficiency_default(self):
        p = Pump(id="P01", name="P01", h0_m=60, coefficient_a=5000,
                 q_max_m3s=0.05, h_max_m=60, power_kw=15, speed_rpm=2900)
        self.assertEqual(p.efficiency(0.02), 0.75)

    def test_power_consumed(self):
        p = Pump(id="P01", name="P01", h0_m=60, coefficient_a=5000,
                 q_max_m3s=0.05, h_max_m=60, power_kw=15, speed_rpm=2900)
        power = p.power_consumed_kw(0.02)
        self.assertGreater(power, 0)

    def test_to_dict(self):
        p = Pump(id="P01", name="P01", h0_m=60, coefficient_a=5000,
                 q_max_m3s=0.05, h_max_m=60, power_kw=15, speed_rpm=2900)
        d = p.to_dict()
        self.assertEqual(d["id"], "P01")


class TestValve(unittest.TestCase):

    def test_creation(self):
        v = Valve(id="V1", type="Butterfly", kv=500, closure_time_s=5.0)
        self.assertEqual(v.id, "V1")
        self.assertEqual(v.kv, 500)

    def test_tau(self):
        v = Valve(id="V1", type="Butterfly", kv=500, closure_time_s=5.0, closure_type="lineaire")
        self.assertEqual(v.tau(0.0), 1.0)
        self.assertEqual(v.tau(5.0), 0.0)
        self.assertAlmostEqual(v.tau(2.5), 0.5)

    def test_tau_rapide(self):
        v = Valve(id="V1", type="Butterfly", kv=500, closure_time_s=5.0, closure_type="rapide")
        self.assertEqual(v.tau(0.0), 1.0)
        self.assertAlmostEqual(v.tau(2.5), 0.75)

    def test_tau_lente(self):
        v = Valve(id="V1", type="Butterfly", kv=500, closure_time_s=5.0, closure_type="lente")
        self.assertEqual(v.tau(0.0), 1.0)
        self.assertAlmostEqual(v.tau(2.5), 0.25)

    def test_is_open(self):
        v = Valve(id="V1", type="Butterfly", kv=500, position_open=1.0)
        self.assertTrue(v.is_open)

    def test_is_closed(self):
        v = Valve(id="V1", type="Butterfly", kv=500, position_open=0.0)
        self.assertTrue(v.is_closed)

    def test_to_dict(self):
        v = Valve(id="V1", type="Butterfly", kv=500)
        d = v.to_dict()
        self.assertEqual(d["id"], "V1")


class TestReservoir(unittest.TestCase):

    def test_creation(self):
        r = Reservoir(id="R1", name="Reservoir1", elevation_m=130,
                      water_level_m=3, volume_m3=500)
        self.assertEqual(r.id, "R1")
        self.assertEqual(r.elevation_m, 130)

    def test_surface_elevation(self):
        r = Reservoir(id="R1", name="R1", elevation_m=130,
                      water_level_m=3, volume_m3=500)
        self.assertEqual(r.surface_elevation, 133)

    def test_hydraulic_head(self):
        r = Reservoir(id="R1", name="R1", elevation_m=130,
                      water_level_m=3, volume_m3=500, pressure_bar=0)
        self.assertAlmostEqual(r.hydraulic_head, 130, places=1)

    def test_is_empty(self):
        r = Reservoir(id="R1", name="R1", elevation_m=130,
                      water_level_m=0, volume_m3=0)
        self.assertTrue(r.is_empty())

    def test_to_dict(self):
        r = Reservoir(id="R1", name="R1", elevation_m=130,
                      water_level_m=3, volume_m3=500)
        d = r.to_dict()
        self.assertEqual(d["id"], "R1")


class TestHydropneumaticTank(unittest.TestCase):

    def test_creation(self):
        t = HydropneumaticTank(
            id="T1", name="Ballon500L", volume_total_m3=0.5,
            volume_air_initial_m3=0.25, precharge_bar=2.0,
            max_pressure_bar=10.0, min_pressure_bar=3.0,
            elevation_m=130, orifice_dn_mm=63,
        )
        self.assertEqual(t.id, "T1")
        self.assertEqual(t.volume_total_m3, 0.5)

    def test_air_pressure(self):
        t = HydropneumaticTank(
            id="T1", name="T1", volume_total_m3=0.5,
            volume_air_initial_m3=0.25, precharge_bar=2.0,
            max_pressure_bar=10.0, min_pressure_bar=3.0,
            elevation_m=130, orifice_dn_mm=63,
        )
        p = t.air_volume(2.0)
        self.assertAlmostEqual(p, 0.25, places=3)

    def test_available_volume(self):
        t = HydropneumaticTank(
            id="T1", name="T1", volume_total_m3=0.5,
            volume_air_initial_m3=0.25, precharge_bar=2.0,
            max_pressure_bar=10.0, min_pressure_bar=3.0,
            elevation_m=130, orifice_dn_mm=63,
        )
        vol = t.available_volume_m3()
        self.assertGreater(vol, 0)

    def test_to_dict(self):
        t = HydropneumaticTank(
            id="T1", name="T1", volume_total_m3=0.5,
            volume_air_initial_m3=0.25, precharge_bar=2.0,
            max_pressure_bar=10.0, min_pressure_bar=3.0,
            elevation_m=130, orifice_dn_mm=63,
        )
        d = t.to_dict()
        self.assertEqual(d["id"], "T1")


class TestNode(unittest.TestCase):

    def test_creation(self):
        n = Node(id="N1", name="Noeud1", elevation_m=100, node_type="jonction")
        self.assertEqual(n.id, "N1")
        self.assertTrue(n.is_junction())
        self.assertFalse(n.is_reservoir())

    def test_node_types(self):
        self.assertTrue(Node(id="R", name="R", elevation_m=0, node_type="reservoir").is_reservoir())
        self.assertTrue(Node(id="S", name="S", elevation_m=0, node_type="station").is_pump_station())
        self.assertTrue(Node(id="T", name="T", elevation_m=0, node_type="tank").is_tank())

    def test_to_dict(self):
        n = Node(id="N1", name="N1", elevation_m=100)
        d = n.to_dict()
        self.assertEqual(d["id"], "N1")


class TestNetwork(unittest.TestCase):

    def test_creation(self):
        net = Network(name="Test Network")
        self.assertEqual(net.name, "Test Network")
        self.assertEqual(len(net.nodes), 0)

    def test_add_pipe(self):
        net = Network(name="Test")
        p = Pipe(id="P1", material="Acier soudé", dn_mm=300, di_mm=309.7,
                 length_m=2000, c_hazen_williams=130, roughness_epsilon_mm=0.045,
                 elastic_modulus_mpa=210000)
        net.add_pipe(p)
        self.assertEqual(len(net.pipes), 1)

    def test_add_node(self):
        net = Network(name="Test")
        n = Node(id="N1", name="N1", elevation_m=100)
        net.add_node(n)
        self.assertEqual(len(net.nodes), 1)

    def test_get_pipe(self):
        net = Network(name="Test")
        p = Pipe(id="P1", material="Acier soudé", dn_mm=300, di_mm=309.7,
                 length_m=2000, c_hazen_williams=130, roughness_epsilon_mm=0.045,
                 elastic_modulus_mpa=210000)
        net.add_pipe(p)
        self.assertIsNotNone(net.get_pipe("P1"))
        self.assertIsNone(net.get_pipe("P99"))

    def test_total_length(self):
        net = Network(name="Test")
        net.add_pipe(Pipe(id="P1", material="Acier soudé", dn_mm=300, di_mm=309.7,
                          length_m=2000, c_hazen_williams=130,
                          roughness_epsilon_mm=0.045, elastic_modulus_mpa=210000))
        net.add_pipe(Pipe(id="P2", material="PEHD", dn_mm=250, di_mm=236.2,
                          length_m=1500, c_hazen_williams=140,
                          roughness_epsilon_mm=0.007, elastic_modulus_mpa=800))
        self.assertEqual(net.total_length(), 3500)

    def test_summary(self):
        net = Network(name="Test")
        s = net.summary()
        self.assertEqual(s["name"], "Test")
        self.assertEqual(s["n_pipes"], 0)


if __name__ == "__main__":
    unittest.main()
