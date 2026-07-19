# AEP-Hydra

**Simulation de Régime Permanent et Transitoire pour Conduites de Refoulement AEP**

Application Python avec interface graphique (PyQt6) pour l'analyse des pressions
(surpression et dépression) sur les conduites principales et de refoulement
d'un réseau d'Adduction d'Eau Potable.

![Python 3.10+](https://img.shields.io/badge/Python-3.10+-blue)
![PyQt6](https://img.shields.io/badge/PyQt6-6.5+-green)
![License](https://img.shields.io/badge/License-Private-red)

---

## Capture d'écran

```
┌──────────────────────────────────────────────────────────────────┐
│  Fichier  │  Rapports  │  Aide                                  │
├──────────────┬───────────────────────────────────────────────────┤
│ Paramètres   │  [Régime Permanent] [Transitoire] [Résultats]    │
│              │                                                   │
│ Matériau  ▼  │  ┌─ Résultats ─────────────────────────────────┐ │
│ DN        ▼  │  │ Débit: 100 L/s | Vitesse: 1.41 m/s          │ │
│ Longueur     │  │ Pmin: 2.15 bar | Pmax: 8.30 bar             │ │
│ Cote amont   │  └──────────────────────────────────────────────┘ │
│ Cote aval    │                                                   │
│ Débit        │  ┌─ Graphique HGL/EGL ─────────────────────────┐ │
│ Pression     │  │ ╲        EGL (ligne rouge)                  │ │
│              │  │   ╲──── HGL (ligne bleue)                   │ │
│ [Calculer]   │  │ ▓▓▓▓▓▓▓▓▓ Terrain (rempli)                 │ │
│              │  └──────────────────────────────────────────────┘ │
└──────────────┴───────────────────────────────────────────────────┘
```

---

## Fonctionnalités

### Régime Permanent
- **Hazen-Williams** : pertes de charge par frottement (C = 100-150)
- **Darcy-Weisbach** : pertes de charge avec facteur Colebrook-White
- **Ligne d'énergie** (EGL) et **ligne piézométrique** (HGL)
- Résolution itérative station de pompage → réservoir
- Vérification des contraintes (P_min > P_vapeur, V < V_max)

### Régime Transitoire
- **Méthode des Caractéristiques (MOC)** : simulation water hammer complète
- **Modèle simplifié** : colonnes hydrauliques, fréquence propre
- **Surpression de Joukowsky** : ΔP = ρ × c × ΔV
- **Ballon anti-bélier** : modèle compression polytrope
- Scénarios : fermeture vanne, arrêt pompe, rupture conduite
- Analyse surpression / dépression aux points critiques

### Base de Données Intégrée
- 66 conduites : Acier soudé, PEHD, Fonte ductile, PVC-U, PRV
- 12 ballons anti-bélier : 25L à 5000L
- 9 matériaux avec modules d'élasticité
- Propriétés physiques de l'eau (5°C - 30°C)
- Données NORMALISEES (DN63 à DN500)

### Interface Graphique (PyQt6)
- Saisie paramètres conduite interactive
- Profil piézométrique (distance vs cote)
- Graphiques pression vs temps (transitoire)
- Gestion de projets : Nouveau, Ouvrir, Enregistrer

### Export Rapports
- **PDF** : rapport complet avec graphiques (fpdf2)
- **Word** : rapport DOCX avec tableaux (python-docx)
- **Excel** : rapport XLSX avec graphiques natifs (openpyxl)
- Choix du dossier de destination

---

## Installation

### Prérequis
- Python 3.10 ou supérieur
- pip

### Installation

```bash
# Cloner le dépôt
git clone https://github.com/MK_ANTI_BELIER/AEP-Hydra.git
cd AEP-Hydra

# Installer les dépendances
pip install -r requirements.txt

# Lancer l'application
python main.py
```

### Dépendances

| Package | Usage |
|---------|-------|
| PyQt6 | Interface graphique |
| numpy | Calcul scientifique |
| scipy | Résolution numérique |
| matplotlib | Graphiques |
| fpdf2 | Export PDF |
| python-docx | Export Word |
| openpyxl | Export Excel |
| pytest | Tests |

---

## Structure du projet

```
AEP-Hydra/
├── main.py                    # Point d'entrée
├── config.py                  # Constantes physiques
├── aep_hydra.db               # Base de données SQLite
│
├── database/                  # Gestion données
│   ├── db_manager.py
│   ├── pipe_catalog.py        # 66 conduites normalisées
│   ├── water_properties.py    # Eau 5°C-30°C
│   ├── material_catalog.py    # 9 matériaux
│   └── tank_catalog.py        # 12 ballons anti-bélier
│
├── models/                    # Modèles de données
│   ├── pipe.py                # Conduite de refoulement
│   ├── pump.py                # Pompe centrifuge
│   ├── valve.py               # Vanne (fermeture)
│   ├── reservoir.py           # Réservoir
│   ├── hydropneumatic_tank.py # Ballon anti-bélier
│   ├── node.py                # Nœud réseau
│   └── network.py             # Réseau dirigé
│
├── hydraulic/                 # Moteurs de calcul
│   ├── steady/                # Régime permanent
│   │   ├── hazen_williams.py
│   │   ├── colebrook.py
│   │   ├── darcy_weisbach.py
│   │   ├── energy_line.py     # EGL / HGL
│   │   └── solver_steady.py
│   └── transient/             # Régime transitoire
│       ├── wave_speed.py      # Célérité onde
│       ├── joukowsky.py       # Surpression
│       ├── moc.py             # Méthode Caractéristiques
│       ├── tank_boundary.py   # Ballon comme BC
│       ├── valve_closure.py   # Profils fermeture
│       └── simplified_model.py
│
├── gui/                       # Interface PyQt6
│   ├── main_window.py         # Fenêtre principale
│   ├── panels/                # Panneaux
│   │   ├── input_panel.py
│   │   ├── tank_panel.py
│   │   ├── steady_results.py
│   │   ├── transient_panel.py
│   │   └── transient_results.py
│   └── widgets/
│       └── chart_widget.py    # Widget matplotlib
│
├── results/                   # Export rapports
│   ├── export_pdf.py
│   ├── export_word.py
│   └── export_excel.py
│
├── tests/                     # Tests unitaires
│   ├── test_models.py
│   ├── test_steady.py
│   ├── test_transient.py
│   └── test_database.py
│
└── examples/                  # Projets exemples
    └── conduite_dn300_2km.aephydra
```

---

## Formules Principales

### Régime Permanent

| Méthode | Formule |
|---------|---------|
| Hazen-Williams | `h_f = 10.67 × L × Q^1.852 / (C^1.852 × D^4.87)` |
| Darcy-Weisbach | `h_f = f × (L/D) × V²/(2g)` |
| Colebrook-White | `1/√f = -2log₁₀(ε/(3.7D) + 2.51/(Re√f))` |

### Régime Transitoire

| Paramètre | Formule |
|-----------|---------|
| Célérité | `c = √(K / (ρ(1 + KD/(Ee))))` |
| Joukowsky | `ΔP = ρ × c × ΔV` |
| Condition CFL | `Δt = Δx / c` |
| Ballon anti-bélier | `P × V^n = P₀ × V₀^n` |

---

## Données Techniques

### Coefficients Hazen-Williams

| Matériau | C (neuf) | C (10 ans) | C (20 ans) |
|----------|----------|------------|------------|
| Acier soudé | 140 | 130 | 120 |
| PEHD | 150 | 140 | 135 |
| Fonte ductile | 140 | 130 | 120 |
| PVC-U | 150 | 145 | 140 |
| PRV | 150 | 140 | 135 |

### Célérité de l'onde (water hammer)

| Matériau | c (m/s) |
|----------|---------|
| Acier soudé | 1000 - 1200 |
| PEHD | 300 - 400 |
| Fonte ductile | 1000 - 1100 |
| PVC-U | 300 - 500 |
| PRV | 350 - 500 |

---

## Lancement des tests

```bash
cd AEP-Hydra
python -m pytest tests/ -v
```

**105 tests** couvrant :
- Modèles de données
- Régime permanent (HW, DW, Colebrook, EGL)
- Régime transitoire (WaveSpeed, Joukowsky, MOC, TankBoundary)
- Catalogues de la base de données

---

## Auteurs

- **MK_ANTI_BELIER** — Développeur & Ingénieur Hydraulicien

---

## Licence

Projet privé — Usage professionnel et académique autorisé.

---

*AEP-Hydra v1.0 — Juillet 2026*
