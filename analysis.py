# -*- coding: utf-8 -*-
"""
analysis.py — Module d'analyse partagé pour le projet AfriMines.

Regroupe l'audit, le nettoyage (data cleaning), le feature engineering et le
calcul de tous les indicateurs demandés dans le brief "Python - Analyse Mines".
Ce module est importé à la fois par le notebook (exploration) et par le
dashboard Streamlit (app.py), afin de garantir une seule source de vérité
pour la logique métier.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

RAW_PATH = "mines_afrique_dataset_senior.csv"
CLEAN_PATH = "df_clean.csv"

# Teneur cible (norme métallurgique / contractuelle) utilisée comme référence
# pour mesurer l'écart de qualité de chaque expédition.
TENEUR_REFERENCE = {
    "Cuivre": 3.0,
    "Cobalt": 0.75,
    "Or": 0.0022,
    "Fer": 45.0,
    "Bauxite": 50.0,
    "Phosphate": 30.0,
    "Manganèse": 37.5,
    "Calcaire": 82.5,
}

# Redevance minière moyenne appliquée sur la marge brute pour estimer le
# profit net (hypothèse documentée, à ajuster selon la fiscalité réelle du
# pays d'exploitation — ordre de grandeur observé en Afrique subsaharienne).
TAUX_REDEVANCE_MINIERE = 0.035


# ---------------------------------------------------------------------------
# 1. CHARGEMENT
# ---------------------------------------------------------------------------
def load_raw(path: str = RAW_PATH) -> pd.DataFrame:
    return pd.read_csv(path)


# ---------------------------------------------------------------------------
# 2. AUDIT & COMPRÉHENSION DES DONNÉES
# ---------------------------------------------------------------------------
def audit_report(df: pd.DataFrame) -> dict:
    """Retourne un dictionnaire de constats d'audit, utilisé pour le
    résumé d'audit du notebook et de la note exécutive."""
    report = {}
    report["n_lignes"] = len(df)
    report["n_colonnes"] = df.shape[1]
    report["dtypes"] = df.dtypes.astype(str).to_dict()
    report["valeurs_manquantes"] = df.isna().sum().to_dict()
    report["doublons_id_expedition"] = int(df["id_expedition"].duplicated().sum())
    report["prix_negatifs"] = int((df["prix_tonne_usd"] < 0).sum())
    report["tonnage_nul"] = int((df["tonnage_tonnes"] == 0).sum())
    report["sites_uniques"] = sorted(df["site_minier"].unique().tolist())
    report["minerais_uniques"] = sorted(df["type_minerai"].unique().tolist())
    report["remise_hors_plage"] = int(
        ((df["remise_negociee"] < -0.10) | (df["remise_negociee"] > 0.30)).sum()
    )
    report["statuts_uniques"] = sorted(df["statut_expedition"].unique().tolist())
    return report


# ---------------------------------------------------------------------------
# 3. DATA CLEANING
# ---------------------------------------------------------------------------
SITE_CORRECTIONS = {"Kolwezy": "Kolwezi"}
MINERAI_CORRECTIONS = {"manganese": "Manganèse"}
STATUT_CORRECTIONS = {"retournée": "Retournée", "Annulée": "Annulée", "Livrée": "Livrée"}


def clean_data(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Nettoie le dataset brut et renvoie (df_clean, stats_de_nettoyage)."""
    df = df.copy()
    stats = {}

    # a) Dates
    df["date_expedition"] = pd.to_datetime(df["date_expedition"], errors="coerce")

    # b) Sites miniers mal orthographiés
    df["site_minier"] = df["site_minier"].str.strip()
    n_sites_corriges = df["site_minier"].isin(SITE_CORRECTIONS).sum()
    df["site_minier"] = df["site_minier"].replace(SITE_CORRECTIONS)
    stats["sites_corriges"] = int(n_sites_corriges)

    # c) Casse/accents des minerais
    n_minerais_corriges = df["type_minerai"].isin(MINERAI_CORRECTIONS).sum()
    df["type_minerai"] = df["type_minerai"].replace(MINERAI_CORRECTIONS)
    stats["minerais_corriges"] = int(n_minerais_corriges)

    # d) Statuts d'expédition
    df["statut_expedition"] = df["statut_expedition"].replace(STATUT_CORRECTIONS)

    # e) Prix aberrants / négatifs -> erreur de signe présumée, on redresse en valeur absolue
    n_prix_corriges = (df["prix_tonne_usd"] < 0).sum()
    df["prix_corrige"] = df["prix_tonne_usd"] < 0
    df["prix_tonne_usd"] = df["prix_tonne_usd"].abs()
    stats["prix_corriges"] = int(n_prix_corriges)

    # f) Remises négociées hors plage contractuelle [-10%, +30%] -> écrêtage
    hors_plage = (df["remise_negociee"] < -0.10) | (df["remise_negociee"] > 0.30)
    stats["remises_ecretees"] = int(hors_plage.sum())
    df["remise_negociee"] = df["remise_negociee"].clip(-0.10, 0.30)

    # g) Doublons d'expédition -> on conserve la première occurrence
    n_doublons = df["id_expedition"].duplicated().sum()
    df = df.drop_duplicates(subset="id_expedition", keep="first")
    stats["doublons_supprimes"] = int(n_doublons)

    # h) Tonnage nul -> anomalie de saisie (expédition sans matière = incohérente
    #    avec un statut "Livrée"). On isole ces lignes plutôt que de les supprimer
    #    silencieusement, pour ne pas fausser les totaux tout en gardant la trace
    #    du taux d'erreur opérationnel.
    tonnage_nul = df["tonnage_tonnes"] == 0
    stats["tonnage_nul_exclu"] = int(tonnage_nul.sum())
    df_clean = df.loc[~tonnage_nul].reset_index(drop=True)

    return df_clean, stats


# ---------------------------------------------------------------------------
# 4. FEATURE ENGINEERING
# ---------------------------------------------------------------------------
def add_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["chiffre_affaires"] = (
        df["prix_tonne_usd"] * df["tonnage_tonnes"] * (1 - df["remise_negociee"])
    )
    df["cout_transport_total"] = df["cout_transport_usd_tonne"] * df["tonnage_tonnes"]
    df["cout_certification_usd"] = df["cout_certification_kusd"] * 1000

    df["marge_brute"] = (
        df["chiffre_affaires"] - df["cout_transport_total"] - df["cout_certification_usd"]
    )
    df["profit_net"] = df["marge_brute"] * (1 - TAUX_REDEVANCE_MINIERE)

    df["mois"] = df["date_expedition"].dt.strftime("%Y-%m")

    df["indicateur_rejet_qualite"] = (df["statut_expedition"] == "Retournée").astype(int)

    df["nombre_expeditions_par_acheteur"] = df.groupby("id_acheteur")["id_expedition"].transform(
        "count"
    )
    df["valeur_vie_acheteur"] = df.groupby("id_acheteur")["chiffre_affaires"].transform("sum")

    df["emission_co2_par_tonne"] = df["emission_co2_tonnes"] / df["tonnage_tonnes"]

    df["teneur_reference"] = df["type_minerai"].map(TENEUR_REFERENCE)
    df["ecart_teneur"] = df["teneur_minerale_pct"] - df["teneur_reference"]

    prix_ref_mensuel = (
        df.groupby(["mois", "type_minerai"])["prix_tonne_usd"].transform("mean")
    )
    df["prix_reference_marche"] = prix_ref_mensuel
    df["ecart_prix_marche"] = df["prix_tonne_usd"] - df["prix_reference_marche"]

    valeur_site = df.groupby("site_minier")["profit_net"].transform("sum")
    df["valeur_ajoutee_par_site"] = valeur_site

    return df


def build_clean_dataset(raw_path: str = RAW_PATH) -> tuple[pd.DataFrame, dict, dict]:
    """Pipeline complet : chargement -> audit -> nettoyage -> feature engineering."""
    df_raw = load_raw(raw_path)
    audit = audit_report(df_raw)
    df_clean, clean_stats = clean_data(df_raw)
    df_feat = add_features(df_clean)
    return df_feat, audit, clean_stats


# ---------------------------------------------------------------------------
# 5. ANALYSES (4.1 à 4.9 du brief)
# ---------------------------------------------------------------------------
def perf_globale(df: pd.DataFrame) -> dict:
    return {
        "ca_total": df["chiffre_affaires"].sum(),
        "profit_net_total": df["profit_net"].sum(),
        "tonnage_moyen": df["tonnage_tonnes"].mean(),
        "taux_annulation": (df["statut_expedition"] == "Annulée").mean(),
        "taux_rejet_qualite": df["indicateur_rejet_qualite"].mean(),
        "cout_transport_moyen_tonne": df["cout_transport_usd_tonne"].mean(),
    }


def analyse_par_minerai(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("type_minerai").agg(
        ca=("chiffre_affaires", "sum"),
        marge=("marge_brute", "sum"),
        taux_rejet=("indicateur_rejet_qualite", "mean"),
        teneur_moyenne=("teneur_minerale_pct", "mean"),
        prix_moyen=("prix_tonne_usd", "mean"),
        n_expeditions=("id_expedition", "count"),
    ).sort_values("ca", ascending=False)
    return g


def evolution_mensuelle_minerai(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby(["mois", "type_minerai"])["chiffre_affaires"].sum().unstack(fill_value=0)


def correlation_teneur_prix_rejet(df: pd.DataFrame) -> pd.DataFrame:
    lignes = {}
    for minerai, x in df.groupby("type_minerai"):
        lignes[minerai] = {
            "corr_teneur_prix": x["teneur_minerale_pct"].corr(x["prix_tonne_usd"]),
            "taux_rejet": x["indicateur_rejet_qualite"].mean(),
            "ecart_teneur_moyen": x["ecart_teneur"].mean(),
        }
    return pd.DataFrame(lignes).T


def analyse_par_site(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("site_minier").agg(
        ca=("chiffre_affaires", "sum"),
        profit=("profit_net", "sum"),
        taux_annulation=("statut_expedition", lambda s: (s == "Annulée").mean()),
        taux_rejet=("indicateur_rejet_qualite", "mean"),
        cout_transport_moyen=("cout_transport_usd_tonne", "mean"),
        mode_dominant=("mode_transport", lambda s: s.mode().iat[0]),
    ).sort_values("ca", ascending=False)
    return g


def analyse_commerciale(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("canal_vente").agg(
        ca=("chiffre_affaires", "sum"),
        cout_certification=("cout_certification_usd", "sum"),
        n_acheteurs=("id_acheteur", "nunique"),
    )
    g["roi"] = (g["ca"] - g["cout_certification"]) / g["cout_certification"]
    g["taux_fidelisation"] = df.groupby("canal_vente")["id_acheteur"].apply(
        lambda s: (s.value_counts() > 1).mean()
    )
    return g.sort_values("ca", ascending=False)


def analyse_acheteurs(df: pd.DataFrame) -> dict:
    par_acheteur = df.groupby("id_acheteur")["chiffre_affaires"].sum().sort_values(ascending=False)
    n_acheteurs = par_acheteur.shape[0]
    recurrents = df.groupby("id_acheteur")["id_expedition"].count()
    pct_recurrents = (recurrents > 1).mean()

    cum = par_acheteur.cumsum() / par_acheteur.sum()
    part_20pct_acheteurs = cum.iloc[max(1, int(0.2 * n_acheteurs))]

    return {
        "n_acheteurs": n_acheteurs,
        "pct_recurrents": pct_recurrents,
        "part_ca_top20pct_acheteurs": part_20pct_acheteurs,
        "top10": par_acheteur.head(10),
    }


def analyse_qualite_extractive(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby("site_minier").agg(
        teneur_moyenne=("teneur_minerale_pct", "mean"),
        ecart_teneur_moyen=("ecart_teneur", "mean"),
        taux_non_conformite=("indicateur_rejet_qualite", "mean"),
    ).sort_values("taux_non_conformite", ascending=False)


def analyse_logistique(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby("mode_transport").agg(
        cout_moyen_tonne=("cout_transport_usd_tonne", "mean"),
        tonnage_total=("tonnage_tonnes", "sum"),
        marge_moyenne=("marge_brute", "mean"),
    ).sort_values("cout_moyen_tonne")


def analyse_esg_hse(df: pd.DataFrame) -> dict:
    par_site = df.groupby("site_minier").agg(
        emission_totale=("emission_co2_tonnes", "sum"),
        emission_par_tonne=("emission_co2_par_tonne", "mean"),
        taux_incident=("incident_securite", lambda s: (s == "Oui").mean()),
    ).sort_values("emission_par_tonne", ascending=False)

    par_mode = df.groupby("mode_transport").agg(
        emission_par_tonne=("emission_co2_par_tonne", "mean"),
        taux_incident=("incident_securite", lambda s: (s == "Oui").mean()),
    ).sort_values("taux_incident", ascending=False)

    return {"par_site": par_site, "par_mode": par_mode}


def analyse_risque_prix(df: pd.DataFrame) -> dict:
    volat = df.groupby("type_minerai")["prix_tonne_usd"].agg(["mean", "std"])
    volat["coefficient_variation"] = volat["std"] / volat["mean"]

    part_canal = df.groupby("canal_vente")["chiffre_affaires"].sum()
    part_canal_pct = part_canal / part_canal.sum()

    profit_actuel = df["profit_net"].sum()
    impacts_choc = {}
    for choc in (0.10, 0.20, 0.30):
        ca_choc = df["prix_tonne_usd"] * (1 - choc) * df["tonnage_tonnes"] * (1 - df["remise_negociee"])
        marge_choc = ca_choc - df["cout_transport_total"] - df["cout_certification_usd"]
        profit_choc = (marge_choc * (1 - TAUX_REDEVANCE_MINIERE)).sum()
        impacts_choc[f"choc_-{int(choc*100)}pct"] = profit_choc - profit_actuel

    return {
        "volatilite_par_minerai": volat,
        "part_ca_par_canal": part_canal_pct,
        "profit_net_actuel": profit_actuel,
        "impacts_choc_prix": impacts_choc,
    }
