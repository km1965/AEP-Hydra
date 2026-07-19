"""
Script de génération du template Excel réseau AEP-Hydra.
Exécuter une seule fois pour produire examples/template_reseau.xlsx
"""

import os
import sys

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    print("openpyxl non installé. Installe-le avec : pip install openpyxl")
    sys.exit(1)


def create_template(output_path: str):
    wb = openpyxl.Workbook()

    # ── Styles ─────────────────────────────────────────────────────────
    header_font    = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
    header_fill    = PatternFill(fill_type="solid", fgColor="1F5C99")
    example_fill   = PatternFill(fill_type="solid", fgColor="EAF2FB")
    note_font      = Font(name="Calibri", italic=True, color="7F7F7F", size=9)
    center_align   = Alignment(horizontal="center", vertical="center", wrap_text=True)
    thin_border    = Border(
        left=Side(style="thin"),   right=Side(style="thin"),
        top=Side(style="thin"),    bottom=Side(style="thin"),
    )

    # ────────────────────────────────────────────────────────────────────
    # FEUILLE NOEUDS
    # ────────────────────────────────────────────────────────────────────
    ws_n = wb.active
    ws_n.title = "Noeuds"

    node_headers = ["ID", "Nom", "Altitude_m"]
    node_widths  = [12, 28, 15]
    node_examples = [
        ("N1", "Pompe de refoulement",  100.0),
        ("N2", "Point haut intermédiaire", 135.0),
        ("N3", "Point bas intermédiaire",  118.0),
        ("N4", "Réservoir d'arrivée",      142.0),
    ]

    ws_n.append(node_headers)
    for col, (h, w) in enumerate(zip(node_headers, node_widths), start=1):
        cell = ws_n.cell(row=1, column=col)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = thin_border
        ws_n.column_dimensions[get_column_letter(col)].width = w

    for row_data in node_examples:
        ws_n.append(row_data)

    for row_idx in range(2, 2 + len(node_examples)):
        for col in range(1, len(node_headers) + 1):
            cell = ws_n.cell(row=row_idx, column=col)
            cell.fill = example_fill
            cell.border = thin_border
            cell.alignment = Alignment(horizontal="center")

    # Note d'utilisation
    ws_n.append([])
    note_row = len(node_examples) + 3
    ws_n.cell(row=note_row, column=1).value = (
        "⚠  NOTES : ID doit être unique. Altitude_m en mètres NGF."
    )
    ws_n.cell(row=note_row, column=1).font = note_font
    ws_n.merge_cells(f"A{note_row}:C{note_row}")

    # ────────────────────────────────────────────────────────────────────
    # FEUILLE CONDUITES
    # ────────────────────────────────────────────────────────────────────
    ws_p = wb.create_sheet("Conduites")

    pipe_headers = ["ID", "Noeud_Amont", "Noeud_Aval", "Longueur_m",
                    "DN_mm", "Di_mm", "Materiau", "C_HW", "Eps_mm", "E_MPa"]
    pipe_widths  = [12, 14, 14, 12, 10, 10, 20, 10, 10, 12]
    pipe_examples = [
        ("C1", "N1", "N2",  800.0, 300,  282.0, "Acier soudé",       130, 0.045, 210000),
        ("C2", "N2", "N3",  500.0, 300,  282.0, "Acier soudé",       130, 0.045, 210000),
        ("C3", "N3", "N4",  700.0, 250,  227.4, "Fonte ductile",     130, 0.260, 170000),
    ]

    ws_p.append(pipe_headers)
    for col, (h, w) in enumerate(zip(pipe_headers, pipe_widths), start=1):
        cell = ws_p.cell(row=1, column=col)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = thin_border
        ws_p.column_dimensions[get_column_letter(col)].width = w

    for row_data in pipe_examples:
        ws_p.append(row_data)

    for row_idx in range(2, 2 + len(pipe_examples)):
        for col in range(1, len(pipe_headers) + 1):
            cell = ws_p.cell(row=row_idx, column=col)
            cell.fill = example_fill
            cell.border = thin_border
            cell.alignment = Alignment(horizontal="center")

    # Notes
    ws_p.append([])
    note_row_p = len(pipe_examples) + 3
    ws_p.cell(row=note_row_p, column=1).value = (
        "⚠  NOTES : Noeud_Amont et Noeud_Aval doivent exister dans la feuille 'Noeuds'.\n"
        "   Di_mm = Diamètre intérieur (après déduction épaisseur). "
        "   C_HW = Coefficient Hazen-Williams. "
        "   Eps_mm = rugosité absolue. "
        "   E_MPa = module d'élasticité (laisser vide → valeur par défaut du matériau).\n"
        "   Matériaux reconnus : Acier soudé, PEHD, Fonte ductile, PVC-U, PVC-O, PRV, Amiante-ciment, Béton précontraint."
    )
    ws_p.cell(row=note_row_p, column=1).font = note_font
    ws_p.cell(row=note_row_p, column=1).alignment = Alignment(wrap_text=True)
    ws_p.merge_cells(f"A{note_row_p}:J{note_row_p}")
    ws_p.row_dimensions[note_row_p].height = 60

    wb.save(output_path)
    print(f"Template créé : {output_path}")


if __name__ == "__main__":
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    out = os.path.join(project_root, "examples", "template_reseau.xlsx")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    create_template(out)
