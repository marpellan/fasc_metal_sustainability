"""
Regroupement / découpage des LCI de core/lci.py en étapes (Upstream, Downstream) et en
configurations de chaîne d'approvisionnement (100% CA, Upstream CA - Downstream RoW, ...).

Principe : chaque étape est une COMBINAISON LINÉAIRE de LCI  {label LCI: coefficient}.
  - regrouper  : plusieurs labels avec des coefficients > 0
                 ex. graphite downstream = 1.1413 sphéronisation + 1.01 purification + 1 coating
  - découper   : un coefficient négatif retire une partie d'une LCI cradle-to-gate
                 ex. Ni downstream = 1 "refining pyro" (inclut la mine) - 7.79 "mining"
Comme tous les indicateurs sont linéaires, on combine directement les scores par kg
calculés par run_prospective_lca (aucun nouveau calcul LCA).

Structure de SUPPLY_CHAINS[minéral][géo] :
  "upstream"   : {label: coef}  par kg de PRODUIT INTERMÉDIAIRE (concentré, hydroxyde...)
  "yield"      : kg de produit intermédiaire par kg de produit final (rendement de l'aval)
  et UNE des deux clés suivantes, par kg de PRODUIT FINAL :
  "downstream"     : {label: coef}  étape aval seule (gate-to-gate)
  "cradle_to_gate" : {label: coef}  amont + aval ; l'aval est alors déduit :
                     downstream = cradle_to_gate - yield x upstream (même géo)

Configuration (géo amont, géo aval) :
  Upstream             = yield[aval] x upstream[amont]          (par kg de produit final)
  Upstream+downstream  = yield[aval] x upstream[amont] + downstream[aval]
C'est le rendement de l'affineur (aval) qui fixe la quantité de concentré nécessaire.
"""
from __future__ import annotations

import warnings

import pandas as pd

# ======================================================
# Configurations : nom -> (géo amont, géo aval)
# ======================================================
CONFIGURATIONS = {
    "100% CA": ("CA", "CA"),
    "100% World": ("World", "World"),
    "Upstream CA - Downstream RoW": ("CA", "World"),
    "Upstream RoW - Downstream CA": ("World", "CA"),
}

# ======================================================
# Recettes par minéral et géographie
# ======================================================
SUPPLY_CHAINS = {
    "Cobalt": {
        "CA": {
            "upstream": {"Co|mining|CA": 1},                       # cobalt hydroxide
            "yield": 1.0868,                                       # kg Co(OH)2 / kg CoSO4 (dans l'activité ecoinvent)
            "cradle_to_gate": {"Co|mining+refining|CA": 1},        # cobalt sulfate, inclut la mine CA
        },
        "World": {
            "upstream": {"Co|mining|World": 1},
            "yield": 1.0868,
            "cradle_to_gate": {"Co|mining+refining|World": 1},
        },
    },
    "Copper": {
        "CA": {
            # TODO choix : chaîne Lai cohérente = {"Cu|mining|CA (SE adapt)": 1} avec yield 2.084 (Lai, route Suède adaptée)
            "upstream": {"Cu|mining|CA (EI)": 1},                  # concentré sulfuré
            "yield": 1.19797,                                      # Chartier-Poncelet et al. (2018)
            "downstream": {"Cu|refining|CA": 1},                   # [P+R] pyro Canada (Lai), gate-to-gate
            # alternative : "cradle_to_gate": {"Cu|mining+refining|CA": 1}  (SX-EW ecoinvent, mine intégrée)
        },
        "World": {
            "upstream": {"Cu|mining|World": 1},
            "yield": 1.19797,
            "cradle_to_gate": {"Cu|mining+refining|World": 1},     # market for copper, cathode
        },
    },
    "Graphite": {
        # Chaîne naturelle de Lai et al. : procédés gate-to-gate, coefficients de
        # "Graphite ore mining in China/Heilongjiang and natural graphite production" (par kg de graphite batterie)
        "CA": {
            "upstream": {"C|extraction|CA": 24.298049 / 2.533686, "C|concentration|CA": 1},  # par kg de concentré
            "yield": 2.533686,
            "downstream": {"C|spheronisation|CA": 1.1413, "C|purification|CA": 1.01, "C|coating|CA": 1},
        },
        "World": {
            "upstream": {"C|extraction|World": 24.298049 / 2.533686, "C|concentration|World": 1},
            "yield": 2.533686,
            "downstream": {"C|spheronisation|World": 1.1413, "C|purification|World": 1.01, "C|coating|World": 1},
            # alternative (mix 42 % naturel / 58 % synthétique) : "cradle_to_gate": {"C|mining+refining|World": 1}
        },
    },
    "Lithium": {
        "CA": {
            "upstream": {"Li spodumene|mining|CA": 1},             # concentré de spodumène (Lai, adapté CA)
            "yield": 8.2994,                                       # kg spodumène / kg Li2CO3 (dans l'activité ecoinvent)
            # L'activité ecoinvent consomme le "market for spodumene" mondial : on retire exactement celui-là
            "downstream": {"Li|mining+refining|CA": 1, "Li spodumene|market|World": -8.2994},
        },
        "World": {
            "upstream": {"Li brine|mining|World": 0.51, "Li spodumene|mining|World": 0.49},  # parts de marché Lai
            "yield": 5.719,                                        # TODO : vérifier l'unité du produit "li commodities"
            "cradle_to_gate": {"Li|mining+refining|World": 1},
        },
    },
    "Nickel": {
        "CA": {
            "upstream": {"Ni|mining|CA": 1},                       # concentré 16 % Ni (CA-QC)
            "yield": 7.79,                                         # kg concentré / kg Ni (dans l'activité ecoinvent)
            "cradle_to_gate": {"Ni|refining pyro|CA": 1},          # nickel métal -- alternative : "Ni|refining POX|CA" (yield 4.79)
        },
        "World": {
            # Chaîne NiSO4 de Lai : coefficients de "ni ore mining and NiSO4 production worldwide"
            "upstream": {"Ni|extraction|World": 21.1846 / 7.7035, "Ni|concentration|World": 1},
            "yield": 7.7035,
            "downstream": {"Ni|conversion matte|World": 2.0543, "Ni|sulfate conversion|World": 1},
        },
    },
}


# ======================================================
# Combinaisons linéaires
# ======================================================
def combine(*terms: tuple[float, dict]) -> dict:
    """combine((a, {x: 1}), (b, {x: 2, y: 1})) -> {x: a + 2b, y: b} (termes nuls supprimés)."""
    out: dict[str, float] = {}
    for factor, recipe in terms:
        for label, coef in recipe.items():
            out[label] = out.get(label, 0.0) + factor * coef
    return {k: v for k, v in out.items() if abs(v) > 1e-12}


def downstream_recipe(chain: dict) -> dict:
    """Étape aval gate-to-gate (par kg de produit final), donnée ou déduite du cradle-to-gate."""
    if ("downstream" in chain) == ("cradle_to_gate" in chain):
        raise ValueError("Chaque chaîne doit avoir 'downstream' OU 'cradle_to_gate'.")
    if "downstream" in chain:
        return chain["downstream"]
    return combine((1, chain["cradle_to_gate"]), (-chain["yield"], chain["upstream"]))


def build_recipes(supply_chains: dict = SUPPLY_CHAINS, configurations: dict = CONFIGURATIONS,
                  include_downstream: bool = False) -> pd.DataFrame:
    """
    Une ligne par (Mineral, Stage, Supply-chain configuration) avec sa recette {label LCI: coef}.
    Utile pour vérifier les regroupements avant de les appliquer.
    """
    rows = []
    for mineral, chains in supply_chains.items():
        for config, (up_geo, down_geo) in configurations.items():
            up, down = chains[up_geo], chains[down_geo]
            upstream = combine((down["yield"], up["upstream"]))
            stages = {"Upstream": upstream,
                      "Upstream+downstream": combine((1, upstream), (1, downstream_recipe(down)))}
            if include_downstream:
                stages["Downstream"] = downstream_recipe(down)
            for stage, recipe in stages.items():
                rows.append({"Mineral": mineral, "Stage": stage,
                             "Supply-chain configuration": config, "Recipe": recipe})
    return pd.DataFrame(rows)


def format_recipe(recipe: dict) -> str:
    """{x: 1.0, y: -7.79} -> '1 x | - 7.79 y' (pour garder la traçabilité dans l'export)."""
    return " ".join(f"{'-' if c < 0 else '+'} {abs(c):.4g} [{lbl}]" for lbl, c in recipe.items()).lstrip("+ ")


def aggregate_supply_chains(
    results: pd.DataFrame,
    indicator_cols: list[str],
    supply_chains: dict = SUPPLY_CHAINS,
    configurations: dict = CONFIGURATIONS,
    include_downstream: bool = False,
) -> pd.DataFrame:
    """
    Applique les recettes aux résultats par LCI (sortie de run_prospective_lca, éventuellement
    passée par merge_time_horizons).

    :param indicator_cols: colonnes à combiner (ex. list(INDICATORS["Column"]))
    :return: Scenario | Year | Mineral | Stage | Supply-chain configuration | LCIs | <indicateurs>
             (par kg de produit final)
    """
    # Downstream toujours calculé : sert de contrôle (un aval découpé négatif = recette incohérente)
    recipes = build_recipes(supply_chains, configurations, include_downstream=True)
    needed = {lbl for r in recipes["Recipe"] for lbl in r}

    frames = []
    for (scenario, year), grp in results.groupby(["Scenario", "Year"], sort=False):
        scores = grp.set_index("LCI")[indicator_cols]
        missing = needed - set(scores.index)
        if missing:
            raise KeyError(f"{scenario} {year} : LCI absentes des résultats : {sorted(missing)}")

        # Matrice recettes x LCI, puis un seul produit matriciel
        weights = pd.DataFrame(list(recipes["Recipe"])).fillna(0.0)
        values = weights.to_numpy() @ scores.loc[weights.columns].to_numpy()

        out = recipes[["Mineral", "Stage", "Supply-chain configuration"]].copy()
        out.insert(0, "Year", year)
        out.insert(0, "Scenario", scenario)
        out["LCIs"] = recipes["Recipe"].map(format_recipe)
        frames.append(pd.concat([out, pd.DataFrame(values, columns=indicator_cols)], axis=1))

    out = pd.concat(frames, ignore_index=True)

    totals = [c for c in indicator_cols if c.startswith("Total")]
    down = out[out["Stage"] == "Downstream"]
    neg = down[(down[totals] < 0).any(axis=1)]
    if not neg.empty:
        warnings.warn("Étape aval négative (vérifier yield / LCI soustraite) : "
                      f"{sorted(set(zip(neg['Mineral'], neg['Supply-chain configuration'])))}")
    if not include_downstream:
        out = out[out["Stage"] != "Downstream"]

    return (
        out
        .sort_values(["Scenario", "Mineral", "Stage", "Supply-chain configuration", "Year"], kind="stable")
        .reset_index(drop=True)
    )
