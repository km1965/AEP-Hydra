"""
AEP-Hydra — Export PDF (fpdf2)
Rapport complet : régime permanent + transitoire + graphiques
"""

import os
import tempfile
from fpdf import FPDF
from datetime import datetime
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


class PDFExporter:
    """Export des résultats en PDF"""

    def __init__(self):
        self.pdf = FPDF()
        self.pdf.set_auto_page_break(auto=True, margin=20)

    def export_steady(self, filepath: str, result, pipe_params: dict):
        """Export complet régime permanent"""
        self._add_cover_page(pipe_params)
        self._add_steady_results(result, pipe_params)
        self._add_energy_profile_chart(result, pipe_params)
        self._add_footer_page()
        self.pdf.output(filepath)

    def export_full(self, filepath: str, steady_result, pipe_params: dict,
                    transient_result=None, transient_params=None):
        """Export complet permanent + transitoire"""
        self._add_cover_page(pipe_params)
        self._add_steady_results(steady_result, pipe_params)
        self._add_energy_profile_chart(steady_result, pipe_params)

        if transient_result and transient_params:
            self._add_transient_results(transient_result, pipe_params, transient_params)

        self._add_footer_page()
        self.pdf.output(filepath)

    def _add_cover_page(self, pipe_params: dict):
        self.pdf.add_page()
        self.pdf.set_font("Helvetica", "B", 28)
        self.pdf.cell(0, 50, "", ln=1)
        self.pdf.cell(0, 15, "AEP-Hydra", ln=1, align="C")
        self.pdf.set_font("Helvetica", "", 16)
        self.pdf.cell(0, 10, "Rapport d'Analyse Hydraulique", ln=1, align="C")
        self.pdf.cell(0, 10, "Adduction d'Eau Potable", ln=1, align="C")
        self.pdf.ln(20)
        self.pdf.set_font("Helvetica", "", 12)
        date_str = datetime.now().strftime("%d/%m/%Y %H:%M")
        self.pdf.cell(0, 8, "Date: {}".format(date_str), ln=1, align="C")
        self.pdf.cell(0, 8, "Conduite de refoulement - Station de pompage vers reservoir", ln=1, align="C")

    def _add_steady_results(self, result, pipe_params: dict):
        self.pdf.add_page()
        self._section_title("1. Parametres de la conduite")
        self.pdf.set_font("Helvetica", "", 10)

        info = [
            ("Materiau", pipe_params.get("material", "")),
            ("Diametre nominal", "DN{} mm".format(pipe_params.get("dn_mm", 0))),
            ("Diametre interieur", "{:.1f} mm".format(pipe_params.get("di_mm", 0))),
            ("Epaisseur paroi", "{:.1f} mm".format(pipe_params.get("e_mm", 0))),
            ("Longueur", "{:.0f} m".format(pipe_params.get("length_m", 0))),
            ("Cote amont", "{:.0f} m".format(pipe_params.get("elevation_start_m", 0))),
            ("Cote aval", "{:.0f} m".format(pipe_params.get("elevation_end_m", 0))),
            ("Debit impose", "{:.1f} L/s".format(pipe_params.get("flow_rate_m3s", 0) * 1000)),
            ("Pression amont", "{:.1f} bar".format(pipe_params.get("pressure_start_bar", 0))),
            ("Temperature eau", "{:.0f} C".format(pipe_params.get("temperature_c", 0))),
            ("Methode de calcul", result.method_used),
        ]
        self._table_info(info)

        self._section_title("2. Resultats regime permanent")
        self.pdf.set_font("Helvetica", "", 10)

        result_info = [
            ("Debit", "{:.2f} L/s".format(result.flow_rate_m3s * 1000)),
            ("Vitesse d'ecoulement", "{:.3f} m/s".format(result.velocity_ms)),
            ("Perte de charge totale", "{:.1f} m".format(result.head_loss_hw_m) if result.method_used == "Hazen-Williams"
             else "{:.1f} m".format(result.head_loss_dw_m)),
            ("", ""),
            ("Pression amont", "{:.2f} bar".format(result.pressure_start_bar)),
            ("Pression aval", "{:.2f} bar".format(result.pressure_end_bar)),
            ("", ""),
            ("Pression MIN", "{:.2f} bar a {:.0f} m".format(result.min_pressure_bar, result.min_pressure_location_m)),
            ("Pression MAX", "{:.2f} bar".format(result.max_pressure_bar)),
        ]
        self._table_info(result_info)

        if result.warnings:
            self._section_title("3. Avertissements")
            self.pdf.set_font("Helvetica", "", 10)
            for w in result.warnings:
                self.pdf.cell(0, 6, "  * {}".format(w), ln=1)

    def _add_energy_profile_chart(self, result, pipe_params: dict):
        if not result.energy_profile:
            return

        self.pdf.add_page()
        self._section_title("3. Profil de charge (HGL/EGL)")

        fig, ax = plt.subplots(figsize=(10, 5))
        distances = [p.distance_m for p in result.energy_profile]
        elevations = [p.elevation_m for p in result.energy_profile]
        hgl = [p.hgl_m for p in result.energy_profile]
        egl = [p.egl_m for p in result.energy_profile]

        ax.fill_between(distances, elevations, hgl, alpha=0.15, color="#2196F3", label="Pression")
        ax.plot(distances, elevations, 'k-', linewidth=2, label="Terrain")
        ax.plot(distances, hgl, 'b-', linewidth=2, label="HGL")
        ax.plot(distances, egl, 'r--', linewidth=1.5, label="EGL")

        ax.set_xlabel("Distance (m)")
        ax.set_ylabel("Charge (m)")
        ax.set_title("Profil - {}".format(result.method_used), fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        fig.tight_layout()

        tmp_path = tempfile.mktemp(suffix='.png')
        fig.savefig(tmp_path, dpi=150, bbox_inches='tight')
        plt.close(fig)
        self.pdf.image(tmp_path, x=10, w=190)
        try:
            os.unlink(tmp_path)
        except OSError:
            pass

    def _add_transient_results(self, result, pipe_params: dict, transient_params: dict):
        self.pdf.add_page()
        self._section_title("4. Regime transitoire")
        self.pdf.set_font("Helvetica", "", 10)

        method_name = "Joukowsky" if hasattr(result, 'delta_pressure_bar') else "MOC"
        info = [
            ("Methode", method_name),
            ("Scenario", transient_params.get("scenario", "")),
            ("Temps de fermeture", "{:.1f} s".format(transient_params.get("closure_time_s", 0))),
        ]
        self._table_info(info)

        self._section_title("5. Resultats transitoires")

        if hasattr(result, 'delta_pressure_bar'):
            jouk_info = [
                ("Celerite onde", "{:.0f} m/s".format(result.wave_speed_ms)),
                ("dP Joukowsky", "{:.2f} bar".format(result.delta_pressure_bar)),
                ("dH Joukowsky", "{:.1f} m".format(result.delta_head_m)),
                ("", ""),
                ("Pression MAX", "{:.2f} bar".format(result.max_pressure_bar)),
                ("Pression MIN", "{:.2f} bar".format(result.min_pressure_bar)),
            ]
            self._table_info(jouk_info)
        else:
            moc_info = [
                ("CFL", "{:.3f}".format(result.grid.cfl)),
                ("Delta x", "{:.1f} m".format(result.grid.delta_x)),
                ("Delta t", "{:.2f} ms".format(result.grid.delta_t * 1000)),
                ("", ""),
                ("Pression MAX", "{:.2f} bar a {:.0f} m".format(result.max_pressure_bar, result.max_pressure_location_m)),
                ("Pression MIN", "{:.2f} bar a {:.0f} m".format(result.min_pressure_bar, result.min_pressure_location_m)),
            ]
            self._table_info(moc_info)

        self._add_transient_charts(result, pipe_params)

    def _add_transient_charts(self, result, pipe_params: dict):
        if hasattr(result, 'delta_pressure_bar'):
            return

        if not hasattr(result, 'time_steps') or not result.time_steps:
            return

        self.pdf.add_page()
        self._section_title("6. Graphiques transitoires (MOC)")

        import numpy as np

        n_nodes = len(result.time_steps[0].head)
        mid = n_nodes // 2
        times = [ts.time_s for ts in result.time_steps]
        pressures_mid = [ts.pressure_bar[mid] for ts in result.time_steps]
        p0 = [ts.pressure_bar[0] for ts in result.time_steps]
        p_end = [ts.pressure_bar[-1] for ts in result.time_steps]

        fig1, ax1 = plt.subplots(figsize=(10, 5))
        ax1.plot(times, pressures_mid, 'b-', linewidth=1.5, label="Noeud milieu")
        ax1.plot(times, p0, 'r--', linewidth=1, alpha=0.7, label="Amont")
        ax1.plot(times, p_end, 'g--', linewidth=1, alpha=0.7, label="Aval")
        ax1.axhline(y=result.max_pressure_bar, color='red', linestyle=':', alpha=0.5,
                     label="Pmax = {:.1f} bar".format(result.max_pressure_bar))
        ax1.axhline(y=result.min_pressure_bar, color='blue', linestyle=':', alpha=0.5,
                     label="Pmin = {:.1f} bar".format(result.min_pressure_bar))
        ax1.set_xlabel("Temps (s)")
        ax1.set_ylabel("Pression (bar)")
        ax1.set_title("Evolution de la pression (MOC)", fontweight='bold')
        ax1.legend(fontsize=8)
        ax1.grid(True, alpha=0.3)
        fig1.tight_layout()

        tmp1 = tempfile.mktemp(suffix='.png')
        fig1.savefig(tmp1, dpi=150, bbox_inches='tight')
        plt.close(fig1)
        self.pdf.image(tmp1, x=10, w=190)
        try:
            os.unlink(tmp1)
        except OSError:
            pass

        x = np.linspace(0, result.grid.total_length, n_nodes)
        snapshot_indices = [0, len(result.time_steps) // 4, len(result.time_steps) // 2,
                            3 * len(result.time_steps) // 4, len(result.time_steps) - 1]
        colors = ['#4CAF50', '#2196F3', '#f57c00', '#9C27B0', '#F44336']

        fig2, ax2 = plt.subplots(figsize=(10, 5))
        for idx, color in zip(snapshot_indices, colors):
            ts = result.time_steps[idx]
            ax2.plot(x, ts.pressure_bar, '-', color=color, linewidth=1.2,
                     label="t = {:.2f} s".format(ts.time_s))
        ax2.set_xlabel("Distance (m)")
        ax2.set_ylabel("Pression (bar)")
        ax2.set_title("Pression spatiale (MOC)", fontweight='bold')
        ax2.legend(fontsize=8)
        ax2.grid(True, alpha=0.3)
        fig2.tight_layout()

        tmp2 = tempfile.mktemp(suffix='.png')
        fig2.savefig(tmp2, dpi=150, bbox_inches='tight')
        plt.close(fig2)
        self.pdf.image(tmp2, x=10, w=190)
        try:
            os.unlink(tmp2)
        except OSError:
            pass

    def _add_footer_page(self):
        self.pdf.add_page()
        self._section_title("Notes")
        self.pdf.set_font("Helvetica", "", 10)
        notes = [
            "Calcul realise avec AEP-Hydra v1.0",
            "Date: {}".format(datetime.now().strftime("%d/%m/%Y %H:%M")),
            "",
            "Conventions:",
            "- Pressions en bar absolue",
            "- Charges en metres (m)",
            "- Debits en m3/s ou L/s",
            "",
            "Limites:",
            "- Vitesse min: 0.5 m/s, max: 3.0 m/s",
            "- Pression min: 0.5 bar, max: 25.0 bar",
        ]
        for note in notes:
            self.pdf.cell(0, 6, note, ln=1)

    def _section_title(self, title):
        self.pdf.set_font("Helvetica", "B", 14)
        self.pdf.cell(0, 12, title, ln=1)
        self.pdf.line(10, self.pdf.get_y(), 200, self.pdf.get_y())
        self.pdf.ln(3)

    def _table_info(self, items):
        self.pdf.set_font("Helvetica", "", 10)
        for param, val in items:
            if param == "" and val == "":
                self.pdf.ln(3)
                continue
            self.pdf.cell(70, 6, param, border=0)
            self.pdf.cell(0, 6, val, ln=1, border=0)
