"""
AEP-Hydra — Export Excel (openpyxl)
Rapport complet : régime permanent + transitoire + graphs
"""

import os
import tempfile
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.chart import LineChart, Reference
from openpyxl.utils import get_column_letter
from datetime import datetime
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


class ExcelExporter:
    """Export des résultats en Excel (.xlsx)"""

    def __init__(self):
        self.wb = Workbook()

    def export_steady(self, filepath: str, result, pipe_params: dict):
        """Export complet régime permanent"""
        ws = self.wb.active
        ws.title = "Regime Permanent"
        self._style_header(ws, 1, "AEP-Hydra - Rapport Hydraulique")

        row = 3
        row = self._write_params_section(ws, row, pipe_params)
        row = self._write_steady_results(ws, row, result)
        row = self._write_energy_profile_sheet(result, pipe_params)

        self.wb.save(filepath)

    def export_full(self, filepath: str, steady_result, pipe_params: dict,
                    transient_result=None, transient_params=None):
        """Export complet permanent + transitoire"""
        ws = self.wb.active
        ws.title = "Regime Permanent"
        self._style_header(ws, 1, "AEP-Hydra - Rapport Hydraulique")

        row = 3
        row = self._write_params_section(ws, row, pipe_params)
        row = self._write_steady_results(ws, row, result=steady_result)

        if transient_result and transient_params:
            row = self._write_transient_results(ws, row, transient_result, transient_params)

        self._write_energy_profile_sheet(steady_result, pipe_params)

        if transient_result and transient_params:
            self._write_transient_charts_sheet(transient_result, pipe_params)

        self.wb.save(filepath)

    def _style_header(self, ws, row: int, title: str):
        ws.merge_cells(f'A{row}:D{row}')
        cell = ws[f'A{row}']
        cell.value = title
        cell.font = Font(bold=True, size=14, color="FFFFFF")
        cell.fill = PatternFill(start_color="2196F3", end_color="2196F3", fill_type="solid")
        cell.alignment = Alignment(horizontal='center')
        ws.row_dimensions[row].height = 30

    def _write_params_section(self, ws, start_row: int, pipe_params: dict) -> int:
        ws[f'A{start_row}'].value = "Parametres de la conduite"
        ws[f'A{start_row}'].font = Font(bold=True, size=12, color="2196F3")
        start_row += 1

        params = [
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
            ("Methode de calcul", pipe_params.get("method", "HW")),
        ]

        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        for param, val in params:
            ws[f'A{start_row}'].value = param
            ws[f'A{start_row}'].font = Font(bold=True)
            ws[f'A{start_row}'].border = thin_border
            ws[f'B{start_row}'].value = val
            ws[f'B{start_row}'].border = thin_border
            start_row += 1

        return start_row + 1

    def _write_steady_results(self, ws, start_row: int, result) -> int:
        ws[f'A{start_row}'].value = "Resultats regime permanent"
        ws[f'A{start_row}'].font = Font(bold=True, size=12, color="4CAF50")
        start_row += 1

        thin_border = Border(
            left=Side(style='thin'), right=Side(style='thin'),
            top=Side(style='thin'), bottom=Side(style='thin')
        )

        data = [
            ("Debit", f"{result.flow_rate_m3s*1000:.2f} L/s"),
            ("Vitesse d'ecoulement", f"{result.velocity_ms:.3f} m/s"),
            ("Perte de charge totale", f"{result.head_loss_hw_m:.1f} m"),
            ("Pression amont", f"{result.pressure_start_bar:.2f} bar"),
            ("Pression aval", f"{result.pressure_end_bar:.2f} bar"),
            ("Pression MIN", f"{result.min_pressure_bar:.2f} bar a {result.min_pressure_location_m:.0f} m"),
            ("Pression MAX", f"{result.max_pressure_bar:.2f} bar"),
        ]

        for param, val in data:
            ws[f'A{start_row}'].value = param
            ws[f'A{start_row}'].font = Font(bold=True)
            ws[f'A{start_row}'].border = thin_border
            ws[f'B{start_row}'].value = val
            ws[f'B{start_row}'].border = thin_border
            start_row += 1

        if result.warnings:
            start_row += 1
            ws[f'A{start_row}'].value = "Avertissements"
            ws[f'A{start_row}'].font = Font(bold=True, color="FF0000")
            start_row += 1
            for w in result.warnings:
                ws[f'A{start_row}'].value = f"* {w}"
                ws[f'A{start_row}'].font = Font(color="FF0000")
                start_row += 1

        return start_row + 1

    def _write_transient_results(self, ws, start_row: int, result, params: dict) -> int:
        ws[f'A{start_row}'].value = "Resultats regime transitoire"
        ws[f'A{start_row}'].font = Font(bold=True, size=12, color="FF9800")
        start_row += 1

        thin_border = Border(
            left=Side(style='thin'), right=Side(style='thin'),
            top=Side(style='thin'), bottom=Side(style='thin')
        )

        if hasattr(result, 'delta_pressure_bar'):
            info = [
                ("Methode", "Joukowsky"),
                ("Scenario", params.get("scenario", "")),
                ("Celerite onde", f"{result.wave_speed_ms:.0f} m/s"),
                ("dP Joukowsky", f"{result.delta_pressure_bar:.2f} bar"),
                ("Pression MAX", f"{result.max_pressure_bar:.2f} bar"),
                ("Pression MIN", f"{result.min_pressure_bar:.2f} bar"),
            ]
        else:
            info = [
                ("Methode", "MOC"),
                ("CFL", f"{result.grid.cfl:.3f}"),
                ("Delta x", f"{result.grid.delta_x:.1f} m"),
                ("Delta t", f"{result.grid.delta_t*1000:.2f} ms"),
                ("Pression MAX", f"{result.max_pressure_bar:.2f} bar"),
                ("Pression MIN", f"{result.min_pressure_bar:.2f} bar"),
            ]

        for param, val in info:
            ws[f'A{start_row}'].value = param
            ws[f'A{start_row}'].font = Font(bold=True)
            ws[f'A{start_row}'].border = thin_border
            ws[f'B{start_row}'].value = val
            ws[f'B{start_row}'].border = thin_border
            start_row += 1

        return start_row + 1

    def _write_energy_profile_sheet(self, result, pipe_params: dict) -> int:
        if not result.energy_profile:
            return 0

        ws = self.wb.create_sheet("Profil HGL-EGL")
        self._style_header(ws, 1, "Profil de charge le long de la conduite")

        ws['A3'] = "Distance (m)"
        ws['B3'] = "Cote terrain (m)"
        ws['C3'] = "HGL (m)"
        ws['D3'] = "EGL (m)"
        ws['E3'] = "Pression (bar)"

        for cell in [ws['A3'], ws['B3'], ws['C3'], ws['D3'], ws['E3']]:
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="E0E0E0", end_color="E0E0E0", fill_type="solid")

        for i, pt in enumerate(result.energy_profile, start=4):
            ws[f'A{i}'] = round(pt.distance_m, 1)
            ws[f'B{i}'] = round(pt.elevation_m, 2)
            ws[f'C{i}'] = round(pt.hgl_m, 2)
            ws[f'D{i}'] = round(pt.egl_m, 2)
            ws[f'E{i}'] = round(pt.pressure_bar, 3)

        chart = LineChart()
        chart.title = "Profil HGL/EGL"
        chart.x_axis.title = "Distance (m)"
        chart.y_axis.title = "Charge (m)"
        chart.style = 10
        chart.width = 20
        chart.height = 12

        n = len(result.energy_profile)
        data_ref = Reference(ws, min_col=2, max_col=4, min_row=3, max_row=3 + n)
        cats = Reference(ws, min_col=1, min_row=4, max_row=3 + n)
        chart.add_data(data_ref, titles_from_data=True)
        chart.set_categories(cats)

        chart.series[0].graphicalProperties.line.width = 20000
        chart.series[2].graphicalProperties.line.dashStyle = "dash"

        ws.add_chart(chart, f"A{4 + n}")

        for col in ['A', 'B', 'C', 'D', 'E']:
            ws.column_dimensions[col].width = 18

        return 0

    def _write_transient_charts_sheet(self, result, pipe_params: dict):
        if hasattr(result, 'delta_pressure_bar'):
            return
        if not hasattr(result, 'time_steps') or not result.time_steps:
            return

        ws = self.wb.create_sheet("Transitoire MOC")
        self._style_header(ws, 1, "Graphiques regime transitoire (MOC)")

        n_nodes = len(result.time_steps[0].head)
        mid = n_nodes // 2

        ws['A3'] = "Temps (s)"
        ws['B3'] = "P milieu (bar)"
        ws['C3'] = "P amont (bar)"
        ws['D3'] = "P aval (bar)"

        for cell in [ws['A3'], ws['B3'], ws['C3'], ws['D3']]:
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="E0E0E0", end_color="E0E0E0", fill_type="solid")

        for i, ts in enumerate(result.time_steps, start=4):
            ws[f'A{i}'] = round(ts.time_s, 4)
            ws[f'B{i}'] = round(ts.pressure_bar[mid], 3)
            ws[f'C{i}'] = round(ts.pressure_bar[0], 3)
            ws[f'D{i}'] = round(ts.pressure_bar[-1], 3)

        n_steps = len(result.time_steps)
        chart = LineChart()
        chart.title = "Evolution pression (MOC)"
        chart.x_axis.title = "Temps (s)"
        chart.y_axis.title = "Pression (bar)"
        chart.style = 10
        chart.width = 20
        chart.height = 12

        data_ref = Reference(ws, min_col=2, max_col=4, min_row=3, max_row=3 + n_steps)
        cats = Reference(ws, min_col=1, min_row=4, max_row=3 + n_steps)
        chart.add_data(data_ref, titles_from_data=True)
        chart.set_categories(cats)

        ws.add_chart(chart, f"A{4 + n_steps}")

        for col in ['A', 'B', 'C', 'D']:
            ws.column_dimensions[col].width = 18
