"""
Calculs ACV prospectifs (premise + Regioinvent) pour les LCI de core/lci.py.

Principe (rapide) : pour chaque base de données
  1. on factorise une seule fois la matrice technosphère ;
  2. on construit une matrice de facteurs de caractérisation C (n_indicateurs x n_flux)
     en chargeant chaque méthode une seule fois ;
  3. pour chaque LCI : s = A^-1 f (réutilise la factorisation), g = B s, scores = C g.

Sortie principale : un DataFrame "wide"
    Scenario | Year | Mineral | Stage | Geography | LCI | Total HH (DALY) | Total EQ (PDF.m2.yr) | <indicateurs>
et un format "long" avec la part de chaque indicateur dans son total (HH ou EQ).
"""
from __future__ import annotations

import re
import warnings

import bw2calc as bc
import bw2data as bd
import numpy as np
import pandas as pd
import scipy.sparse as sp

# ======================================================
# Paramètres par défaut
# ======================================================
IW21_DAMAGE_REGIO = "IMPACT World+ Damage 2.1_regionalized for ecoinvent v3.10"

AREAS = {  # m[1] de la méthode -> abréviation
    "Human health": "HH",
    "Ecosystem quality": "EQ",
}

MINERALS = {
    "Cu": "Copper",
    "Ni": "Nickel",
    "Co": "Cobalt",
    "Li": "Lithium",
    "C": "Graphite",
    "Nd": "Neodymium",
}

GEOGRAPHIES = {
    "CA": "Canada",
    "World": "World",
}

META_COLS = ["Scenario", "Year", "Mineral", "Stage", "Geography", "LCI"]
LONG_COLS = ["Area", "Indicator", "Unit", "Value", "Total", "Share"]

TIME_HORIZON = re.compile(r",\s*(short|long) term$", re.IGNORECASE)


# ======================================================
# Indicateurs
# ======================================================
def get_damage_indicators(method_family: str = IW21_DAMAGE_REGIO) -> pd.DataFrame:
    """
    Toutes les catégories de dommage d'une famille de méthodes (ex. IW+ 2.1 Damage régionalisée).

    Retourne un DataFrame : Indicator | Area (HH/EQ) | Unit | Is total | Column | Method
    'Column' est le nom de colonne utilisé dans les résultats ("Total HH (DALY)", etc.).
    """
    methods = [m for m in bd.methods if m[0] == method_family]
    if not methods:
        raise ValueError(f"Aucune méthode '{method_family}' dans le projet '{bd.projects.current}'.")

    rows = []
    for m in methods:
        area = AREAS.get(m[1], m[1])
        unit = bd.Method(m).metadata.get("unit", "")
        is_total = m[2].lower().startswith("total")
        rows.append({
            "Indicator": m[2],
            "Area": area,
            "Unit": unit,
            "Is total": is_total,
            "Column": f"Total {area} ({unit})" if is_total else m[2],
            "Method": m,
        })

    df = pd.DataFrame(rows)
    if df["Column"].duplicated().any():
        raise ValueError(f"Noms d'indicateurs dupliqués : {df.loc[df['Column'].duplicated(), 'Column'].tolist()}")

    # Totaux d'abord, puis HH, puis EQ (ordre alphabétique dans chaque domaine)
    return (
        df.sort_values(["Is total", "Area", "Indicator"], ascending=[False, False, True])
        .reset_index(drop=True)
    )


def merge_time_horizons(results: pd.DataFrame, indicators: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Somme les variantes "short term" et "long term" de chaque indicateur.

    "Climate change, human health, short term" + "..., long term" -> "Climate change, human health"
    Les totaux HH/EQ ne changent pas (ils incluent déjà les deux horizons).

    :return: (results, indicators) avec une seule colonne par indicateur.
             Dans `indicators`, la colonne "Method" contient alors la liste des méthodes sommées.
    """
    ind = indicators.copy()
    ind["Column"] = ind["Column"].str.replace(TIME_HORIZON, "", regex=True)
    ind["Indicator"] = ind["Indicator"].str.replace(TIME_HORIZON, "", regex=True)

    merged = (
        ind.groupby("Column", sort=False, as_index=False)
        .agg(Indicator=("Indicator", "first"), Area=("Area", "first"), Unit=("Unit", "first"),
             **{"Is total": ("Is total", "first")}, Method=("Method", list))
    )[indicators.columns]

    other_cols = [c for c in results.columns if c not in set(indicators["Column"])]
    values = results[list(indicators["Column"])].T.groupby(ind["Column"].to_numpy(), sort=False).sum().T
    return pd.concat([results[other_cols], values[list(merged["Column"])]], axis=1), merged


# ======================================================
# LCIs
# ======================================================
def parse_lci_label(label: str) -> dict:
    """
    "Li spodumene|mining|CA" -> {Mineral: Lithium, Stage: mining (spodumene), Geography: Canada}
    "Ni|refining POX|CA"     -> {Mineral: Nickel,  Stage: refining POX,         Geography: Canada}
    "Cu|mining|CA (EI)"      -> {Mineral: Copper,  Stage: mining (EI),          Geography: Canada}
    """
    mineral_token, stage, geo_token = (s.strip() for s in label.split("|"))
    symbol, *route = mineral_token.split(" ", 1)
    geo, *variant = geo_token.split(" ", 1)
    for extra in route + [v.strip("() ") for v in variant]:
        stage = f"{stage} ({extra})"
    return {
        "Mineral": MINERALS.get(symbol, symbol),
        "Stage": stage,
        "Geography": GEOGRAPHIES.get(geo, geo),
        "LCI": label,
    }


def resolve_inventories(inventories: dict, db_name: str) -> dict:
    """
    {label: (name, reference product, location)} -> {label: activité Brightway} dans db_name.
    Une seule passe sur la base. Signale les LCI introuvables ou ambiguës.
    """
    wanted = {v: k for k, v in inventories.items()}
    found: dict[str, list] = {k: [] for k in inventories}
    for act in bd.Database(db_name):
        k = (act["name"], act.get("reference product"), act.get("location"))
        if k in wanted:
            found[wanted[k]].append(act)

    resolved = {}
    for label, acts in found.items():
        if not acts:
            warnings.warn(f"[{db_name}] LCI introuvable : {label} -> {inventories[label]}")
            continue
        if len(acts) > 1:
            warnings.warn(f"[{db_name}] {len(acts)} activités pour {label} : la première est utilisée "
                          f"(codes {[a['code'] for a in acts]})")
        resolved[label] = acts[0]
    return resolved


# ======================================================
# Calcul
# ======================================================
def _characterization_matrix(lca: bc.LCA, methods: list[tuple]) -> sp.csr_matrix:
    """Empile la diagonale des matrices de caractérisation : (n_méthodes x n_flux biosphère)."""
    rows = []
    for m in methods:
        lca.switch_method(m)
        rows.append(sp.csr_matrix(lca.characterization_matrix.diagonal()))
    return sp.vstack(rows).tocsr()


def lca_scores_for_db(activities: dict, methods: list[tuple], amount: float = 1.0) -> pd.DataFrame:
    """
    Scores de toutes les activités (d'une même base) pour toutes les méthodes.
    Une seule factorisation de la technosphère, une seule lecture de chaque méthode.

    Retourne un DataFrame index = label LCI, colonnes = méthodes (tuples).
    """
    labels = list(activities)
    lca = bc.LCA({activities[labels[0]]: amount}, methods[0])
    lca.lci(factorize=True)
    C = _characterization_matrix(lca, methods)

    scores = np.empty((len(labels), len(methods)))
    for i, label in enumerate(labels):
        lca.redo_lci({activities[label]: amount})
        g = lca.biosphere_matrix @ lca.supply_array  # inventaire agrégé par flux
        scores[i] = C @ g

    return pd.DataFrame(scores, index=labels, columns=methods)


def run_prospective_lca(
    inventories: dict,
    databases: dict,
    indicators: pd.DataFrame | None = None,
    amount: float = 1.0,
    check_totals: bool = True,
    label_parser=parse_lci_label,
) -> pd.DataFrame:
    """
    Calcule tous les indicateurs pour toutes les LCI dans toutes les bases.

    :param inventories: {label: (name, reference product, location)} (core/lci.py)
    :param databases: {(scenario, year): nom de la base}, ex. {("IMAGE_SSP2L", 2025): "premise_db_2025_L - regionalized"}
    :param indicators: sortie de get_damage_indicators() (défaut : IW+ 2.1 Damage régionalisée)
    :param check_totals: vérifie que Total HH/EQ = somme des indicateurs (à 0.1 % près)
    :param label_parser: label -> dict de métadonnées (doit contenir la clé "LCI").
                         Par défaut parse_lci_label, qui attend des labels "Metal|stage|geo".
                         Pour d'autres labels (ex. INVENTORIES_CU_CATHODE), passer sa propre fonction.
    :return: DataFrame wide : Scenario | Year | <métadonnées du parser> | Total HH | Total EQ | indicateurs
    """
    indicators = get_damage_indicators() if indicators is None else indicators
    methods = list(indicators["Method"])
    col_names = dict(zip(indicators["Method"], indicators["Column"]))

    frames = []
    for (scenario, year), db_name in databases.items():
        print(f"{scenario} {year} : {db_name}")
        acts = resolve_inventories(inventories, db_name)
        df = lca_scores_for_db(acts, methods, amount=amount).rename(columns=col_names)
        meta = pd.DataFrame([label_parser(lbl) for lbl in df.index], index=df.index)
        meta.insert(0, "Year", year)
        meta.insert(0, "Scenario", scenario)
        frames.append(pd.concat([meta, df], axis=1))

    meta_cols = [c for c in frames[0].columns if c not in set(indicators["Column"])]
    results = pd.concat(frames, ignore_index=True)[meta_cols + list(indicators["Column"])]

    if check_totals:
        for area, grp in indicators.groupby("Area"):
            total_col = grp.loc[grp["Is total"], "Column"].iloc[0]
            parts = grp.loc[~grp["Is total"], "Column"]
            gap = (results[parts].sum(axis=1) - results[total_col]).abs() / results[total_col].abs()
            if (gap > 1e-3).any():
                warnings.warn(f"Total {area} != somme des indicateurs pour "
                              f"{results.loc[gap > 1e-3, 'LCI'].unique().tolist()}")
    return results


# ======================================================
# Parts des indicateurs
# ======================================================
def to_long_with_shares(results: pd.DataFrame, indicators: pd.DataFrame) -> pd.DataFrame:
    """
    Wide -> long, une ligne par (ligne de résultats, indicateur), avec la part de l'indicateur
    dans le total de son domaine.

    Fonctionne sur les résultats par LCI comme sur les résultats agrégés (core/supply_chains.py) :
    toutes les colonnes qui ne sont pas des indicateurs sont gardées comme identifiants.

    Colonnes : <identifiants> | Area | Indicator | Unit | Value | Total | Share
    (Share = Value / Total du domaine ; peut être négative si l'indicateur est négatif)
    """
    sub = indicators[~indicators["Is total"]]
    totals = indicators[indicators["Is total"]].set_index("Area")["Column"]
    id_cols = [c for c in results.columns if c not in set(indicators["Column"])]

    long = results.melt(
        id_vars=id_cols, value_vars=list(sub["Column"]),
        var_name="Indicator", value_name="Value",
    ).merge(sub[["Column", "Area", "Unit"]].rename(columns={"Column": "Indicator"}), on="Indicator")

    tot = results[id_cols].copy()
    for area, col in totals.items():
        tot[area] = results[col]
    tot = tot.melt(id_vars=id_cols, var_name="Area", value_name="Total")

    long = long.merge(tot, on=id_cols + ["Area"])
    long["Share"] = long["Value"] / long["Total"]
    return long[id_cols + LONG_COLS]


def group_minor_indicators(
    long: pd.DataFrame,
    threshold: float = 0.05,
    other_label: str | None = None,
    max_groups: int = 8,
) -> pd.DataFrame:
    """
    Regroupe les indicateurs mineurs dans `other_label`, séparément pour HH et EQ.

    Un indicateur est conservé s'il atteint `threshold` (en part absolue) dans au moins une ligne
    du DataFrame fourni : on filtre donc d'abord ce que l'on veut tracer (ex. une année, un minéral)
    pour que la légende soit cohérente entre les barres d'un même graphe.
    Au-delà de `max_groups` indicateurs conservés, les plus petits passent aussi dans "Other".
    """
    other_label = other_label or f"Other (<{threshold:.0%})"
    out = long.copy()
    for area, grp in long.groupby("Area"):
        peak = grp.groupby("Indicator")["Share"].apply(lambda s: s.abs().max()).sort_values(ascending=False)
        keep = peak[peak >= threshold].index[:max_groups]
        mask = (out["Area"] == area) & ~out["Indicator"].isin(keep)
        out.loc[mask, "Indicator"] = other_label

    id_cols = [c for c in long.columns if c not in LONG_COLS]
    return (
        out.groupby(id_cols + ["Area", "Indicator", "Unit"], as_index=False, sort=False, dropna=False)
        .agg(Value=("Value", "sum"), Total=("Total", "first"), Share=("Share", "sum"))
    )
