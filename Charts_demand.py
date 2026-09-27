"""
Génère, à partir de metal_demand_selected.csv :
  1. une page HTML interactive (Chart.js) : demande_metaux_canada_netzero.html
  2. une figure statique publication-ready : demande_metaux_canada_netzero.png / .pdf

Usage :
    pip install pandas matplotlib
    python generate_charts.py chemin/vers/metal_demand_selected.csv
"""

import sys
import json
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

SCENARIO = "Canada Net-zero"
CSV_PATH = sys.argv[1] if len(sys.argv) > 1 else "metal_demand_selected.csv"
OUT_HTML = "demande_metaux_canada_netzero.html"
OUT_PNG = "demande_metaux_canada_netzero.png"
OUT_PDF = "demande_metaux_canada_netzero.pdf"

# ---------------------------------------------------------------------------
# 1. Chargement et agrégation des données
# ---------------------------------------------------------------------------

def load_aggregated_data(csv_path: str, scenario: str) -> dict:
    df = pd.read_csv(csv_path)
    df = df[df["Scenario"] == scenario].copy()

    agg = df.groupby(["Year", "Metal", "Technology"], as_index=False)["Metal_demand_t"].sum()

    years = sorted(agg["Year"].unique().tolist())
    metals = sorted(agg["Metal"].unique().tolist())
    technologies = sorted(agg["Technology"].unique().tolist())

    # tableau croisé : data[metal][technology] = [valeur par année, dans l'ordre de `years`]
    data = {}
    for metal in metals:
        data[metal] = {}
        sub_metal = agg[agg["Metal"] == metal]
        for tech in technologies:
            sub = sub_metal[sub_metal["Technology"] == tech].set_index("Year")["Metal_demand_t"]
            data[metal][tech] = [float(sub.get(y, 0.0)) for y in years]

    return {"years": years, "metals": metals, "technologies": technologies, "data": data}


# ---------------------------------------------------------------------------
# 2. Page HTML interactive (Chart.js, sélecteur de métal + vue empilée/total)
# ---------------------------------------------------------------------------

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Demande en métaux — Canada Net-zero (2025-2040)</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<style>
  :root{
    --bg:#f7f5f2; --panel:#ffffff; --ink:#1f2523; --muted:#6b7370; --border:#e2ddd5;
    --accent:#3d6b5c;
    --c1:#3d6b5c;--c2:#c9762c;--c3:#7a5ea8;--c4:#b0443b;--c5:#3f7cac;--c6:#8a9a5b;
    --c7:#d1a13f;--c8:#5c8ca8;--c9:#a85c7a;--c10:#4f9d69;--c11:#8c6b4f;--c12:#5c5c8c;
    --c13:#c2915f;--c14:#4a8a7f;--c15:#9a6b8c;
  }
  @media (prefers-color-scheme: dark){
    :root:not([data-theme="light"]){
      --bg:#171b19; --panel:#20241f; --ink:#eae7e0; --muted:#9aa39c; --border:#333a34;
    }
  }
  :root[data-theme="dark"]{
    --bg:#171b19; --panel:#20241f; --ink:#eae7e0; --muted:#9aa39c; --border:#333a34;
  }
  *{box-sizing:border-box;}
  html{scroll-padding-top:env(safe-area-inset-top,0px);}
  body{
    margin:0; background:var(--bg); color:var(--ink);
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;
    padding-top:env(safe-area-inset-top,0px); padding-bottom:env(safe-area-inset-bottom,0px);
  }
  .wrap{max-width:920px; margin:0 auto; padding:28px 20px 40px;}
  h1{font-size:1.3rem; margin:0 0 4px; font-weight:650;}
  .sub{color:var(--muted); font-size:0.88rem; margin:0 0 20px;}
  .panel{background:var(--panel); border:1px solid var(--border); border-radius:14px; padding:18px; }
  .controls{display:flex; gap:10px; flex-wrap:wrap; align-items:center; margin-bottom:16px;}
  .controls label{font-size:0.82rem; color:var(--muted); margin-right:6px;}
  select{
    background:var(--bg); color:var(--ink); border:1px solid var(--border); border-radius:8px;
    padding:8px 12px; font-size:0.92rem; font-family:inherit;
  }
  .chart-container{position:relative; height:420px; width:100%; overflow-x:auto;}
  .footer{margin-top:14px; font-size:0.78rem; color:var(--muted); text-align:right;}
</style>
</head>
<body>
<div class="wrap">
  <h1>Demande en métaux par technologie — Scénario Canada Net-zero</h1>
  <p class="sub">2025 – 2040, en tonnes métriques</p>
  <div class="panel">
    <div class="controls">
      <div>
        <label for="metalSelect">Métal</label>
        <select id="metalSelect"></select>
      </div>
      <div>
        <label for="viewSelect">Vue</label>
        <select id="viewSelect">
          <option value="stacked">Barres empilées par techno.</option>
          <option value="total">Total toutes technologies</option>
        </select>
      </div>
    </div>
    <div class="chart-container">
      <canvas id="chart"></canvas>
    </div>
    <div class="footer">Fichier source : metal_demand_selected.csv</div>
  </div>
</div>
<script>
const DATA = __DATA_JSON__;

const palette = ['--c1','--c2','--c3','--c4','--c5','--c6','--c7','--c8','--c9','--c10','--c11','--c12','--c13','--c14','--c15'];
function cssVar(name){ return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); }

const metalSelect = document.getElementById('metalSelect');
const viewSelect = document.getElementById('viewSelect');
DATA.metals.forEach(m=>{
  const o = document.createElement('option'); o.value=m; o.textContent=m;
  metalSelect.appendChild(o);
});

let chart;
function buildChart(){
  const metal = metalSelect.value;
  const view = viewSelect.value;
  const ctx = document.getElementById('chart').getContext('2d');
  if(chart) chart.destroy();

  const gridColor = cssVar('--border') || '#e2ddd5';
  const tickColor = cssVar('--muted') || '#6b7370';

  if(view === 'stacked'){
    const datasets = DATA.technologies
      .map((tech,i)=>({tech, vals: DATA.data[metal][tech], color: cssVar(palette[i % palette.length])}))
      .filter(d => d.vals.some(v => v > 0))
      .map(d => ({
        label: d.tech,
        data: d.vals,
        backgroundColor: d.color,
        borderWidth:0,
        stack:'s'
      }));
    chart = new Chart(ctx, {
      type:'bar',
      data:{ labels: DATA.years, datasets },
      options:{
        responsive:true, maintainAspectRatio:false,
        interaction:{mode:'index', intersect:false},
        plugins:{
          legend:{position:'bottom', labels:{color:tickColor, boxWidth:12, font:{size:11}}},
          tooltip:{callbacks:{label:(c)=> `${c.dataset.label}: ${c.parsed.y.toLocaleString('fr-CA',{maximumFractionDigits:0})} t`}}
        },
        scales:{
          x:{stacked:true, grid:{color:gridColor}, ticks:{color:tickColor}},
          y:{stacked:true, grid:{color:gridColor}, ticks:{color:tickColor,
              callback:(v)=> v.toLocaleString('fr-CA')}, title:{display:true, text:'Demande (t)', color:tickColor}}
        }
      }
    });
  } else {
    const totals = DATA.years.map((_,yi)=> DATA.technologies.reduce((s,tech)=> s + DATA.data[metal][tech][yi], 0));
    chart = new Chart(ctx, {
      type:'line',
      data:{ labels: DATA.years, datasets:[{
        label: metal + ' — total',
        data: totals,
        borderColor: cssVar('--c1'),
        backgroundColor: cssVar('--c1'),
        fill:false, tension:0.25, pointRadius:3
      }]},
      options:{
        responsive:true, maintainAspectRatio:false,
        plugins:{ legend:{display:false},
          tooltip:{callbacks:{label:(c)=> `Total: ${c.parsed.y.toLocaleString('fr-CA',{maximumFractionDigits:0})} t`}} },
        scales:{
          x:{grid:{color:gridColor}, ticks:{color:tickColor}},
          y:{grid:{color:gridColor}, ticks:{color:tickColor, callback:(v)=> v.toLocaleString('fr-CA')},
             title:{display:true, text:'Demande (t)', color:tickColor}}
        }
      }
    });
  }
}

metalSelect.addEventListener('change', buildChart);
viewSelect.addEventListener('change', buildChart);
buildChart();
</script>
</body>
</html>
"""


def write_html(agg: dict, out_path: str) -> None:
    data_json = json.dumps(agg, separators=(",", ":"))
    html = HTML_TEMPLATE.replace("__DATA_JSON__", data_json)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)


# ---------------------------------------------------------------------------
# 3. Figure statique (petits multiples, un panneau par métal) pour publication
# ---------------------------------------------------------------------------

def write_static_figure(agg: dict, out_png: str, out_pdf: str) -> None:
    years = agg["years"]
    metals = agg["metals"]
    techs = agg["technologies"]
    data = agg["data"]

    plt.rcParams.update({
        "font.family": "serif",
        "font.size": 9,
        "axes.titlesize": 10,
        "axes.labelsize": 9,
        "legend.fontsize": 7.5,
        "xtick.labelsize": 7.5,
        "ytick.labelsize": 7.5,
        "axes.edgecolor": "#444444",
        "axes.linewidth": 0.6,
    })

    # ne garder que les technologies actives (non nulles pour au moins un métal)
    active_techs = [t for t in techs if any(any(v > 0 for v in data[m][t]) for m in metals)]

    # palette de 15 couleurs distinctes (aucune répétition visuelle)
    palette = [
        "#4E79A7", "#F28E2B", "#59A14F", "#E15759", "#B07AA1",
        "#EDC948", "#9C755F", "#76B7B2", "#FF9DA7", "#5B5B5B",
        "#1B9E77", "#D95F02", "#7570B3", "#D4A017", "#66A61E",
    ]
    color_map = {t: palette[i % len(palette)] for i, t in enumerate(active_techs)}

    fig, axes = plt.subplots(1, len(metals), figsize=(13.5, 3.8), sharex=True)

    for ax, metal in zip(axes, metals):
        bottom = np.zeros(len(years))
        for t in active_techs:
            vals = np.array(data[metal][t])
            if vals.sum() == 0:
                continue
            ax.bar(years, vals, bottom=bottom, color=color_map[t], width=0.85, linewidth=0)
            bottom += vals
        ax.set_title(metal, fontweight="bold")
        ax.set_xticks(years[::3])
        ax.set_xticklabels(years[::3], rotation=45, ha="right")
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, p: f"{x:,.0f}".replace(",", " ")))
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.margins(x=0.02)

    axes[0].set_ylabel("Demande en métal (tonnes)")

    handles = [plt.Rectangle((0, 0), 1, 1, color=color_map[t]) for t in active_techs]
    fig.legend(handles, active_techs, loc="lower center", ncol=5, frameon=False,
               bbox_to_anchor=(0.5, -0.22))

    fig.suptitle("Demande en métaux par technologie — Scénario Canada Net-zero (2025–2040)",
                 fontsize=11, fontweight="bold", y=1.04)

    fig.tight_layout()
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    fig.savefig(out_pdf, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------

if __name__ == "__main__":
    aggregated = load_aggregated_data(CSV_PATH, SCENARIO)
    write_html(aggregated, OUT_HTML)
    write_static_figure(aggregated, OUT_PNG, OUT_PDF)
    print(f"Générés : {OUT_HTML}, {OUT_PNG}, {OUT_PDF}")
