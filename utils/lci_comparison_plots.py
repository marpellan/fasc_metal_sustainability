"""
Comparaison d'inventaires (ex. cathodes de Cu) : nuages de points par indicateur.

- plot_lci_scatter_normalized : tous les indicateurs sur un graphe, scores normalisés par indicateur
- plot_lci_scatter_facets     : un sous-graphe par indicateur, valeurs absolues

Code couleur = voie (Pyro / Hydro / Market) ; 2 à 4 LCI peuvent être mises en évidence
(étoile, losange, plus, croix). Entrée : résultats wide filtrés sur UN scénario et UNE année.
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

ROUTE_COLORS = {"Pyro": "#eb6834", "Hydro": "#2a78d6", "Market": "#5f5e5a"}
FALLBACK_COLOR = "#b4b2a9"
HIGHLIGHT_MARKERS = ["*", "D", "P", "X"]
AREA_NAMES = {"HH": "Human health", "EQ": "Ecosystem quality"}
INK, GRID = "#26251e", "#e8e6dc"


# ------------------------------------------------------
# Utilitaires
# ------------------------------------------------------
def _prepare(results_wide, indicators, label_col, include_totals, area=None):
    df = results_wide.set_index(label_col)
    if df.index.duplicated().any():
        raise ValueError("Plusieurs lignes par LCI : filtrer d'abord sur un scénario et une année.")
    ind = indicators if include_totals else indicators[~indicators["Is total"]]
    if area is not None:
        ind = ind[ind["Area"] == area]
    # HH puis EQ, total en tête de chaque domaine
    ind = (ind.assign(_a=ind["Area"].map({"HH": 0, "EQ": 1}).fillna(2))
           .sort_values(["_a", "Is total"], ascending=[True, False], kind="stable"))
    return df, ind


def _routes(df, route_col):
    present = set(df[route_col])
    return [r for r in ROUTE_COLORS if r in present] + sorted(present - set(ROUTE_COLORS))


def _styles(df, route_col, highlight, within_route):
    """
    Style de chaque LCI : couleur (voie), marqueur, taille, position x (décalage fixe d'un graphe à l'autre).
    within_route=True : x = indice de la voie + décalage dans la voie (graphe à facettes).
    """
    highlight = list(highlight or [])
    missing = [h for h in highlight if h not in df.index]
    if missing:
        raise ValueError(f"LCI à mettre en évidence introuvables : {missing}")
    if len(highlight) > len(HIGHLIGHT_MARKERS):
        raise ValueError(f"Au plus {len(HIGHLIGHT_MARKERS)} LCI mises en évidence.")

    routes = _routes(df, route_col)
    order = sorted(df.index, key=lambda l: (routes.index(df.at[l, route_col]), l))
    groups = [[l for l in order if df.at[l, route_col] == r] for r in routes] if within_route else [order]
    spread = 0.28 if within_route else 0.34

    styles = {}
    for g, members in enumerate(groups):
        offs = np.linspace(-spread, spread, len(members)) if len(members) > 1 else [0.0]
        for lbl, off in zip(members, offs):
            route = df.at[lbl, route_col]
            hl = lbl in highlight
            marker = HIGHLIGHT_MARKERS[highlight.index(lbl)] if hl else "o"
            styles[lbl] = dict(
                route=route, highlighted=hl, marker=marker,
                x=(g if within_route else 0) + off,
                color=ROUTE_COLORS.get(route, FALLBACK_COLOR),
                size=(200 if marker == "*" else 80) if hl else 42,
            )
    return styles, highlight, routes


def _scatter(ax, x0, values, styles):
    """values : Series index = LCI. Les LCI mises en évidence sont tracées par-dessus les autres."""
    for hl in (False, True):
        for lbl, v in values.items():
            s = styles[lbl]
            if s["highlighted"] != hl or pd.isna(v):
                continue
            ax.scatter(x0 + s["x"], v, s=s["size"], marker=s["marker"], color=s["color"],
                       edgecolor=INK if hl else "white", linewidth=0.9 if hl else 0.8,
                       zorder=4 if hl else 3)


def _legend_handles(styles, highlight, routes):
    handles = [Line2D([], [], marker="o", ls="", color=ROUTE_COLORS.get(r, FALLBACK_COLOR),
                      markeredgecolor="white", markersize=8, label=r) for r in routes]
    for lbl in highlight:
        s = styles[lbl]
        handles.append(Line2D([], [], marker=s["marker"], ls="", color=s["color"], markeredgecolor=INK,
                              markersize=14 if s["marker"] == "*" else 8, label=lbl))
    return handles


def _set_yscale(ax, values, log):
    v = np.asarray(values, dtype=float)
    v = v[~np.isnan(v)]
    if not log or v.size == 0:
        return
    if (v <= 0).any():
        nz = np.abs(v[v != 0])
        ax.set_yscale("symlog", linthresh=nz.min() if nz.size else 1.0)
    else:
        ax.set_yscale("log")


def _short(col):
    return col.replace(", human health", "").replace(", ecosystem quality", "")


def _clean_axes(ax):
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


# ------------------------------------------------------
# Graphes
# ------------------------------------------------------
def plot_lci_scatter_normalized(
    results_wide,
    indicators,
    highlight=(),
    area=None,
    label_col="LCI",
    route_col="Route",
    normalize="median",
    log=True,
    include_totals=True,
    title=None,
    figsize=(14, 6),
    savepath=None,
):
    """
    Tous les indicateurs sur un même graphe, scores normalisés indicateur par indicateur.

    area      : "HH", "EQ" ou None (les deux domaines sur le même graphe).
    normalize : "median" (médiane des LCI = 1), "max" (max des LCI = 1),
                ou un label de LCI de référence (cette LCI = 1).
    log       : axe y logarithmique (symlog s'il y a des valeurs <= 0).
    """
    df, ind = _prepare(results_wide, indicators, label_col, include_totals, area)
    cols = list(ind["Column"])
    vals = df[cols].astype(float)

    if normalize == "median":
        ref, ref_name = vals.median(), "median of inventories"
    elif normalize == "max":
        ref, ref_name = vals.abs().max(), "max of inventories"
    elif normalize in vals.index:
        ref, ref_name = vals.loc[normalize], normalize
    else:
        raise ValueError(f"normalize inconnu : {normalize!r}")
    norm = vals / ref.replace(0, np.nan)

    styles, highlight, routes = _styles(df, route_col, highlight, within_route=False)
    fig, ax = plt.subplots(figsize=figsize)

    # En log, les valeurs <= 0 (crédits) sont posées sous les autres avec un triangle ▼
    nonpos = log and (norm.to_numpy() <= 0).any()
    floor = None
    if nonpos:
        pos = norm.to_numpy()[norm.to_numpy() > 0]
        floor = pos.min() / 4
        for i, c in enumerate(cols):
            for lbl, v in norm[c][norm[c] <= 0].items():
                s = styles[lbl]
                ax.scatter(i + s["x"], floor, marker="v", s=55, color=s["color"],
                           edgecolor=INK, linewidth=0.8, zorder=4)
        norm = norm.where(norm > 0)

    for i, c in enumerate(cols):
        _scatter(ax, i, norm[c], styles)

    # séparateur et en-têtes HH | EQ
    areas = list(ind["Area"])
    for i in range(1, len(cols)):
        if areas[i] != areas[i - 1]:
            ax.axvline(i - 0.5, color="#c3c2b7", linewidth=0.8)
    for area in dict.fromkeys(areas):
        idx = [i for i, a in enumerate(areas) if a == area]
        ax.text(np.mean(idx), 1.01, AREA_NAMES.get(area, area), transform=ax.get_xaxis_transform(),
                ha="center", va="bottom", fontsize=10, color="#5f5e5a")

    ax.axhline(1, color="#5f5e5a", linewidth=0.8, linestyle="--", zorder=1)
    _set_yscale(ax, norm.to_numpy().ravel(), log)
    if floor is not None:
        ax.axhline(floor * 2, color="#c3c2b7", linewidth=0.8, linestyle=":")
        ax.text(1.005, floor, "≤ 0", transform=ax.get_yaxis_transform(), ha="left", va="center",
                fontsize=9, color="#5f5e5a")
        ax.set_ylim(bottom=floor / 1.8)
    ax.set_xticks(range(len(cols)), [_short(c) for c in cols], rotation=50, ha="right", fontsize=9)
    for tick, is_tot in zip(ax.get_xticklabels(), ind["Is total"]):
        tick.set_fontweight("bold" if is_tot else "normal")
    ax.set_xlim(-0.6, len(cols) - 0.4)
    ax.set_ylabel(f"Score / {ref_name}")
    _clean_axes(ax)
    if title:
        ax.set_title(title, loc="left", pad=24)
    ax.legend(handles=_legend_handles(styles, highlight, routes),
              loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False, fontsize=9)
    fig.tight_layout()
    if savepath:
        fig.savefig(savepath, dpi=300, bbox_inches="tight")
    return fig, ax


def plot_lci_scatter_facets(
    results_wide,
    indicators,
    highlight=(),
    area=None,
    label_col="LCI",
    route_col="Route",
    log=False,
    include_totals=True,
    ncols=4,
    title=None,
    panel_size=(3.4, 2.8),
    savepath=None,
):
    """
    Un sous-graphe par indicateur (valeurs absolues dans l'unité de l'indicateur, échelle y propre).
    Axe x : voie (Pyro / Hydro / Market), un point par LCI.
    """
    df, ind = _prepare(results_wide, indicators, label_col, include_totals, area)
    styles, highlight, routes = _styles(df, route_col, highlight, within_route=True)

    n = len(ind)
    nrows = int(np.ceil(n / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(panel_size[0] * ncols, panel_size[1] * nrows),
                             squeeze=False)
    for ax, (_, row) in zip(axes.flat, ind.iterrows()):
        v = df[row["Column"]].astype(float)
        _scatter(ax, 0, v, styles)
        _set_yscale(ax, v, log)
        if not log:
            ax.ticklabel_format(axis="y", style="sci", scilimits=(-2, 3))
        name = _short(row["Column"])
        ax.set_title(name if len(name) <= 40 else name[:39] + "…", fontsize=9.5, loc="left",
                     fontweight="bold" if row["Is total"] else "normal")
        ax.set_ylabel(row["Unit"], fontsize=8, color="#5f5e5a")
        ax.set_xticks(range(len(routes)), routes, fontsize=8.5)
        ax.set_xlim(-0.6, len(routes) - 0.4)
        ax.tick_params(axis="y", labelsize=8)
        _clean_axes(ax)
    for ax in axes.flat[n:]:
        ax.set_visible(False)

    fig.legend(handles=_legend_handles(styles, highlight, routes), loc="lower center",
               ncol=min(len(routes) + len(highlight), 4), frameon=False, fontsize=9)
    if title:
        fig.suptitle(title, x=0.01, ha="left", fontsize=12)
    fig.tight_layout(rect=(0, 0.05, 1, 0.97 if title else 1))
    if savepath:
        fig.savefig(savepath, dpi=300, bbox_inches="tight")
    return fig, axes


# ======================================================
# Versions interactives (plotly -> HTML)
# Survol : nom de l'inventaire, voie, source, valeur brute ; clic sur la légende : masquer/afficher.
# ======================================================
PLOTLY_SYMBOLS = {"o": "circle", "*": "star", "D": "diamond", "P": "cross", "X": "x"}
PLOTLY_FONT = dict(family="Arial, sans-serif", size=12, color=INK)


def _plotly_marker(s):
    hl = s["highlighted"]
    size = (19 if s["marker"] == "*" else 13) if hl else 10
    return dict(color=s["color"], size=size, line=dict(color=INK if hl else "white", width=1.2 if hl else 1))


def _hover(lbl, row, route_col):
    src = row.get("Source", "")
    geo = row.get("Geography", "")
    return (f"<b>{lbl}</b><br>{route_col}: {row[route_col]}"
            + (f" · {geo}" if geo else "") + (f"<br>Source: {src}" if src else ""))


def _plotly_layout(fig, title, height, **kw):
    fig.update_layout(
        template="simple_white", font=PLOTLY_FONT, height=height,
        title=dict(text=title, x=0.01, xanchor="left") if title else None,
        hovermode="closest", hoverlabel=dict(bgcolor="white", font_size=12),
        legend=dict(groupclick="toggleitem", itemclick="toggle", itemdoubleclick="toggleothers",
                    font=dict(size=11), tracegroupgap=8),
        margin=dict(l=70, r=20, t=70 if title else 30, b=40), **kw,
    )


def _save_html(fig, savepath, include_plotlyjs):
    if savepath:
        fig.write_html(savepath, include_plotlyjs=include_plotlyjs, config={"displaylogo": False})
    return fig


def plotly_lci_scatter_normalized(
    results_wide,
    indicators,
    area,
    highlight=(),
    label_col="LCI",
    route_col="Route",
    normalize="median",
    log=True,
    include_totals=True,
    title=None,
    height=620,
    savepath=None,
    include_plotlyjs="cdn",
):
    """
    Version interactive de plot_lci_scatter_normalized, pour UN domaine (area = "HH" ou "EQ").
    Légende : une entrée par inventaire, regroupées par voie (clic = masquer, double-clic = isoler).
    include_plotlyjs : "cdn" (fichier léger, internet requis) ou True (fichier autonome ~4 Mo).
    """
    import plotly.graph_objects as go

    df, ind = _prepare(results_wide, indicators, label_col, include_totals, area)
    cols, units, totals = list(ind["Column"]), list(ind["Unit"]), list(ind["Is total"])
    vals = df[cols].astype(float)
    if normalize == "median":
        ref, ref_name = vals.median(), "median of inventories"
    elif normalize == "max":
        ref, ref_name = vals.abs().max(), "max of inventories"
    elif normalize in vals.index:
        ref, ref_name = vals.loc[normalize], normalize
    else:
        raise ValueError(f"normalize inconnu : {normalize!r}")
    norm = vals / ref.replace(0, np.nan)

    arr = norm.to_numpy()
    pos = arr[arr > 0]
    floor = pos.min() / 4 if (log and (arr <= 0).any()) else None

    styles, highlight, routes = _styles(df, route_col, highlight, within_route=False)
    legend_order = sorted(styles, key=lambda l: styles[l]["x"])
    fig = go.Figure()
    # inventaires mis en évidence tracés en dernier (au-dessus) ; legendrank fixe l'ordre de la légende
    for lbl in sorted(legend_order, key=lambda l: styles[l]["highlighted"]):
        s, row = styles[lbl], df.loc[lbl]
        head = _hover(lbl, row, route_col)
        xs, ys, sym, txt = [], [], [], []
        for i, c in enumerate(cols):
            r = norm.at[lbl, c]
            if pd.isna(r):
                continue
            neg = floor is not None and r <= 0
            xs.append(i + s["x"])
            ys.append(floor if neg else r)
            sym.append("triangle-down" if neg else PLOTLY_SYMBOLS[s["marker"]])
            txt.append(f"{head}<br><br><b>{_short(c)}</b><br>{vals.at[lbl, c]:.3e} {units[i]}"
                       f"<br>× {r:.3g} the {ref_name}")
        fig.add_trace(go.Scatter(
            x=xs, y=ys, mode="markers", name=lbl, text=txt, hovertemplate="%{text}<extra></extra>",
            marker=dict(symbol=sym, **_plotly_marker(s)),
            legendgroup=s["route"], legendgrouptitle_text=s["route"],
            legendrank=legend_order.index(lbl) + 1,
        ))

    fig.add_hline(y=1, line=dict(color="#5f5e5a", width=1, dash="dash"))
    ymax = np.nanmax(arr)
    ymin = floor / 1.8 if floor is not None else pos.min() / 1.8
    if floor is not None:
        fig.add_hline(y=floor * 2, line=dict(color="#c3c2b7", width=1, dash="dot"))
        fig.add_annotation(x=1, xref="paper", xanchor="left", y=np.log10(floor), text=" ≤ 0",
                           showarrow=False, font=dict(color="#5f5e5a"))
    ticktext = [f"<b>{_short(c)}</b>" if t else _short(c) for c, t in zip(cols, totals)]
    _plotly_layout(
        fig, title, height,
        xaxis=dict(tickvals=list(range(len(cols))), ticktext=ticktext, tickangle=-40,
                   range=[-0.6, len(cols) - 0.4], showgrid=False),
        yaxis=dict(type="log" if log else "linear", title=f"Score / {ref_name}",
                   range=[np.log10(ymin), np.log10(ymax * 1.8)] if log else None,
                   showgrid=True, gridcolor=GRID),
    )
    return _save_html(fig, savepath, include_plotlyjs)


def plotly_lci_scatter_facets(
    results_wide,
    indicators,
    area,
    highlight=(),
    label_col="LCI",
    route_col="Route",
    log=False,
    include_totals=True,
    ncols=3,
    title=None,
    panel_height=270,
    savepath=None,
    include_plotlyjs="cdn",
):
    """
    Version interactive de plot_lci_scatter_facets, pour UN domaine (area = "HH" ou "EQ").
    Un clic sur un inventaire de la légende le masque dans tous les sous-graphes.
    """
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    df, ind = _prepare(results_wide, indicators, label_col, include_totals, area)
    styles, highlight, routes = _styles(df, route_col, highlight, within_route=True)
    legend_order = sorted(styles, key=lambda l: styles[l]["x"])

    n = len(ind)
    nrows = int(np.ceil(n / ncols))
    names = [f"<b>{_short(c)}</b>" if t else _short(c) for c, t in zip(ind["Column"], ind["Is total"])]
    fig = make_subplots(rows=nrows, cols=ncols, subplot_titles=names,
                        horizontal_spacing=0.08, vertical_spacing=min(0.45 / nrows, 0.12))

    for k, (_, ind_row) in enumerate(ind.iterrows()):
        r, c = k // ncols + 1, k % ncols + 1
        col, unit = ind_row["Column"], ind_row["Unit"]
        for lbl in sorted(legend_order, key=lambda l: styles[l]["highlighted"]):
            s, row = styles[lbl], df.loc[lbl]
            v = float(row[col])
            if pd.isna(v):
                continue
            fig.add_trace(go.Scatter(
                x=[s["x"]], y=[v], mode="markers", name=f"{s['route']} | {lbl}",
                text=[f"{_hover(lbl, row, route_col)}<br><br><b>{_short(col)}</b><br>{v:.3e} {unit}"],
                hovertemplate="%{text}<extra></extra>",
                marker=dict(symbol=PLOTLY_SYMBOLS[s["marker"]], **_plotly_marker(s)),
                legendgroup=lbl, showlegend=(k == 0),
                legendrank=legend_order.index(lbl) + 1,
            ), row=r, col=c)
        fig.update_xaxes(tickvals=list(range(len(routes))), ticktext=routes,
                         range=[-0.6, len(routes) - 0.4], row=r, col=c)
        fig.update_yaxes(title=dict(text=unit, font=dict(size=10, color="#5f5e5a")),
                         type="log" if log else "linear", exponentformat="e",
                         showgrid=True, gridcolor=GRID, row=r, col=c)
    fig.update_annotations(font_size=12)
    _plotly_layout(fig, title, panel_height * nrows + 120)
    fig.update_layout(legend=dict(groupclick="togglegroup"))
    return _save_html(fig, savepath, include_plotlyjs)


def plotly_indicator_shares(
    long_grouped,
    area,
    label_col="LCI",
    order=None,
    title=None,
    savepath=None,
    include_plotlyjs="cdn",
):
    """
    Version interactive de utils.visualisations.plot_indicator_shares (barres empilées à 100 %).
    Survol : indicateur, part (%) et valeur absolue.
    """
    import plotly.graph_objects as go
    from utils.visualisations import INDICATOR_PALETTE, OTHER_COLOR

    d = long_grouped[long_grouped["Area"] == area]
    piv = d.pivot_table(index=label_col, columns="Indicator", values="Share", aggfunc="sum", fill_value=0.0)
    val = d.pivot_table(index=label_col, columns="Indicator", values="Value", aggfunc="sum", fill_value=0.0)
    units = d.groupby("Indicator")["Unit"].first()
    others = [c for c in piv.columns if c.startswith("Other")]
    main = piv.drop(columns=others).abs().max().sort_values(ascending=False).index.tolist()
    colors = {c: INDICATOR_PALETTE[i] for i, c in enumerate(main)}
    colors.update({c: OTHER_COLOR for c in others})
    rows = [r for r in (list(order) if order is not None else sorted(piv.index)) if r in piv.index]

    fig = go.Figure()
    for ind_name in main + others:
        fig.add_trace(go.Bar(
            y=rows, x=piv.loc[rows, ind_name] * 100, orientation="h", name=ind_name,
            marker=dict(color=colors[ind_name], line=dict(color="white", width=1)),
            customdata=val.loc[rows, ind_name],
            hovertemplate=f"<b>%{{y}}</b><br>{ind_name}<br>%{{x:.1f}} % of total {area}"
                          f"<br>%{{customdata:.3e}} {units.get(ind_name, '')}<extra></extra>",
        ))
    _plotly_layout(
        fig, title, 30 * len(rows) + 170, barmode="relative",
        xaxis=dict(title=f"Share of total {area} (%)", showgrid=True, gridcolor=GRID),
        yaxis=dict(categoryorder="array", categoryarray=rows, autorange="reversed"),
    )
    fig.update_layout(margin=dict(l=20))
    return _save_html(fig, savepath, include_plotlyjs)
