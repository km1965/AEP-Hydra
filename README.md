# AEP-Hydra

**Simulation de Régime Permanent et Transitoire pour Conduites de Refoulement AEP**

Application Python avec interface graphique (PyQt6) pour l'analyse des pressions
(surpression et dépression) sur les conduites principales et de refoulement
d'un réseau d'Adduction d'Eau Potable.

![Python 3.10+](https://img.shields.io/badge/Python-3.10+-blue)
![PyQt6](https://img.shields.io/badge/PyQt6-6.5+-green)
![License](https://img.shields.io/badge/License-MIT-green)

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

### Analyse Multi-tronçons
- **Import de réseau complet** depuis un fichier Excel (nœuds et conduites).
- **Calcul en série** de conduites avec des caractéristiques différentes (diamètre, matériau).
- **Gestion des discontinuités d'impédance** aux jonctions pour une simulation transitoire précise.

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

## Modèles d'Importation Excel

Pour faciliter l'import de réseaux, l'application utilise un fichier Excel avec deux feuilles : `Noeuds` et `Conduites`. Voici un exemple pour un réseau simple.

### Feuille `Noeuds`

Définit les points de jonction du réseau avec leur altitude.

| ID | Nom | Altitude_m |
|:---|:---|:---|
| N1 | Réservoir Amont | 150 |
| N2 | Jonction | 140 |
| N3 | Point de livraison | 120 |

### Feuille `Conduites`

Définit les tronçons reliant les nœuds. Les altitudes de départ et de fin sont récupérées automatiquement depuis la feuille `Noeuds`.

| ID | Noeud_Amont | Noeud_Aval | Longueur_m | DN_mm | Di_mm | Materiau | C_HW | Eps_mm | E_MPa |
|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|
| P1 | N1 | N2 | 1200 | 400 | 392.4 | Fonte ductile | 130 | 0.12 | 170000 |
| P2 | N2 | N3 | 800 | 300 | 295.5 | Fonte ductile | 130 | 0.12 | 170000 |

L'application fournit un bouton "⬇ Télécharger le modèle vierge" pour obtenir un fichier `.xlsx` pré-formaté.

### Templates inclus dans `examples/`

| Fichier | Description |
|---------|-------------|
| `template_reseau_simple.xlsx` | Réseau à 2 conduites (Fonte ductile), 3 nœuds — idéal pour démarrer |
| `template_reseau_complexe.xlsx` | Réseau à 5 conduites multi-matériaux (PEHD, Fonte, PVC-U, Acier, PRV), 6 nœuds — cas réel complet |
| `conduite_dn300_2km.aephydra` | Projet AEP-Hydra例 — conduite unique DN300, 2 km |

---

## Installation

### Prérequis
- Python 3.10 ou supérieur
- pip

### Installation

```bash
# Cloner le dépôt
git clone https://github.com/km1965/AEP-Hydra.git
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
    ├── conduite_dn300_2km.aephydra
    ├── template_reseau_simple.xlsx
    └── template_reseau_complexe.xlsx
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

## Feuille de Route (Roadmap)

Voici quelques pistes pour les futures versions de AEP-Hydra :

### v1.1 : Modélisation Avancée
- **[ ] Modélisation des pompes :** Intégrer la courbe caractéristique H(Q) et l'inertie de la pompe pour simuler les arrêts.
- **[ ] Classe de base pour les conditions aux limites :** Créer une structure unifiée pour les vannes, clapets, pompes, etc.
- **[ ] Pertes de charge singulières :** Ajouter la prise en compte des pertes dues aux coudes, tés, et autres singularités.

### v1.2 : Améliorations de l'Interface
- **[ ] Graphiques interactifs :** Permettre le zoom, le déplacement (pan) et l'affichage de tooltips sur les graphiques de résultats.
- **[ ] Animation du transitoire :** Visualiser l'évolution de l'onde de pression le long du profil en long au fil du temps.
- **[ ] Écran de démarrage (Splash Screen) :** Afficher un écran d'accueil pendant le chargement de l'application.

### v2.0 : Performances et Déploiement
- **[ ] Optimisation du solveur MOC :** Utiliser des bibliothèques comme `Numba` pour accélérer les calculs sur les très grands réseaux.
- **[ ] Packaging de l'application :** Créer un exécutable standalone (`.exe` pour Windows) avec PyInstaller pour faciliter la distribution.
- **[ ] Validation académique :** Comparer les résultats de simulation avec des cas de test de la littérature (ex: Wylie & Streeter).

---

## Auteurs

- **MK_ANTI_BELIER** — Développeur & Ingénieur Hydraulicien

---

## Licence

Code distribué sous licence **MIT** (voir `LICENSE`). © 2026 Mostafa Karim Soussi.
Usage professionnel et académique autorisé.

---

*AEP-Hydra v1.0 — Juillet 2026*
