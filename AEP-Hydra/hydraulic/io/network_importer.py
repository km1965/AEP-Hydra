"""
AEP-Hydra — Importateur de réseau depuis Excel
Format attendu :
  Feuille 'Noeuds'    : ID | Nom | Altitude_m
  Feuille 'Conduites' : ID | Noeud_Amont | Noeud_Aval | Longueur_m | DN_mm | Di_mm | Materiau | C_HW | Eps_mm | E_MPa
"""

from __future__ import annotations

import os
from typing import List, Tuple, Dict

try:
    import openpyxl
    _HAS_OPENPYXL = True
except ImportError:
    _HAS_OPENPYXL = False

try:
    from models.node import Node
    from models.pipe import Pipe
except ImportError:
    # This block is for when the module is not run as part of the main package.
    # The relative import is correct in this context.
    from ...models.node import Node
    from ...models.pipe import Pipe


# ─── Colonnes attendues ────────────────────────────────────────────────────────

NODE_COLUMNS  = ["ID", "Nom", "Altitude_m"]
PIPE_COLUMNS  = ["ID", "Noeud_Amont", "Noeud_Aval",
                 "Longueur_m", "DN_mm", "Di_mm",
                 "Materiau", "C_HW", "Eps_mm", "E_MPa"]

# Matériaux reconnus → module d'élasticité (MPa)
MATERIAL_E_MPa: Dict[str, float] = {
    "Acier soudé":       210_000.0,
    "Acier":             210_000.0,
    "PEHD":                  800.0,
    "PE":                    800.0,
    "Fonte ductile":     170_000.0,
    "Fonte":             170_000.0,
    "PVC-U":               3_000.0,
    "PVC":                 3_000.0,
    "PVC-O":               4_000.0,
    "PRV":                 3_500.0,
    "Amiante-ciment":     35_000.0,
    "Béton précontraint": 35_000.0,
    "Béton":              35_000.0,
}


class NetworkImportError(Exception):
    """Erreur de lecture / validation du fichier réseau"""
    pass


class NetworkImporter:
    """Importe un réseau AEP depuis un fichier Excel (.xlsx)"""

    @staticmethod
    def import_from_excel(path: str) -> Tuple[List[Node], List[Pipe]]:
        """Charge le réseau depuis un fichier Excel.

        Args:
            path: Chemin vers le fichier .xlsx

        Returns:
            Tuple (nodes, pipes) triés dans l'ordre amont→aval

        Raises:
            NetworkImportError: en cas de données invalides
        """
        if not _HAS_OPENPYXL:
            raise NetworkImportError(
                "Le module 'openpyxl' n'est pas installé.\n"
                "Installe-le avec : pip install openpyxl"
            )

        if not os.path.isfile(path):
            raise NetworkImportError(f"Fichier introuvable : {path}")

        try:
            wb = openpyxl.load_workbook(path, data_only=True)
        except Exception as e:
            raise NetworkImportError(f"Impossible d'ouvrir le fichier Excel :\n{e}")

        # ── Lecture noeuds ──────────────────────────────────────────────────
        if "Noeuds" not in wb.sheetnames:
            raise NetworkImportError(
                "Feuille 'Noeuds' introuvable dans le fichier Excel.\n"
                "Utilise le fichier template fourni (template_reseau.xlsx)."
            )

        nodes_dict: Dict[str, Node] = {}
        ws_nodes = wb["Noeuds"]
        node_rows = list(ws_nodes.iter_rows(values_only=True))
        if not node_rows:
            raise NetworkImportError("La feuille 'Noeuds' est vide.")

        # Vérification en-têtes
        header_nodes = [str(c).strip() if c is not None else "" for c in node_rows[0]]
        for col in NODE_COLUMNS:
            if col not in header_nodes:
                raise NetworkImportError(
                    f"Colonne manquante dans la feuille 'Noeuds' : '{col}'\n"
                    f"Colonnes attendues : {NODE_COLUMNS}"
                )
        idx_nid  = header_nodes.index("ID")
        idx_nnom = header_nodes.index("Nom")
        idx_nalt = header_nodes.index("Altitude_m")

        for row_idx, row in enumerate(node_rows[1:], start=2):
            if all(c is None for c in row):
                continue  # ligne vide
            try:
                node_id  = str(row[idx_nid]).strip()
                node_nom = str(row[idx_nnom]).strip() if row[idx_nnom] is not None else node_id
                altitude = float(row[idx_nalt])
            except (TypeError, ValueError) as e:
                raise NetworkImportError(
                    f"Feuille 'Noeuds', ligne {row_idx} : valeur invalide — {e}"
                )
            if not node_id:
                raise NetworkImportError(f"Feuille 'Noeuds', ligne {row_idx} : ID vide.")
            nodes_dict[node_id] = Node(
                id=node_id,
                name=node_nom,
                elevation_m=altitude,
            )

        if len(nodes_dict) < 2:
            raise NetworkImportError("Il faut au moins 2 noeuds pour définir un réseau.")

        # ── Lecture conduites ───────────────────────────────────────────────
        if "Conduites" not in wb.sheetnames:
            raise NetworkImportError(
                "Feuille 'Conduites' introuvable dans le fichier Excel.\n"
                "Utilise le fichier template fourni (template_reseau.xlsx)."
            )

        ws_pipes = wb["Conduites"]
        pipe_rows = list(ws_pipes.iter_rows(values_only=True))
        if not pipe_rows:
            raise NetworkImportError("La feuille 'Conduites' est vide.")

        header_pipes = [str(c).strip() if c is not None else "" for c in pipe_rows[0]]
        for col in PIPE_COLUMNS:
            if col not in header_pipes:
                raise NetworkImportError(
                    f"Colonne manquante dans la feuille 'Conduites' : '{col}'\n"
                    f"Colonnes attendues : {PIPE_COLUMNS}"
                )

        h = {col: header_pipes.index(col) for col in PIPE_COLUMNS}

        pipes: List[Pipe] = []
        for row_idx, row in enumerate(pipe_rows[1:], start=2):
            if all(c is None for c in row):
                continue
            try:
                pipe_id    = str(row[h["ID"]]).strip()
                node_up_id = str(row[h["Noeud_Amont"]]).strip()
                node_dn_id = str(row[h["Noeud_Aval"]]).strip()
                length_m   = float(row[h["Longueur_m"]])
                dn_mm      = float(row[h["DN_mm"]])
                di_mm      = float(row[h["Di_mm"]])
                material   = str(row[h["Materiau"]]).strip()
                c_hw       = float(row[h["C_HW"]])
                eps_mm     = float(row[h["Eps_mm"]])
                e_mpa_raw  = row[h["E_MPa"]]
            except (TypeError, ValueError) as e:
                raise NetworkImportError(
                    f"Feuille 'Conduites', ligne {row_idx} : valeur invalide — {e}"
                )

            # Validation
            errors = []
            if length_m <= 0:
                errors.append(f"Longueur invalide ({length_m} m)")
            if di_mm <= 0:
                errors.append(f"Diamètre intérieur invalide ({di_mm} mm)")
            if node_up_id not in nodes_dict:
                errors.append(f"Nœud amont inconnu : '{node_up_id}'")
            if node_dn_id not in nodes_dict:
                errors.append(f"Nœud aval inconnu : '{node_dn_id}'")
            if errors:
                raise NetworkImportError(
                    f"Conduite '{pipe_id}' (ligne {row_idx}) — {'; '.join(errors)}"
                )

            # Module d'élasticité : colonne ou lookup par matériau
            if e_mpa_raw is not None and e_mpa_raw != "":
                try:
                    e_mpa = float(e_mpa_raw)
                except (TypeError, ValueError):
                    e_mpa = MATERIAL_E_MPa.get(material, 3_000.0)
            else:
                e_mpa = MATERIAL_E_MPa.get(material, 3_000.0)

            node_up = nodes_dict[node_up_id]
            node_dn = nodes_dict[node_dn_id]

            pipes.append(Pipe(
                id=pipe_id,
                length_m=length_m,
                dn_mm=dn_mm,
                di_mm=di_mm,
                material=material,
                c_hazen_williams=c_hw,
                roughness_epsilon_mm=eps_mm,
                elastic_modulus_mpa=e_mpa,
                elevation_start_m=node_up.elevation_m,
                elevation_end_m=node_dn.elevation_m,
            ))

        if not pipes:
            raise NetworkImportError("Aucune conduite valide trouvée dans la feuille 'Conduites'.")

        nodes = list(nodes_dict.values())
        return nodes, pipes

    @staticmethod
    def build_elevation_profile(pipes: List[Pipe]) -> List[Tuple[float, float]]:
        """Construit le profil en long complet (distance_cumulée, altitude).

        Returns:
            Liste de (distance_m, altitude_m) pour chaque jonction et point aval.
        """
        profile: List[Tuple[float, float]] = []
        cumul = 0.0
        for i, p in enumerate(pipes):
            if i == 0:
                profile.append((0.0, p.elevation_start_m))
            cumul += p.length_m
            profile.append((cumul, p.elevation_end_m))
        return profile

    @staticmethod
    def validate_series_connectivity(pipes: List[Pipe]):
        """Vérifie que les conduites forment bien une série continue amont→aval."""
        for i in range(len(pipes) - 1):
            e1 = pipes[i].elevation_end_m
            e2 = pipes[i + 1].elevation_start_m
            if abs(e1 - e2) > 0.01:
                warnings.warn(
                    f"Discontinuité d'altitude entre la conduite '{pipes[i].id}' "
                    f"(aval={e1:.2f} m) et '{pipes[i+1].id}' (amont={e2:.2f} m)",
                    UserWarning
                )
