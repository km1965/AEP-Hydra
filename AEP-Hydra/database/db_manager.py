"""
AEP-Hydra — Gestionnaire de base de données SQLite
Schéma : conduites, eau, matériaux, ballons anti-bélier
"""

import sqlite3
import os
from typing import Optional, List, Dict, Any

from .pipe_catalog import PipeCatalog, PipeSpec
from .water_properties import WaterProperties, WaterState
from .material_catalog import MaterialCatalog, MaterialSpec
from .tank_catalog import TankCatalog, TankSpec


class DatabaseManager:
    """Gestionnaire de la base de données AEP-Hydra (SQLite)"""

    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            db_path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "..", "aep_hydra.db"
            )
        self.db_path = os.path.abspath(db_path)
        self.conn: Optional[sqlite3.Connection] = None

    def connect(self) -> None:
        """Ouvre la connexion SQLite"""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")

    def close(self) -> None:
        """Ferme la connexion"""
        if self.conn:
            self.conn.close()
            self.conn = None

    def create_schema(self) -> None:
        """Crée le schéma complet de la base de données"""
        cursor = self.conn.cursor()

        # Table des conduites
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pipe_catalog (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                designation TEXT NOT NULL,
                material TEXT NOT NULL,
                dn_mm REAL NOT NULL,
                dext_mm REAL NOT NULL,
                e_mm REAL NOT NULL,
                di_calc_mm REAL NOT NULL,
                pn_bar REAL NOT NULL,
                c_hazen_williams REAL NOT NULL,
                roughness_epsilon_mm REAL NOT NULL,
                e_module_mpa REAL NOT NULL,
                weight_kg_m REAL NOT NULL,
                cost_eur_m REAL,
                UNIQUE(dn_mm, material, pn_bar)
            )
        """)

        # Table des propriétés de l'eau
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS water_properties (
                temperature_c REAL PRIMARY KEY,
                density_kg_m3 REAL NOT NULL,
                dynamic_viscosity_pa_s REAL NOT NULL,
                kinematic_viscosity_m2_s REAL NOT NULL,
                bulk_modulus_gpa REAL NOT NULL,
                vapor_pressure_bar REAL NOT NULL,
                sound_speed_ms REAL NOT NULL
            )
        """)

        # Table des matériaux
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS material_catalog (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                elastic_modulus_mpa REAL NOT NULL,
                density_kg_m3 REAL NOT NULL,
                max_pn_bar REAL NOT NULL,
                corrosion_resistance TEXT NOT NULL,
                description TEXT
            )
        """)

        # Table des ballons anti-bélier
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS hydropneumatic_tank_catalog (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                volume_total_l REAL NOT NULL,
                volume_air_initial_l REAL NOT NULL,
                precharge_bar REAL NOT NULL,
                pression_max_bar REAL NOT NULL,
                pression_min_bar REAL NOT NULL,
                orifice_dn_mm REAL NOT NULL,
                type_membrane TEXT NOT NULL,
                hauteur_m REAL NOT NULL,
                weight_kg REAL NOT NULL,
                UNIQUE(volume_total_l, precharge_bar)
            )
        """)

        self.conn.commit()

    def populate(self) -> None:
        """Remplit la base avec les données du catalogue"""
        self._populate_pipes()
        self._populate_water()
        self._populate_materials()
        self._populate_tanks()

    def _populate_pipes(self) -> None:
        cursor = self.conn.cursor()
        pipes = PipeCatalog.get_all()
        for p in pipes:
            designation = f"{p.material} DN{int(p.dn_mm)} PN{int(p.pn_bar)}"
            cursor.execute("""
                INSERT OR IGNORE INTO pipe_catalog
                (designation, material, dn_mm, dext_mm, e_mm, di_calc_mm,
                 pn_bar, c_hazen_williams, roughness_epsilon_mm, e_module_mpa,
                 weight_kg_m, cost_eur_m)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                designation, p.material, p.dn_mm, p.dext_mm, p.e_mm,
                p.di_calc_mm, p.pn_bar, p.c_hazen_williams,
                p.roughness_epsilon_mm, p.elastic_modulus_mpa,
                p.weight_kg_m, p.cost_eur_m,
            ))
        self.conn.commit()

    def _populate_water(self) -> None:
        cursor = self.conn.cursor()
        states = WaterProperties.get_all()
        for w in states:
            cursor.execute("""
                INSERT OR IGNORE INTO water_properties
                (temperature_c, density_kg_m3, dynamic_viscosity_pa_s,
                 kinematic_viscosity_m2_s, bulk_modulus_gpa,
                 vapor_pressure_bar, sound_speed_ms)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                w.temperature_c, w.density_kg_m3, w.dynamic_viscosity_pa_s,
                w.kinematic_viscosity_m2_s, w.bulk_modulus_gpa,
                w.vapor_pressure_bar, w.sound_speed_ms,
            ))
        self.conn.commit()

    def _populate_materials(self) -> None:
        cursor = self.conn.cursor()
        materials = MaterialCatalog.get_all()
        for m in materials:
            cursor.execute("""
                INSERT OR IGNORE INTO material_catalog
                (name, elastic_modulus_mpa, density_kg_m3, max_pn_bar,
                 corrosion_resistance, description)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                m.name, m.elastic_modulus_mpa, m.density_kg_m3,
                m.max_pn_bar, m.corrosion_resistance, m.description,
            ))
        self.conn.commit()

    def _populate_tanks(self) -> None:
        cursor = self.conn.cursor()
        tanks = TankCatalog.get_all()
        for t in tanks:
            cursor.execute("""
                INSERT OR IGNORE INTO hydropneumatic_tank_catalog
                (volume_total_l, volume_air_initial_l, precharge_bar,
                 pression_max_bar, pression_min_bar, orifice_dn_mm,
                 type_membrane, hauteur_m, weight_kg)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                t.volume_total_l, t.volume_air_initial_l, t.precharge_bar,
                t.pression_max_bar, t.pression_min_bar, t.orifice_dn_mm,
                t.type_membrane, t.hauteur_m, t.weight_kg,
            ))
        self.conn.commit()

    def init_database(self) -> str:
        """Initialise complète la base de données"""
        self.connect()
        self.create_schema()
        self.populate()
        self.close()
        return self.db_path

    # === REQUÊTES ===

    def query_pipes(self, material: Optional[str] = None,
                    dn_mm: Optional[float] = None) -> List[Dict[str, Any]]:
        """Interroge le catalogue des conduites"""
        sql = "SELECT * FROM pipe_catalog WHERE 1=1"
        params = []
        if material:
            sql += " AND material = ?"
            params.append(material)
        if dn_mm:
            sql += " AND dn_mm = ?"
            params.append(dn_mm)
        sql += " ORDER BY dn_mm, material"
        return [dict(row) for row in self.conn.execute(sql, params).fetchall()]

    def query_water(self, temperature_c: Optional[float] = None) -> List[Dict[str, Any]]:
        """Interroge les propriétés de l'eau"""
        if temperature_c is not None:
            row = self.conn.execute(
                "SELECT * FROM water_properties WHERE temperature_c = ?",
                (temperature_c,)
            ).fetchone()
            return [dict(row)] if row else []
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM water_properties ORDER BY temperature_c"
        ).fetchall()]

    def query_materials(self, name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Interroge le catalogue des matériaux"""
        if name:
            row = self.conn.execute(
                "SELECT * FROM material_catalog WHERE name = ?", (name,)
            ).fetchone()
            return [dict(row)] if row else []
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM material_catalog ORDER BY name"
        ).fetchall()]

    def query_tanks(self, volume_l: Optional[float] = None) -> List[Dict[str, Any]]:
        """Interroge le catalogue des ballons"""
        if volume_l is not None:
            row = self.conn.execute(
                "SELECT * FROM hydropneumatic_tank_catalog WHERE volume_total_l = ?",
                (volume_l,)
            ).fetchone()
            return [dict(row)] if row else []
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM hydropneumatic_tank_catalog ORDER BY volume_total_l"
        ).fetchall()]

    def get_stats(self) -> Dict[str, int]:
        """Statistiques de la base"""
        return {
            "pipes": self.conn.execute("SELECT COUNT(*) FROM pipe_catalog").fetchone()[0],
            "water_states": self.conn.execute("SELECT COUNT(*) FROM water_properties").fetchone()[0],
            "materials": self.conn.execute("SELECT COUNT(*) FROM material_catalog").fetchone()[0],
            "tanks": self.conn.execute("SELECT COUNT(*) FROM hydropneumatic_tank_catalog").fetchone()[0],
        }
