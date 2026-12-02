# ======================================================
# Chosen LCIs
# ======================================================
INVENTORIES = {
    # Mining
    ## CA
    "Cu|mining|CA (EI)": ("copper mine operation and beneficiation, sulfide ore", "copper concentrate, sulfide ore", 'CA'),
    "Cu|mining|CA (SE adapt)": ("[M+C] Copper (Cu) ore mining and concentration (Canada)", "cu concentrate", 'CA'),
    
    "Ni|mining|CA": ("nickel mine operation and benefication to nickel concentrate, 16% Ni", "nickel concentrate, 16% Ni", "CA-QC"),
    "Li spodumene|mining|CA": ("[M+C] Spodumene ore mining and concentration (Candada)", "spodumene concentrate", 'CA'),
    "Co|mining|CA": ("cobalt hydroxide, via hydrometallurigcal ore procesing, economic allocation", "cobalt hydroxide", 'CA'),
    "C|extraction|CA": ("[M] Graphite ore mining (Canada)", "graphite ore", 'CA'),
    "C|concentration|CA": ("[C] Flotation (Canada)", "graphite concentrate", 'CA'),


    ## World
    "Cu|mining|World": ("market for copper concentrate, sulfide ore", "copper concentrate, sulfide ore", 'World'),
    "Ni|mining|World": ("market for nickel concentrate, 16% Ni", "nickel concentrate, 16% Ni", 'World'),
    "Ni|extraction|World": ("[M] Nickel (Ni) ore mining (for NiSO4)",	"ni ore",	"GLO"),
    "Ni|concentration|World": ("[C] Ni ore concentration (for NiSO4)",	"ni concentrate",	"GLO"),
    "Li brine|mining|World": ("[M+C] Lithium (Li) brine concentration (Salar de Olaroz)", "li brine", 'AR'),
    "Li spodumene|mining|World": ("[M+C] Spodumene ore mining and concentration", "spodumene concentrate", 'AU'),
    "Li spodumene|market|World": ("market for spodumene", "spodumene", 'World'),  # intrant de Li|mining+refining|CA (sert à découper amont/aval, cf. core/supply_chains.py)
    "Co|mining|World": ("market for cobalt hydroxide", "cobalt hydroxide", 'World'),
    "C|extraction|World": ("[M] Graphite ore mining", "graphite ore", 'CN'),
    "C|concentration|World": ("[C] Flotation", "graphite concentrate", 'CN'),

    # Refining or Mining+refining
    ## CA
    "Cu|mining+refining|CA": ("copper production, cathode, solvent extraction and electrowinning process", "copper, cathode", 'CA'),
    "Cu|refining|CA": ("[P+R] Cu cathode production - Pyrometallurgy (Canada)", "cu cathode", 'CA'),
    
    "Ni|refining pyro|CA": ("pyrometallurical sulfide ore", "nickel metal", 'CA'),
    "Ni|refining POX|CA": ("POX leaching of 19% Ni concentrate and refining to nickel metal", "nickel equivalent", 'CA-NF'),
    "Li|mining+refining|CA": ("lithium carbonate production, from spodumene", "lithium carbonate", 'CA'),
    "Co|mining+refining|CA": ("cobalt sulfate production, from copper mining, economic allocation", "cobalt sulfate", 'CA'),
    "C|coating|CA": ("[P+R] Coating (Canada)", "coated spherical graphite", 'CA'),
    "C|purification|CA": ("[P+R] Purification (Canada)", "purified spherical graphite", 'CA'),
    "C|spheronisation|CA": ("[P+R] Spheronisation (Canada)", "spherical graphite", 'CA'),

    ## World
    "Cu|mining+refining|World": ("market for copper, cathode", "copper, cathode", 'World'),
    "Ni|mining+refining|World": ("ni ore mining and NiSO4 production worldwide", "niSO4", 'GLO'),
    "Ni|sulfate conversion|World": ("[P] Nickel sulfate (NiSO4) production", "niSO4", 'GLO'),
    "Ni|conversion matte|World": ("[P] Ni matte production (for NiSO4)",	"ni matte",	"GLO"),
    "Li|mining+refining|World": ("lithium (Li) global market", "li commodities", 'GLO'),
    "Co|mining+refining|World": ("market for cobalt sulfate", "cobalt sulfate", 'World'),
    "C|coating|World": ("[P+R] Coating", "coated spherical graphite", 'CN'),
    "C|purification|World": ("[P+R] Purification", "purified spherical graphite", 'CN'),
    "C|spheronisation|World": ("[P+R] Spheronisation", "spherical graphite", 'CN'),
    "C|mining+refining|World": ("graphite (C) global market", "battery-grade graphite", "GLO")

}

INVENTORIES_CU_CATHODE = {

    "Cu cathode Canada premise": ("copper production, cathode, solvent extraction and electrowinning process", "copper, cathode", 'CA'),
    "Cu cathode world market (EI) premise": ("market for copper, cathode", "copper, cathode", 'World'),

    "Cu cathode global market (Lai et al 2026)": ("copper (Cu) global market", "cu cathode", 'GLO'),
    "Cu cathode pyro SE (Sanjuan-Delmás et al 2022)": ("cu ore mining in Sweden/Aitik and Cu production in Sweden/Rönnskärsverken", "cu cathode", 'SE'),
    "Cu cathode pyro US (Fthenakis et al 2009)": ("cu ore mining and Cu production in the US through Pyrometallurgy", "cu cathode", 'US'),
    "Cu cathode pyro CL (Narita et al 2001a)": ("[M+C+P+R] Copper (Cu) cathode production - Pyrometallurgy", "cu cathode", 'CL'),
    "Cu cathode pyro PL (Kulczycka et al 2015)": ("cu production in Poland through Shaft Furnace (Pyrometallurgy)", "cu cathode", 'PL'),
    "Cu cathode pyro CN (Zhang et al 2022)": ("cu ore mining and Cu production in China/Anhui/Jiangxi through Pyrometallurgy", "cu cathode", 'CN'),

    "Cu cathode hydro CD (Dai et al 2018)": ("cu/Co ore mining and Cu production in DRC through Hydrometallurgy", "cu cathode", 'CD'),
    "Cu cathode hydro IR (Shahraki et al., 2023 )": ("cu ore mining and Cu production in Iran/Siasteragi through Hydrometallurgy", "cu cathode", 'IR'),
    "Cu cathode hydro ZM (Yang et al 2022 )": ("cu ore mining and Cu production in Zambia/Muliashi through Heap Leaching (Hydrometallurgy)", "cu cathode", 'ZM'),
    "Cu cathode hydro CL (Mesías, 2018)": ("cu ore mining and Cu production in Chile through Hydrometallurgy", "cu cathode", 'CL')

}

# Métadonnées des LCI de cathode de Cu : label -> (Route, Geography, Source)
# Route : "Pyro", "Hydro" ou "Market" (mix de voies) — sert au code couleur des graphes.
CU_CATHODE_META = {
    "Cu cathode Canada premise": ("Hydro", "CA", "ecoinvent (SX-EW)"),
    "Cu cathode world market (EI) premise": ("Market", "World", "ecoinvent"),
    "Cu cathode global market (Lai et al 2026)": ("Market", "GLO", "Lai et al. 2026"),
    "Cu cathode pyro SE (Sanjuan-Delmás et al 2022)": ("Pyro", "SE", "Sanjuan-Delmás et al. 2022"),
    "Cu cathode pyro US (Fthenakis et al 2009)": ("Pyro", "US", "Fthenakis et al. 2009"),
    "Cu cathode pyro CL (Narita et al 2001a)": ("Pyro", "CL", "Narita et al. 2001a"),
    "Cu cathode pyro PL (Kulczycka et al 2015)": ("Pyro", "PL", "Kulczycka et al. 2015"),
    "Cu cathode pyro CN (Zhang et al 2022)": ("Pyro", "CN", "Zhang et al. 2022"),
    "Cu cathode hydro CD (Dai et al 2018)": ("Hydro", "CD", "Dai et al. 2018"),
    "Cu cathode hydro IR (Shahraki et al., 2023 )": ("Hydro", "IR", "Shahraki et al. 2023"),
    "Cu cathode hydro ZM (Yang et al 2022 )": ("Hydro", "ZM", "Yang et al. 2022"),
    "Cu cathode hydro CL (Mesías, 2018)": ("Hydro", "CL", "Mesías 2018"),
}


def parse_cu_cathode_label(label: str) -> dict:
    """Parser pour run_prospective_lca(..., label_parser=parse_cu_cathode_label)."""
    route, geo, source = CU_CATHODE_META.get(label, ("Unknown", "", ""))
    return {"Mineral": "Copper", "Route": route, "Geography": geo, "Source": source, "LCI": label}