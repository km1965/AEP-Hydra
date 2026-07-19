# PLAN DE TRAVAIL — AEP-Hydra

## Simulation Régime Permanent & Transitoire — Conduites de Refoulement AEP

**Objectif** : Développer une application Python avec GUI PyQt6 pour analyser les
pressions (surpression / dépression) sur les conduites principales et de refoulement
d'un réseau d'Adduction d'Eau Potable (Station de pompage → Réservoir).

---

## TABLE DES MATIÈRES

1. [Architecture du Projet](#1-architecture-du-projet)
2. [Phase 1 — Base de Données Intégrée](#2-phase-1--base-de-données-intégrée)
3. [Phase 2 — Modèles de Données](#3-phase-2--modèles-de-données)
4. [Phase 3 — Moteur Régime Permanent](#4-phase-3--régime-permanent)
5. [Phase 4 — Moteur Régime Transitoire](#5-phase-4--régime-transitoire)
6. [Phase 5 — Interface GUI PyQt6](#6-phase-5--interface-gui-pyqt6)
7. [Phase 6 — Intégration & Validation](#7-phase-6--intégration--validation)
8. [Planning Prévisionnel](#8-planning-prévisionnel)

---

## 1. Architecture du Projet

```
AEP-Hydra/
├── main.py                          # Point d'entrée application
├── requirements.txt                 # Dépendances Python
├── config.py                        # Constantes physiques, unités, config
│
├── database/                        # Base de données SQLite intégrée
│   ├── __init__.py
│   ├── db_manager.py                # Gestionnaire connexion/schéma
│   ├── pipe_catalog.py              # Catalogue conduites (Ø, matériaux, PN, C_HW)
│   ├── water_properties.py          # Propriétés physiques de l'eau
│   ├── material_catalog.py          # Modules élastiques matériaux
│   └── tank_catalog.py              # Catalogue ballons anti-bélier
│
├── models/                          # Modèles de données (dataclasses)
│   ├── __init__.py
│   ├── pipe.py                      # Classe Conduite
│   ├── node.py                      # Nœud (jonction, réservoir, station)
│   ├── pump.py                      # Pompe (courbe caractéristique H(Q))
│   ├── valve.py                     # Vanne (clapet, régul., sectionnement)
│   ├── reservoir.py                 # Réservoir (cote piézométrique)
│   ├── hydropneumatic_tank.py       # Ballon anti-bélier (hydropneumatique)
│   └── network.py                   # Réseau orienté (graphe de conduites)
│
├── hydraulic/                       # Moteurs de calcul hydraulique
│   ├── __init__.py
│   ├── constants.py                 # g, ρ_eau, ν, conversions unités
│   ├── steady/                      # --- Régime Permanent ---
│   │   ├── __init__.py
│   │   ├── hazen_williams.py        # Pertes de charge Hazen-Williams
│   │   ├── darcy_weisbach.py        # Pertes de charge Darcy-Weisbach
│   │   ├── colebrook.py             # Frottement Colebrook-White
│   │   ├── energy_line.py           # Ligne d'énergie / piézométrique
│   │   └── solver_steady.py         # Résolution conduite unique (station→réservoir)
│   │
│   └── transient/                   # --- Régime Transitoire ---
│       ├── __init__.py
│       ├── wave_speed.py            # Célérité de l'onde (c = f(K, E, D, e))
│       ├── moc.py                   # Méthode des Caractéristiques (MOC)
│       ├── simplified_model.py      # Modèle colonnes hydrauliques simplifié
│       ├── joukowsky.py             # Surpression de Joukowsky
│       ├── tank_boundary.py         # Condition aux limites ballon anti-bélier
│       └── valve_closure.py         # Fermeture progressive vanne
│
├── results/                         # Sorties & visualisation
│   ├── __init__.py
│   ├── plots.py                     # Courbes matplotlib (HGL, EGL, P vs t)
│   ├── report_pdf.py                # Génération rapports PDF avec graphes
│   ├── report_docx.py               # Génération rapports Word (.docx)
│   └── report_xlsx.py               # Génération rapports Excel (.xlsx)
│
└── gui/                             # Interface graphique PyQt6/PySide6
    ├── __init__.py
    ├── main_window.py               # Fenêtre principale (QMainWindow)
    ├── panels/
    │   ├── input_panel.py           # Saisie paramètres conduite
    │   ├── tank_panel.py            # Paramètres ballon anti-bélier
    │   ├── steady_results.py        # Vue résultats régime permanent
    │   ├── transient_panel.py       # Paramètres régime transitoire
    │   └── transient_results.py     # Vue résultats transitoire
    ├── widgets/
    │   ├── pipe_canvas.py           # Widget dessin conduite schématique
    │   └── chart_widget.py          # Widget matplotlib intégré
    └── resources.py                 # Icons, styles, thème
```

---

## 2. Phase 1 — Base de Données Intégrée

**Fichier** : `database/db_manager.py` (SQLite embarquée `aep_hydra.db`)

### Table `pipe_catalog` — Catalogue des conduites

| Colonne | Type | Description |
|---------|------|-------------|
| id | INTEGER PK | Identifiant unique |
| designation | TEXT | Ex: "Acier soudé DN200 PN16" |
| material | TEXT | Acier soudé, PEHD, Fonte ductile, PVC, Amiante-ciment |
| dn_mm | REAL | Diamètre nominal (mm) |
| dext_mm | REAL | Diamètre extérieur (mm) |
| e_mm | REAL | Épaisseur de paroi (mm) |
| di_calc | REAL | Diamètre intérieur calculé (mm) |
| pn_bar | REAL | Pression nominale (bar) |
| c_hazen_williams | REAL | Coefficient C de Hazen-Williams (100-150) |
| roughness_epsilon_mm | REAL | Rugosité absolue ε (mm) |
| e_module_mpa | REAL | Module d'élasticité du matériau E (MPa) |
| weight_kg_m | REAL | Poids linéique (kg/m) |
| cost_eur_m | REAL | Coût unitaire (€/m) — optionnel |

**Données types intégrées :**

| Matériau | C_HW | ε (mm) | E (MPa) | Exemples DN |
|----------|------|--------|---------|-------------|
| Acier soudé | 130 | 0.045 | 210 000 | DN100-DN2000 |
| PEHD (PN10-16) | 140 | 0.007 | 800 | DN63-DN630 |
| Fonte ductile | 130 | 0.26 | 170 000 | DN80-DN2600 |
| PVC-U (PN10-16) | 150 | 0.0025 | 3 000 | DN63-DN630 |
| PVC-O (PN16-25) | 150 | 0.0025 | 4 000 | DN100-DN1000 |
| Amiante-ciment | 140 | 0.03 | 35 000 | DN100-DN900 |
| Béton précontraint | 130 | 0.3 | 35 000 | DN400-DN3000 |

### Table `water_properties` — Propriétés de l'eau

| Colonne | Type | Description |
|---------|------|-------------|
| temperature_c | REAL PK | Température (°C) |
| density_kg_m3 | REAL | Masse volumique ρ (kg/m³) |
| dynamic_viscosity_pa_s | REAL | Viscosité dynamique μ (Pa·s) |
| kinematic_viscosity_m2_s | REAL | Viscosité cinématique ν (m²/s) |
| bulk_modulus_gpa | REAL | Module de compressibilité K (GPa) |
| vapor_pressure_bar | REAL | Pression de vapeur saturante (bar) |
| sound_speed_ms | REAL | Vitesse du son dans l'eau (m/s) |

**Données types :**

| T (°C) | ρ (kg/m³) | μ (×10⁻³ Pa·s) | ν (×10⁻⁶ m²/s) | K (GPa) | P_vap (bar) |
|---------|-----------|-----------------|------------------|---------|-------------|
| 5 | 999.9 | 1.519 | 1.519 | 2.05 | 0.00872 |
| 10 | 999.7 | 1.307 | 1.307 | 2.11 | 0.01228 |
| 15 | 999.1 | 1.139 | 1.139 | 2.15 | 0.01705 |
| 20 | 998.2 | 1.002 | 1.004 | 2.19 | 0.02339 |
| 25 | 997.0 | 0.890 | 0.893 | 2.23 | 0.03169 |
| 30 | 995.6 | 0.798 | 0.801 | 2.26 | 0.04246 |

### Table `material_catalog` — Matériaux de conduites

| Colonne | Type | Description |
|---------|------|-------------|
| id | INTEGER PK | Identifiant |
| name | TEXT | Nom du matériau |
| elastic_modulus_mpa | REAL | Module d'élasticité E (MPa) |
| density_kg_m3 | REAL | Masse volumique (kg/m³) |
| max_pn_bar | REAL | PN max disponible |
| corrosion_resistance | TEXT | Faible/Moyen/Bon/Excellente |

### Table `hydropneumatic_tank_catalog` — Ballons anti-bélier

| Colonne | Type | Description |
|---------|------|-------------|
| id | INTEGER PK | Identifiant |
| designation | TEXT | Ex: "Tank 500L membrane PN10" |
| volume_total_l | REAL | Volume total (litres) |
| volume_air_initial_l | REAL | Volume d'air initial (litres) |
| precharge_bar | REAL | Pression pré-charge (bar) — pression d'air à vide |
| pression_max_bar | REAL | Pression max de service (bar) |
| pression_min_bar | REAL | Pression min de service (bar) |
| orifice_dn_mm | REAL | DN raccordement (mm) |
| type_membrane | TEXT | "membrane" / "vessie" / "air_comprime" |
| hauteur_m | REAL | Hauteur du ballon (m) |
| weight_kg | REAL | Poids à vide (kg) |

**Données types intégrées :**

| Volume (L) | Pré-charge (bar) | P_min (bar) | P_max (bar) | DN raccord (mm) |
|------------|------------------|-------------|-------------|-----------------|
| 25 | 1.0 | 1.5 | 10 | DN32 |
| 50 | 1.5 | 2.0 | 10 | DN32 |
| 100 | 1.5 | 2.0 | 10 | DN40 |
| 200 | 2.0 | 2.5 | 10 | DN50 |
| 300 | 2.0 | 3.0 | 10 | DN50 |
| 500 | 2.0 | 3.0 | 10 | DN63 |
| 750 | 2.0 | 3.0 | 10 | DN80 |
| 1000 | 2.0 | 3.0 | 16 | DN100 |
| 1500 | 2.0 | 3.0 | 16 | DN100 |
| 2000 | 2.0 | 3.0 | 16 | DN100 |
| 3000 | 2.5 | 4.0 | 16 | DN150 |
| 5000 | 2.5 | 4.0 | 16 | DN150 |

---

## 3. Phase 2 — Modèles de Données

Utilisation de `dataclasses` Python (pydantic pour validation optionnelle).

### Classe `Pipe` (Conduite de refoulement)
```python
@dataclass
class Pipe:
    id: str
    length_m: float            # Longueur (m)
    dn_mm: float               # Diamètre nominal (mm)
    di_mm: float               # Diamètre intérieur (mm)
    material: str              # Matériau
    c_hazen_williams: float    # Coefficient C (HW)
    roughness_epsilon_mm: float  # Rugosité ε (mm)
    elastic_modulus_mpa: float # Module E (MPa)
    elevation_start_m: float   # Cote amont (m)
    elevation_end_m: float     # Cote aval (m)
    flow_rate_m3s: float       # Débit Q (m³/s)
    pressure_start_bar: float  # Pression amont (bar)
```

### Classe `Pump` (Station de pompage)
```python
@dataclass
class Pump:
    id: str
    name: str
    # Courbe caractéristique H = H0 - A*Q²
    h0_m: float               # H à Q=0 (m)
    coefficient_a: float       # Coefficient A
    q_max_m3s: float           # Débit max (m³/s)
    h_max_m: float             # Hauteur max (m)
    efficiency_curve: dict     # {Q: eta} rendement
    power_kw: float            # Puissance nominale (kW)
    speed_rpm: float           # Vitesse (tr/min)
```

### Classe `Valve` (Vanne)
```python
@dataclass
class Valve:
    id: str
    type: str                  # "clapet" | "regulation" | "sectionnement"
    kv: float                  # Coefficient Kv
    closure_time_s: float      # Temps de fermeture (s) — transitoire
    closure_type: str          # "lineaire" | "rapide" | "lente"
    position_open: float       # 1.0 = ouvert, 0.0 = fermé
```

### Classe `Reservoir`
```python
@dataclass
class Reservoir:
    id: str
    name: str
    elevation_m: float         # Cote piézométrique (m)
    water_level_m: float       # Hauteur d'eau (m)
    volume_m3: float           # Volume (m³)
    pressure_bar: float        # Pression en surface (atm ≈ 0)
```

### Classe `HydropneumaticTank` (Ballon anti-bélier)
```python
@dataclass
class HydropneumaticTank:
    id: str
    name: str
    volume_total_m3: float         # Volume total (m³)
    volume_air_initial_m3: float   # Volume d'air initial (m³)
    precharge_bar: float           # Pré-charge (bar)
    max_pressure_bar: float        # P max (bar)
    min_pressure_bar: float        # P min (bar)
    elevation_m: float             # Cote d'installation (m)
    orifice_dn_mm: float           # DN raccordement (mm)
    polytropic_index: float        # n (1.0 = isotherme, 1.4 = adiabatique)

    def air_pressure(self, volume_air: float) -> float:
        """Loi polytope : P × V^n = P₀ × V₀^n"""
        return self.precharge_bar * (self.volume_air_initial_m3 / volume_air) ** self.polytropic_index

    def available_volume(self) -> float:
        """Volume d'eau mobilisable = V_total - V_air_min"""
        v_air_min = self.volume_total_m3 * (self.min_pressure_bar / self.max_pressure_bar) ** (1 / self.polytropic_index)
        return self.volume_total_m3 - v_air_min

    def time_to_empty(self, flow_rate_m3s: float) -> float:
        """Temps de vidange (s) = Volume mobilisable / débit"""
        return self.available_volume() / flow_rate_m3s
```

### Classe `Network` (Réseau orienté)
```python
@dataclass
class Network:
    name: str
    pipes: List[Pipe]
    nodes: List[Node]
    pumps: List[Pump]
    valves: List[Valve]
    reservoirs: List[Reservoir]
    tanks: List[HydropneumaticTank]    # Ballons anti-bélier

    def add_pipe(self, pipe: Pipe) -> None
    def get_path(self, start: str, end: str) -> List[Pipe]
    def total_length(self) -> float
    def validate(self) -> bool  # Cohérence diamètres, débits, etc.
```

---

## 4. Phase 3 — Régime Permanent

### 4.1 Pertes de charge — Hazen-Williams

**Formule (SI) :**
```
h_f = (10.67 × L × Q^1.852) / (C^1.852 × D^4.87)
```
- `h_f` : perte de charge par frottement (m)
- `L` : longueur de conduite (m)
- `Q` : débit (m³/s)
- `C` : coefficient Hazen-Williams (100-150 selon matériau/âge)
- `D` : diamètre intérieur (m)

**Variante vitesse :**
```
h_f = 10.67 × L × V^1.852 / (C^1.852 × D^1.167)
```
où `V = Q / (π × D²/4)`

### 4.2 Pertes de charge — Darcy-Weisbach

**Formule :**
```
h_f = f × (L/D) × V²/(2g)
```
- `f` : facteur de frottement (Darcy) — sans dimension
- `V` : vitesse d'écoulement (m/s)
- `g` : gravité (9.81 m/s²)

**Calcul de f — Colebrook-White (implicite) :**
```
1/√f = -2 × log₁₀(ε/(3.7D) + 2.51/(Re×√f))
```
- `ε` : rugosité absolue (m)
- `Re` : nombre de Reynolds = V×D/ν

**Résolution itérative** : Newton-Raphson ou formule explicite de Swamee-Jain :
```
f = 0.25 / [log₁₀(ε/(3.7D) + 5.74/Re^0.9)]²
```

### 4.3 Ligne d'énergie (EGL/HGL)

```
EGL : Z + P/(ρg) + V²/(2g)     (ligne d'énergie totale)
HGL : Z + P/(ρg)                 (ligne piézométrique)
```

### 4.4 Résolution — Conduite unique (Station → Réservoir)

**Algorithme itératif :**
1. Estimer Q initial (ex: vitesse = 1.5 m/s → Q = V × A)
2. Calculer h_f totale (somme conduites + singularités)
3. Équation d'énergie : H_pompe = ΔZ + h_f + P_aval/(ρg)
4. Ajuster Q par Newton-Raphson jusqu'à convergence
5. Vérifier : P_min > P_vapeur (pas de cavitation) et P_max < PN conduit

### 4.5 Singularités (pertes de charge localisées)

```
h_s = K × V²/(2g)
```

| Élément | K typique |
|---------|-----------|
| Coude 90° rayon court | 0.9 |
| Coude 90° long rayon | 0.6 |
| Coude 45° | 0.4 |
| Té passage droit | 0.6 |
| Té déviation | 1.8 |
| Vanne ouverte (clapet) | 2.5 |
| Vanne à globe | 10 |
| Sortie réservoir | 1.0 |
| Entrée réservoir | 0.5 |

---

## 5. Phase 4 — Régime Transitoire

### 5.1 Célérité de l'onde (water hammer)

```
c = √( K / (ρ × (1 + (K × D)/(E × e))) )
```
- `c` : célérité (m/s)
- `K` : module de compressibilité de l'eau (GPa)
- `E` : module d'élasticité du matériau (MPa → GPa)
- `D` : diamètre intérieur (m)
- `e` : épaisseur de paroi (m)

**Valeurs typiques :**
| Conduite | c (m/s) |
|----------|---------|
| Acier | 1000-1200 |
| PEHD | 300-400 |
| Fonte ductile | 1000-1100 |
| PVC | 300-500 |

### 5.2 Surpression de Joukowsky

```
ΔH = c × ΔV / g
ΔP = ρ × c × ΔV
```
- `ΔV` : variation brutale de vitesse (m/s)
- Exemple : Acier DN200, V=2 m/s → ΔP = 998 × 1100 × 2 / 10⁵ ≈ 219 bar !

### 5.3 Méthode des Caractéristiques (MOC)

**Principe :** Résolution le long des lignes caractéristiques C+ et C- :

```
C+ : dx/dt = +V + c   →   H_P = H_A + (c/g)(V_P - V_A) - h_f
C- : dx/dt = -V + c   →   H_P = H_B - (c/g)(V_P - V_B) + h_f
```

**Paramètres numériques :**
- Discrétisation spatiale : Δx = L / N (N nombre de segments)
- Pas de temps : Δt = Δx / c (condition de Courant CFL)
- Nombre de Mach numérique : CFL = c × Δt / Δx ≤ 1

**Conditions aux limites :**
| Élément | Condition |
|---------|-----------|
| Réservoir | H = constante (H_max) |
| Pompe (arrêt) | Q(t) décroissant selon courbe |
| Vanne (fermeture) | τ(t) = 1 → 0, Q = τ × Q₀ × √(ΔH/ΔH₀) |
| Bout fermé | Q = 0 |
| **Ballon anti-bélier** | **Loi polytope P×V^n = cste (voir 5.6)** |

### 5.4 Modèle simplifié (Colonnes hydrauliques)

Pour analyse rapide sans maillage :

```
Fréquence fondamentale : f₀ = c / (4L)
Période : T₀ = 4L / c
Surpression max : ΔP = ρ × c × V₀
Surpression min : ΔP_min = -ρ × c × V₀
```

### 5.5 Scénarios de simulation transitoire

| Scénario | Description | Criticité |
|----------|-------------|-----------|
| Fermeture vanne | Fermeture progressive (0.1s → 60s) | Très critique |
| Arrêt pompe | Coupure alimentation, descente en fréquence | Critique |
| Amorçage pompe | Démarrage, ouverture vanne | Modéré |
| Rupture conduite | Perte brutale de pression | Catastrophique |
| Vannes de sectionnement | Fermeture séquentielle | Critique |

### 5.6 Ballon Anti-Bélier — Condition aux limites MOC

Le ballon anti-bélier constitue une condition aux limites dynamique dans le MOC :

```
Loi polytope de l'air :
  P_air(t) = P_précharge × (V₀ / V_air(t))^n

Où :
  V₀ = volume d'air initial (m³)
  n = indice polytrope (1.0 = isotherme, 1.4 = adiabatique)
  V_air(t) = V₀ + ∫Q_ballon(t)dt
    Q > 0 : gonflement (absorption surpression)
    Q < 0 : dégonflement (compensation dépression)

Équation de continuité au nœud ballon :
  H_P = (P_air(t) / (ρg)) + Z_ballon

Limites :
  P_air(t) ∈ [P_min, P_max]
  Si P_air = P_max → ballon saturé, plus d'absorption
  Si P_air = P_min → ballon vidé, plus de compensation
```

**Efficacité du ballon :**
| Scénario | Rôle du ballon |
|----------|----------------|
| Fermeture vanne | Absorbe surpression (gonflement air) |
| Arrêt pompe | Compense dépression (dégonflement air) |
| Rupture conduite | Maintient pression minimale |
| Column separation | Empêche le vide (anti-vide) |

---

## 6. Phase 5 — Interface GUI PyQt6

### 6.1 Structure de la fenêtre principale

```
┌─────────────────────────────────────────────────────┐
│  AEP-Hydra — Simulation Hydraulique Conduites AEP  │
├─────┬───────────────────────────────────────────────┤
│     │  [Onglets]                                    │
│ M   │  ┌──────────┬──────────┬──────────┬─────────┐ │
│ E   │  │Paramètres│ Régime   │Transitoire│Résultats│ │
│ N   │  │Conduite  │Permanent │          │& Rapport│ │
│ U   │  └──────────┴──────────┴──────────┴─────────┘ │
│     │                                               │
│ N   │  ┌───────────────────────────────────────────┐ │
│ A   │  │                                           │ │
│ V   │  │     Zone de contenu principal             │ │
│     │  │     (saisie / graphiques / tableaux)      │ │
│     │  │                                           │ │
│     │  └───────────────────────────────────────────┘ │
│     │                                               │
│     │  ┌───────────────────────────────────────────┐ │
│     │  │  Barre de statut : Q, V, Re, P_min/P_max │ │
│     │  └───────────────────────────────────────────┘ │
└─────┴───────────────────────────────────────────────┘
```

### 6.2 Onglet Paramètres Conduite
- Sélection matériau (combo box → remplit C, ε, E)
- Saisie DN (combo box standard : DN100...DN1000)
- Longueur de conduite (m)
- Cote amont / aval (m)
- Débit de service (L/s ou m³/h)
- Température de l'eau (°C)
- Type de vanne + temps de fermeture

### 6.3 Onglet Régime Permanent
- Choix méthode : Hazen-Williams / Darcy-Weisbach
- Tableau résultats : HGL, EGL le long de la conduite
- Graphique profil piézométrique (distance vs cote)
- Graphique pression vs distance
- Vérification : P_min > P_vapeur, V < V_max, P < PN

### 6.4 Onglet Régime Transitoire & Ballon Anti-Bélier
- **Paramètres MOC** : N segments, temps simulation, scénario
- **Paramètres ballon** :
  - Sélection taille (25L → 5000L)
  - Pré-charge, P_min, P_max
  - Cote d'installation
  - Indice polytrope n
- **Résultats transitoires** :
  - Graphique pression vs temps (au points critiques)
  - Graphique HGL transitoire (animation ou multi-traces)
  - Tableau : pressions extrêmes aux nœuds
  - Efficacité ballon (pression absorbée/soulagée)

### 6.5 Onglet Résultats & Rapport
- Synthèse : tableau récapitulatif
- **Export PDF** : rapport complet avec graphes intégrés
- **Export Word (.docx)** : rapport éditable avec images
- **Export Excel (.xlsx)** : tableaux de résultats + graphiques
- Graphiques exportables individuellement (PNG, SVG)

---

## 7. Phase 6 — Intégration & Validation

### 7.1 Cas de validation

**Cas 1 — Régime permanent simple :**
- Conduite acier DN300, L=2000m, Q=100 L/s
- Vérification : h_f HW vs DW (écart < 5%)
- Comparaison avec calcul manuel

**Cas 2 — Water hammer Joukowsky :**
- Acier DN200, L=1000m, V=2m/s, fermeture instantanée
- ΔP théorique = ρ×c×V
- Vérification MOC converge vers ΔP_joukowsky

**Cas 3 — Fermeture progressive vanne :**
- Comparaison Allievi/Michaud avec résultats publiés
- Vérification nombre d'ondes

**Cas 4 — Ballon anti-bélier :**
- Fermeture vanne avec et sans ballon
- Comparaison pic de pression (réduction attendue 40-70%)
- Vérification loi polytope du ballon

**Cas 5 — Cas réel station de pompage :**
- Données relevées terrain (mesures pression)
- Calibration des paramètres

### 7.2 Tests unitaires
- Tests formules HW, DW, Colebrook
- Tests MOC (convergence, stabilité CFL)
- Tests ballon anti-bélier (loi polytope, limites)
- Tests interfaces (pytest-qt)

---

## 8. Planning Prévisionnel

| Phase | Description | Durée estimée | Priorité |
|-------|-------------|---------------|----------|
| **P1** | Base de données + schéma SQLite (conduites + eau + matériaux + ballon) | 1 jour | Haute |
| **P2** | Modèles de données (Pipe + Pump + Valve + Reservoir + Tank) | 0.5 jour | Haute |
| **P3** | Moteur régime permanent (HW + DW + singularités) | 2 jours | Haute |
| **P4** | Moteur régime transitoire (MOC + Joukowsky + ballon BC) | 4 jours | Haute |
| **P4b** | Modèle simplifié (colonnes hydrauliques) | 0.5 jour | Moyenne |
| **P5** | Interface GUI PyQt6 (conduite + ballon + résultats) | 3.5 jours | Haute |
| **P6** | Intégration GUI ↔ Moteurs | 1 jour | Haute |
| **P7** | Tests validation + cas tests (incluant ballon) | 1 jour | Moyenne |
| **P8** | Rapports (PDF + Word + Excel) avec graphes | 1.5 jour | Moyenne |
| **TOTAL** | | **~15 jours** | |

---

## Équations Récapitulatives

### Régime Permanent
```
Hazen-Williams :  h_f = 10.67 × L × Q^1.852 / (C^1.852 × D^4.87)
Darcy-Weisbach :  h_f = f × (L/D) × V²/(2g)
Colebrook :       1/√f = -2log₁₀(ε/3.7D + 2.51/(Re√f))
Singularités :    h_s = K × V²/(2g)
Énergie :         H_total = Z + P/(ρg) + V²/(2g)
```

### Régime Transitoire
```
Célérité :        c = √(K / (ρ(1 + KD/(Ee))))
Joukowsky :       ΔP = ρ × c × ΔV
MOC C+ :          H_P = H_A + (c/g)(V_P - V_A) - h_f
MOC C- :          H_P = H_B - (c/g)(V_P - V_B) + h_f
CFL :             Δt = Δx / c ≤ 1
```

### Ballon Anti-Bélier
```
Loi polytope :    P × V^n = P₀ × V₀^n
Volume mobilisable : V_mobil = V_total × [1 - (P_min/P_max)^(1/n)]
Temps de réponse :  Δt_ballon = V_mobil / Q_crête
```

---

*Document généré le 18/07/2026 — Mis à jour le 19/07/2026*
*AEP-Hydra v1.1 — Ajout ballon anti-bélier + rapports Word/Excel*
*Développeur : MK_ANTI_BELIER*
