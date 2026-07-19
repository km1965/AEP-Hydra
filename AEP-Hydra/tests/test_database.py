"""
AEP-Hydra — Tests unitaires Base de données (catalogues statiques)
"""

import unittest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from database.pipe_catalog import PipeCatalog, PipeSpec
from database.water_properties import WaterProperties, WaterState
from database.material_catalog import MaterialCatalog, MaterialSpec
from database.tank_catalog import TankCatalog, TankSpec


class TestPipeCatalog(unittest.TestCase):

    def test_get_all(self):
        pipes = PipeCatalog.get_all()
        self.assertGreater(len(pipes), 0)

    def test_first_pipe_type(self):
        pipes = PipeCatalog.get_all()
        self.assertIsInstance(pipes[0], PipeSpec)

    def test_has_materials(self):
        pipes = PipeCatalog.get_all()
        materials = set(p.material for p in pipes)
        self.assertIn("Acier soudé", materials)
        self.assertIn("PEHD", materials)

    def test_pipe_properties(self):
        pipes = PipeCatalog.get_all()
        for p in pipes[:5]:
            self.assertGreater(p.area_m2, 0)
            self.assertGreater(p.internal_diameter_m, 0)

    def test_count(self):
        count = len(PipeCatalog.get_all())
        self.assertGreater(count, 0)


class TestWaterProperties(unittest.TestCase):

    def test_get_all(self):
        props = WaterProperties.get_all()
        self.assertGreater(len(props), 0)

    def test_interpolate(self):
        w = WaterProperties.interpolate(20.0)
        self.assertIsInstance(w, WaterState)
        self.assertGreater(w.density_kg_m3, 990)
        self.assertLess(w.density_kg_m3, 1000)

    def test_first_property_type(self):
        props = WaterProperties.get_all()
        self.assertIsInstance(props[0], WaterState)


class TestMaterialCatalog(unittest.TestCase):

    def test_get_all(self):
        materials = MaterialCatalog.get_all()
        self.assertGreater(len(materials), 0)

    def test_first_material_type(self):
        materials = MaterialCatalog.get_all()
        self.assertIsInstance(materials[0], MaterialSpec)


class TestTankCatalog(unittest.TestCase):

    def test_get_all(self):
        tanks = TankCatalog.get_all()
        self.assertGreater(len(tanks), 0)

    def test_first_tank_type(self):
        tanks = TankCatalog.get_all()
        self.assertIsInstance(tanks[0], TankSpec)

    def test_tank_properties(self):
        tanks = TankCatalog.get_all()
        for t in tanks[:3]:
            self.assertGreater(t.volume_total_m3, 0)
            self.assertGreater(t.volume_air_initial_m3, 0)
            self.assertGreater(t.precharge_bar, 0)


if __name__ == "__main__":
    unittest.main()
