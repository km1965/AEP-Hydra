"""
AEP-Hydra — Export Word (python-docx)
Rapport complet : régime permanent + transitoire
"""

import os
import tempfile
from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from datetime import datetime
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


class WordExporter:
    """Export des résultats en Word (.docx)"""

    def __init__(self):
        self.doc = Document()
        self._setup_styles()

    def _setup_styles(self):
        style = self.doc.styles['Normal']
        style.font.name = 'Calibri'
        style.font.size = Pt(11)

        for i in range(1, 4):
            heading_style = self.doc.styles[f'Heading {i}']
            heading_style.font.color.rgb = RGBColor(0x21, 0x96, 0xF3)

    def export_steady(self, filepath: str, result, pipe_params: dict):
        """Export complet régime permanent"""
        self._add_title_page(pipe_params)
        self._add_steady_results(result, pipe_params)
        self._add_energy_profile_chart(result, pipe_params)
        self._add_footer_notes()
        self.doc.save(filepath)

    def export_full(self, filepath: str, steady_result, pipe_params: dict,
                    transient_result=None, transient_params=None):
        """Export complet permanent + transitoire"""
        self._add_title_page(pipe_params)
        self._add_steady_results(steady_result, pipe_params)
        self._add_energy_profile_chart(steady_result, pipe_params)

        if transient_result and transient_params:
            self._add_transient_results(transient_result, pipe_params, transient_params)

        self._add_footer_notes()
        self.doc.save(filepath)

    def _add_title_page(self, pipe_params: dict):
        self.doc.add_paragraph("")
        self.doc.add_paragraph("")
        self.doc.add_paragraph("")

        title = self.doc.add_heading('AEP-Hydra', level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        subtitle = self.doc.add_paragraph("Rapport d'Analyse Hydraulique")
        subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
        subtitle.style.font.size = Pt(16)

        subtitle2 = self.doc.add_paragraph("Adduction d'Eau Potable")
        subtitle2.alignment = WD_ALIGN_PARAGRAPH.CENTER

        self.doc.add_paragraph("")

        info = self.doc.add_paragraph()
        info.alignment = WD_ALIGN_PARAGRAPH.CENTER
        info.add_run(f"Conduite de refoulement\n").bold = True
        info.add_run("Station de pompage vers reservoir\n\n")
        info.add_run(f"Date: {datetime.now().strftime('%d/%m/%Y %H:%M')}")

        self.doc.add_page_break()

    def _add_steady_results(self, result, pipe_params: dict):
        self.doc.add_heading('1. Parametres de la conduite', level=1)

        table = self.doc.add_table(rows=11, cols=2)
        table.style = 'Light Shading Accent 1'
        table.alignment = WD_TABLE_ALIGNMENT.CENTER

        data = [
            ("Materiau", pipe_params.get("material", "")),
            ("Diametre nominal", f"DN{pipe_params.get('dn_mm', 0)} mm"),
            ("Diametre interieur", f"{pipe_params.get('di_mm', 0):.1f} mm"),
            ("Epaisseur paroi", f"{pipe_params.get('e_mm', 0):.1f} mm"),
            ("Longueur", f"{pipe_params.get('length_m', 0):.0f} m"),
            ("Cote amont", f"{pipe_params.get('elevation_start_m', 0):.0f} m"),
            ("Cote aval", f"{pipe_params.get('elevation_end_m', 0):.0f} m"),
            ("Debit impose", f"{pipe_params.get('flow_rate_m3s', 0)*1000:.1f} L/s"),
            ("Pression amont", f"{pipe_params.get('pressure_start_bar', 0):.1f} bar"),
            ("Temperature eau", f"{pipe_params.get('temperature_c', 0):.0f} deg C"),
            ("Methode de calcul", result.method_used),
        ]

        for i, (param, val) in enumerate(data):
            table.rows[i].cells[0].text = param
            table.rows[i].cells[1].text = val
            for cell in table.rows[i].cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.size = Pt(10)

        self.doc.add_heading('2. Resultats regime permanent', level=1)

        table2 = self.doc.add_table(rows=7, cols=2)
        table2.style = 'Light Shading Accent 1'
        table2.alignment = WD_TABLE_ALIGNMENT.CENTER

        result_data = [
            ("Debit", f"{result.flow_rate_m3s*1000:.2f} L/s ({result.flow_rate_m3s:.6f} m3/s)"),
            ("Vitesse d'ecoulement", f"{result.velocity_ms:.3f} m/s"),
            ("Perte de charge totale", f"{result.head_loss_hw_m:.1f} m" if result.method_used == "Hazen-Williams"
             else f"{result.head_loss_dw_m:.1f} m"),
            ("Pression amont", f"{result.pressure_start_bar:.2f} bar"),
            ("Pression aval", f"{result.pressure_end_bar:.2f} bar"),
            ("Pression MIN", f"{result.min_pressure_bar:.2f} bar a {result.min_pressure_location_m:.0f} m"),
            ("Pression MAX", f"{result.max_pressure_bar:.2f} bar"),
        ]

        for i, (param, val) in enumerate(result_data):
            table2.rows[i].cells[0].text = param
            table2.rows[i].cells[1].text = val
            for cell in table2.rows[i].cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.size = Pt(10)

        if result.warnings:
            self.doc.add_heading('Avertissements', level=2)
            for w in result.warnings:
                p = self.doc.add_paragraph()
                p.add_run(f"  * {w}").font.color.rgb = RGBColor(0xFF, 0x00, 0x00)

    def _add_energy_profile_chart(self, result, pipe_params: dict):
        if not result.energy_profile:
            return

        self.doc.add_heading('3. Profil de charge (HGL/EGL)', level=1)

        fig, ax = plt.subplots(figsize=(10, 5))
        distances = [p.distance_m for p in result.energy_profile]
        elevations = [p.elevation_m for p in result.energy_profile]
        hgl = [p.hgl_m for p in result.energy_profile]
        egl = [p.egl_m for p in result.energy_profile]

        ax.fill_between(distances, elevations, hgl, alpha=0.15, color="#2196F3", label="Pression")
        ax.plot(distances, elevations, 'k-', linewidth=2, label="Terrain")
        ax.plot(distances, hgl, 'b-', linewidth=2, label="HGL (piezometrique)")
        ax.plot(distances, egl, 'r--', linewidth=1.5, label="EGL (energie)")

        ax.set_xlabel("Distance (m)")
        ax.set_ylabel("Charge (m)")
        ax.set_title(f"Profil - {result.method_used}", fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        fig.tight_layout()

        tmp_path = tempfile.mktemp(suffix='.png')
        fig.savefig(tmp_path, dpi=150, bbox_inches='tight')
        plt.close(fig)
        self.doc.add_picture(tmp_path, width=Inches(6.5))
        last_paragraph = self.doc.paragraphs[-1]
        last_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        try:
            os.unlink(tmp_path)
        except OSError:
            pass

    def _add_transient_results(self, result, pipe_params: dict, transient_params: dict):
        self.doc.add_page_break()
        self.doc.add_heading('4. Regime transitoire', level=1)

        table = self.doc.add_table(rows=3, cols=2)
        table.style = 'Light Shading Accent 1'
        data = [
            ("Methode", "Joukowsky" if hasattr(result, 'delta_pressure_bar') else "MOC"),
            ("Scenario", transient_params.get("scenario", "")),
            ("Temps de fermeture", f"{transient_params.get('closure_time_s', 0):.1f} s"),
        ]
        for i, (param, val) in enumerate(data):
            table.rows[i].cells[0].text = param
            table.rows[i].cells[1].text = val

        self.doc.add_heading('5. Resultats transitoires', level=1)

        if hasattr(result, 'delta_pressure_bar'):
            info = [
                ("Celerite onde", f"{result.wave_speed_ms:.0f} m/s"),
                ("dP Joukowsky", f"{result.delta_pressure_bar:.2f} bar"),
                ("Pression MAX", f"{result.max_pressure_bar:.2f} bar"),
                ("Pression MIN", f"{result.min_pressure_bar:.2f} bar"),
            ]
        else:
            info = [
                ("CFL", f"{result.grid.cfl:.3f}"),
                ("Delta x", f"{result.grid.delta_x:.1f} m"),
                ("Pression MAX", f"{result.max_pressure_bar:.2f} bar"),
                ("Pression MIN", f"{result.min_pressure_bar:.2f} bar"),
            ]

        table2 = self.doc.add_table(rows=len(info), cols=2)
        table2.style = 'Light Shading Accent 1'
        for i, (param, val) in enumerate(info):
            table2.rows[i].cells[0].text = param
            table2.rows[i].cells[1].text = val

        self._add_transient_charts(result, pipe_params)

    def _add_transient_charts(self, result, pipe_params: dict):
        if hasattr(result, 'delta_pressure_bar'):
            return
        if not hasattr(result, 'time_steps') or not result.time_steps:
            return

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
                     label=f"Pmax = {result.max_pressure_bar:.1f} bar")
        ax1.axhline(y=result.min_pressure_bar, color='blue', linestyle=':', alpha=0.5,
                     label=f"Pmin = {result.min_pressure_bar:.1f} bar")
        ax1.set_xlabel("Temps (s)")
        ax1.set_ylabel("Pression (bar)")
        ax1.set_title("Evolution de la pression (MOC)", fontweight='bold')
        ax1.legend(fontsize=8)
        ax1.grid(True, alpha=0.3)
        fig1.tight_layout()

        self.doc.add_heading('6. Graphiques transitoires', level=1)

        tmp1 = tempfile.mktemp(suffix='.png')
        fig1.savefig(tmp1, dpi=150, bbox_inches='tight')
        plt.close(fig1)
        self.doc.add_picture(tmp1, width=Inches(6.5))
        self.doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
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
                     label=f"t = {ts.time_s:.2f} s")
        ax2.set_xlabel("Distance (m)")
        ax2.set_ylabel("Pression (bar)")
        ax2.set_title("Pression spatiale (MOC)", fontweight='bold')
        ax2.legend(fontsize=8)
        ax2.grid(True, alpha=0.3)
        fig2.tight_layout()

        tmp2 = tempfile.mktemp(suffix='.png')
        fig2.savefig(tmp2, dpi=150, bbox_inches='tight')
        plt.close(fig2)
        self.doc.add_picture(tmp2, width=Inches(6.5))
        self.doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        try:
            os.unlink(tmp2)
        except OSError:
            pass

    def _add_footer_notes(self):
        self.doc.add_paragraph("")
        self.doc.add_paragraph("")
        p = self.doc.add_paragraph()
        p.add_run("Notes techniques:\n").bold = True
        p.add_run("- Calcul realise avec AEP-Hydra v1.0\n")
        p.add_run(f"- Date: {datetime.now().strftime('%d/%m/%Y %H:%M')}\n")
        p.add_run("- Pressions en bar absolue\n")
        p.add_run("- Charges en metres (m)\n")
        p.add_run("- Vitesse min: 0.5 m/s, max: 3.0 m/s\n")
        p.add_run("- Pression min: 0.5 bar, max: 25.0 bar")
