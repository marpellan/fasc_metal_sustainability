# ======================================================
# Chosen LCIs
# ======================================================
INVENTORIES = {
    # Mining
    ## CA
    "Cu|mining|CA": ("copper mine operation and beneficiation, sulfide ore", "copper concentrate, sulfide ore", 'CA'),
    "Ni|mining|CA": ("nickel mine operation and benefication to nickel concentrate, 16% Ni", "nickel concentrate, 16% Ni", "CA-QC"),
    "Li spodumene|mining|CA": ("[M+C] Spodumene ore mining and concentration", "spodumene concentrate", 'CA'),
    "Co|mining|CA": ("cobalt hydroxide, via hydrometallurigcal ore procesing, economic allocation", "cobalt hydroxide", 'CA'),
    "C|extraction|CA": ("[M] Graphite ore mining", "graphite ore", 'CA'),
    "C|concentration|CA": ("[C] Flotation", "graphite concentrate", 'CA'),


    ## World
    "Cu|mining|World": ("market for copper concentrate, sulfide ore", "copper concentrate, sulfide ore", 'World'),
    "Ni|mining|World": ("market for nickel concentrate, 16% Ni", "nickel concentrate, 16% Ni", 'World'),
    "Ni|extraction|World": ("[M] Nickel (Ni) ore mining (for NiSO4)",	"ni ore",	"GLO"),
    "Ni|concentration|World": ("[C] Ni ore concentration (for NiSO4)",	"ni concentrate",	"GLO"),
    "Li brine|mining|World": ("[M+C] Lithium (Li) brine concentration (Salar de Olaroz)", "li brine", 'AR'),
    "Li spodumene|mining|World": ("[M+C] Spodumene ore mining and concentration", "spodumene concentrate", 'AU'),
    "Co|mining|World": ("market for cobalt hydroxide", "cobalt hydroxide", 'World'),
    "C|extraction|World": ("[M] Graphite ore mining", "graphite ore", 'CN'),
    "C|concentration|World": ("[C] Flotation", "graphite concentrate", 'CN'),

    # Refining or Mining+refining
    ## CA
    "Cu|mining+refining|CA": ("copper production, cathode, solvent extraction and electrowinning process", "copper, cathode", 'CA'),
    "Ni|refining pyro|CA": ("pyrometallurical sulfide ore", "nickel metal", 'CA'),
    "Ni|refining POX|CA": ("POX leaching of 19% Ni concentrate and refining to nickel metal", "nickel equivalent", 'CA-NF'),
    "Li|mining+refining|CA": ("lithium carbonate production, from spodumene", "lithium carbonate", 'CA'),
    "Co|mining+refining|CA": ("cobalt sulfate production, from copper mining, economic allocation", "cobalt sulfate", 'CA'),
    "C|coating|CA": ("[P+R] Coating", "coated spherical graphite", 'CA'),
    "C|purification|CA": ("[P+R] Purification", "purified spherical graphite", 'CA'),
    "C|spheronisation|CA": ("[P+R] Spheronisation", "spherical graphite", 'CA'),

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