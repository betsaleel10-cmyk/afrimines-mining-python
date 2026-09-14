"""
Génération d'un jeu de données synthétique pour le secteur MINIER en Afrique
(RDC, Côte d'Ivoire, Cameroun, Sénégal, Togo, Bénin, Gabon, Congo).

Reproduit volontairement des anomalies de qualité de données (prix négatifs,
tonnages nuls, expéditions dupliquées, incohérences de libellés) afin de
servir de support à un exercice de data cleaning / data analysis portfolio.
"""

import numpy as np
import pandas as pd

rng = np.random.default_rng(42)

N_UNIQUE = 10000
N_DUP = 100  # nombre d'expéditions dupliquées -> total 10100 lignes, comme l'original

# ---------------------------------------------------------------------------
# 1. Sites miniers (remplace "ville") — mêmes effectifs que l'original pour
#    conserver la même "forme" de dataset, avec un doublon orthographique
#    volontaire (Kolwezi / Kolwezy) comme anomalie de saisie.
# ---------------------------------------------------------------------------
site_counts = {
    "Kolwezi": 2349,      # RDC - ceinture cuprocobaltifère du Katanga
    "Kolwezy": 605,       # RDC - même site, faute de frappe récurrente (anomalie volontaire)
    "Tongon": 1886,       # Côte d'Ivoire - mine d'or
    "Mbalam": 1449,       # Cameroun - fer / bauxite
    "Taïba": 1434,        # Sénégal - phosphates
    "Kpémé": 735,         # Togo - phosphates (port d'exportation)
    "Onigbolo": 677,      # Bénin - calcaire (cimenterie)
    "Moanda": 493,        # Gabon - manganèse
    "Zanaga": 472,        # Congo-Brazzaville - fer
}
assert sum(site_counts.values()) == N_UNIQUE + N_DUP

sites = []
for site, n in site_counts.items():
    sites += [site] * n
sites = np.array(sites)
rng.shuffle(sites)
sites_unique = sites[:N_UNIQUE]  # on tire les 10000 lignes "de base" depuis ce pool mélangé

# ---------------------------------------------------------------------------
# 2. Minerai produit par site (type_minerai), avec une anomalie de casse
#    volontaire sur le manganèse (Manganèse / manganese) comme dans l'original
#    (Électronique / electronique).
# ---------------------------------------------------------------------------
def minerai_pour_site(site):
    if site in ("Kolwezi", "Kolwezy"):
        return rng.choice(["Cuivre", "Cobalt"], p=[0.85, 0.15])
    if site == "Tongon":
        return "Or"
    if site == "Mbalam":
        return rng.choice(["Fer", "Bauxite"], p=[0.90, 0.10])
    if site in ("Taïba", "Kpémé"):
        return "Phosphate"
    if site == "Onigbolo":
        return "Calcaire"
    if site == "Moanda":
        return rng.choice(["Manganèse", "manganese"], p=[0.80, 0.20])
    if site == "Zanaga":
        return "Fer"
    raise ValueError(site)

type_minerai = np.array([minerai_pour_site(s) for s in sites_unique])

# ---------------------------------------------------------------------------
# 3. Plages réalistes par minerai (prix international, teneur, tonnage)
# ---------------------------------------------------------------------------
MINERAI_INFO = {
    "Cuivre":       dict(prix=(7500, 9800),        teneur=(1.5, 4.5),      tonnage=(200, 1500)),
    "Cobalt":       dict(prix=(24000, 34000),      teneur=(0.3, 1.2),      tonnage=(50, 400)),
    "Or":           dict(prix=(55_000_000, 65_000_000), teneur=(0.0005, 0.004), tonnage=(0.0005, 0.02)),
    "Fer":          dict(prix=(90, 140),           teneur=(30, 60),        tonnage=(1000, 8000)),
    "Bauxite":      dict(prix=(45, 75),            teneur=(40, 55),        tonnage=(800, 5000)),
    "Phosphate":    dict(prix=(95, 165),           teneur=(25, 35),        tonnage=(500, 4000)),
    "Manganèse":    dict(prix=(210, 340),          teneur=(30, 45),        tonnage=(300, 2500)),
    "manganese":    dict(prix=(210, 340),          teneur=(30, 45),        tonnage=(300, 2500)),
    "Calcaire":     dict(prix=(15, 35),            teneur=(70, 95),        tonnage=(200, 3000)),
}

prix_tonne_usd = np.array([rng.uniform(*MINERAI_INFO[m]["prix"]) for m in type_minerai])
teneur_minerale_pct = np.array([rng.uniform(*MINERAI_INFO[m]["teneur"]) for m in type_minerai]).round(4)
tonnage_tonnes = np.array([rng.uniform(*MINERAI_INFO[m]["tonnage"]) for m in type_minerai])

# ---------------------------------------------------------------------------
# 4. Mode de transport, corrélé au site (rail/camion/navire/barge fluviale)
# ---------------------------------------------------------------------------
MODE_WEIGHTS = {
    "Kolwezi":  dict(Rail=0.40, Camion=0.35, **{"Barge fluviale": 0.20}, Navire=0.05),
    "Kolwezy":  dict(Rail=0.40, Camion=0.35, **{"Barge fluviale": 0.20}, Navire=0.05),
    "Tongon":   dict(Camion=0.55, Rail=0.30, Navire=0.10, **{"Barge fluviale": 0.05}),
    "Mbalam":   dict(Rail=0.50, Camion=0.35, Navire=0.10, **{"Barge fluviale": 0.05}),
    "Taïba":    dict(Navire=0.55, Rail=0.25, Camion=0.15, **{"Barge fluviale": 0.05}),
    "Kpémé":    dict(Navire=0.60, Camion=0.25, Rail=0.10, **{"Barge fluviale": 0.05}),
    "Onigbolo": dict(Camion=0.60, Rail=0.25, Navire=0.10, **{"Barge fluviale": 0.05}),
    "Moanda":   dict(Rail=0.55, Camion=0.25, Navire=0.15, **{"Barge fluviale": 0.05}),
    "Zanaga":   dict(**{"Barge fluviale": 0.45}, Rail=0.25, Camion=0.20, Navire=0.10),
}
MODES = ["Rail", "Camion", "Navire", "Barge fluviale"]

def tirer_mode(site):
    w = MODE_WEIGHTS[site]
    probs = [w[m] for m in MODES]
    return rng.choice(MODES, p=probs)

mode_transport = np.array([tirer_mode(s) for s in sites_unique])

COUT_TRANSPORT_RANGE = {
    "Rail": (8, 25),
    "Camion": (15, 45),
    "Navire": (5, 20),
    "Barge fluviale": (6, 18),
}
cout_transport_usd_tonne = np.array(
    [rng.uniform(*COUT_TRANSPORT_RANGE[m]) for m in mode_transport]
).round(2)

# ---------------------------------------------------------------------------
# 5. Canal de vente, corrélé au type de minerai
# ---------------------------------------------------------------------------
CANAUX = ["Bourse des métaux", "Contrat long terme", "Trader international", "Vente spot"]

def tirer_canal(minerai):
    if minerai in ("Cuivre", "Cobalt"):
        probs = [0.45, 0.35, 0.15, 0.05]
    elif minerai == "Or":
        probs = [0.05, 0.10, 0.60, 0.25]
    else:
        probs = [0.05, 0.50, 0.20, 0.25]
    return rng.choice(CANAUX, p=probs)

canal_vente = np.array([tirer_canal(m) for m in type_minerai])

# ---------------------------------------------------------------------------
# 6. Autres colonnes (remise, certification, statut, id acheteur, dates, lots)
# ---------------------------------------------------------------------------
remise_negociee = rng.uniform(-0.10, 0.30, N_UNIQUE).round(2)
cout_certification_kusd = rng.uniform(0.5, 20, N_UNIQUE).round(2)

statut_expedition = rng.choice(
    ["Livrée", "retournée", "Annulée"], size=N_UNIQUE, p=[0.899, 0.082, 0.019]
)

# acheteurs (traders / raffineries / cimenteries) réutilisés sur plusieurs expéditions
N_ACHETEURS = 1772
acheteurs_pool = [f"ACH{str(i).zfill(4)}" for i in range(N_ACHETEURS)]
id_acheteur = rng.choice(acheteurs_pool, size=N_UNIQUE)

start = pd.Timestamp("2025-07-01")
end = pd.Timestamp("2025-12-31")
jours = (end - start).days
date_expedition = start + pd.to_timedelta(rng.integers(0, jours + 1, N_UNIQUE), unit="D")

lot_minerai = [
    f"Lot_{m.replace(' ', '_')}_{rng.integers(1, 99)}" for m in type_minerai
]

id_expedition = [f"EXP{100000 + i}" for i in range(N_UNIQUE)]

# ---------------------------------------------------------------------------
# 7. Émissions CO2 (liées au tonnage et au mode de transport) + incidents sécurité
# ---------------------------------------------------------------------------
FACTEUR_CO2 = {"Camion": 0.060, "Rail": 0.025, "Navire": 0.015, "Barge fluviale": 0.012}  # tCO2/tonne
bruit_co2 = rng.uniform(0.85, 1.15, N_UNIQUE)
emission_co2_tonnes = np.array(
    [tonnage_tonnes[i] * FACTEUR_CO2[mode_transport[i]] * bruit_co2[i] for i in range(N_UNIQUE)]
).round(3)

incident_securite = rng.choice(["Non", "Oui"], size=N_UNIQUE, p=[0.96, 0.04])

# ---------------------------------------------------------------------------
# 8. Assemblage du DataFrame "propre" puis injection des anomalies volontaires
# ---------------------------------------------------------------------------
df = pd.DataFrame(
    {
        "id_expedition": id_expedition,
        "date_expedition": date_expedition.strftime("%Y-%m-%d"),
        "id_acheteur": id_acheteur,
        "site_minier": sites_unique,
        "type_minerai": type_minerai,
        "lot_minerai": lot_minerai,
        "teneur_minerale_pct": teneur_minerale_pct,
        "prix_tonne_usd": prix_tonne_usd.round(2),
        "tonnage_tonnes": tonnage_tonnes.round(4),
        "remise_negociee": remise_negociee,
        "cout_transport_usd_tonne": cout_transport_usd_tonne,
        "mode_transport": mode_transport,
        "canal_vente": canal_vente,
        "cout_certification_kusd": cout_certification_kusd,
        "statut_expedition": statut_expedition,
        "emission_co2_tonnes": emission_co2_tonnes,
        "incident_securite": incident_securite,
    }
)

# Anomalie 1 : prix unitaire négatif (erreur de saisie) sur ~6.3% des lignes
idx_prix_neg = rng.choice(N_UNIQUE, size=int(N_UNIQUE * 0.063), replace=False)
df.loc[idx_prix_neg, "prix_tonne_usd"] = -df.loc[idx_prix_neg, "prix_tonne_usd"].abs()

# Anomalie 2 : tonnage nul malgré un statut "Livrée" (erreur de saisie) sur ~6% des lignes
idx_tonnage_zero = rng.choice(N_UNIQUE, size=int(N_UNIQUE * 0.060), replace=False)
df.loc[idx_tonnage_zero, "tonnage_tonnes"] = 0.0

# Anomalie 3 : expéditions dupliquées (100 lignes copiées intégralement)
idx_dup = rng.choice(N_UNIQUE, size=N_DUP, replace=False)
df_dup = df.loc[idx_dup].copy()
df_final = pd.concat([df, df_dup], ignore_index=True)

out_path = "mines_afrique_dataset_senior.csv"
df_final.to_csv(out_path, index=False, encoding="utf-8-sig")

print(f"Fichier généré : {out_path}")
print(f"Lignes : {len(df_final)} | Colonnes : {df_final.shape[1]}")
print(f"Doublons id_expedition : {df_final['id_expedition'].duplicated().sum()}")
print(f"Prix négatifs : {(df_final['prix_tonne_usd'] < 0).sum()}")
print(f"Tonnage = 0 : {(df_final['tonnage_tonnes'] == 0).sum()}")
print(df_final["site_minier"].value_counts())
print(df_final["type_minerai"].value_counts())
