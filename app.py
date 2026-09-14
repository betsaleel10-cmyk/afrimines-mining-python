# -*- coding: utf-8 -*-
"""
app.py — Dashboard Streamlit interactif AfriMines.

Lit le dataset nettoyé (df_clean.csv, produit par le notebook via analysis.py)
et propose une exploration filtrable (site, minerai, canal, période) organisée
selon les 9 blocs d'analyse du brief "Python - Analyse Mines".

Lancer avec : streamlit run app.py
"""

import os

import pandas as pd
import plotly.express as px
import streamlit as st

import analysis as an

st.set_page_config(page_title="AfriMines — Dashboard", layout="wide", page_icon="⛏️")


@st.cache_data
def get_data():
    if os.path.exists(an.CLEAN_PATH):
        df = pd.read_csv(an.CLEAN_PATH, parse_dates=["date_expedition"])
    else:
        df, _, _ = an.build_clean_dataset()
    return df


df_all = get_data()

st.title("⛏️ AfriMines — Dashboard de pilotage minier")
st.caption(
    "Groupe minier panafricain — 6 mois d'activité extractive et commerciale "
    "(juillet–décembre 2025). Données synthétiques, projet portfolio Data Analyst."
)

# ---------------------------------------------------------------------------
# Filtres
# ---------------------------------------------------------------------------
st.sidebar.header("Filtres")

sites = st.sidebar.multiselect(
    "Site minier", sorted(df_all["site_minier"].unique()), default=None
)
minerais = st.sidebar.multiselect(
    "Type de minerai", sorted(df_all["type_minerai"].unique()), default=None
)
canaux = st.sidebar.multiselect(
    "Canal de vente", sorted(df_all["canal_vente"].unique()), default=None
)

date_min, date_max = df_all["date_expedition"].min(), df_all["date_expedition"].max()
periode = st.sidebar.slider(
    "Période",
    min_value=date_min.to_pydatetime(),
    max_value=date_max.to_pydatetime(),
    value=(date_min.to_pydatetime(), date_max.to_pydatetime()),
)

df = df_all.copy()
if sites:
    df = df[df["site_minier"].isin(sites)]
if minerais:
    df = df[df["type_minerai"].isin(minerais)]
if canaux:
    df = df[df["canal_vente"].isin(canaux)]
df = df[
    (df["date_expedition"] >= pd.Timestamp(periode[0]))
    & (df["date_expedition"] <= pd.Timestamp(periode[1]))
]

if df.empty:
    st.warning("Aucune donnée ne correspond aux filtres sélectionnés.")
    st.stop()

# ---------------------------------------------------------------------------
# Onglets
# ---------------------------------------------------------------------------
tabs = st.tabs(
    [
        "Vue d'ensemble",
        "Par minerai",
        "Par site",
        "Commercial",
        "Acheteurs",
        "Qualité extractive",
        "Logistique",
        "ESG / HSE",
        "Risque prix",
    ]
)

# 4.1 --------------------------------------------------------------------
with tabs[0]:
    perf = an.perf_globale(df)
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("CA total (M USD)", f"{perf['ca_total']/1e6:,.1f}")
    c2.metric("Profit net (M USD)", f"{perf['profit_net_total']/1e6:,.1f}")
    c3.metric("Tonnage moyen (t)", f"{perf['tonnage_moyen']:,.0f}")
    c4.metric("Taux d'annulation", f"{perf['taux_annulation']*100:.2f} %")
    c5.metric("Taux de rejet qualité", f"{perf['taux_rejet_qualite']*100:.2f} %")

    evo_globale = df.groupby("mois")["chiffre_affaires"].sum().reset_index()
    fig = px.line(evo_globale, x="mois", y="chiffre_affaires", markers=True,
                   title="Évolution mensuelle du chiffre d'affaires total")
    st.plotly_chart(fig, use_container_width=True)

# 4.2 --------------------------------------------------------------------
with tabs[1]:
    tab_minerai = an.analyse_par_minerai(df).reset_index()
    fig1 = px.bar(tab_minerai, x="type_minerai", y="ca", title="CA par minerai",
                   labels={"ca": "CA (USD)", "type_minerai": "Minerai"})
    st.plotly_chart(fig1, use_container_width=True)

    fig2 = px.bar(tab_minerai, x="type_minerai", y="taux_rejet",
                   title="Taux de rejet qualité par minerai",
                   labels={"taux_rejet": "Taux de rejet", "type_minerai": "Minerai"})
    st.plotly_chart(fig2, use_container_width=True)

    fig3 = px.scatter(df, x="teneur_minerale_pct", y="prix_tonne_usd", color="type_minerai",
                        title="Teneur du minerai vs prix obtenu",
                        labels={"teneur_minerale_pct": "Teneur (%)", "prix_tonne_usd": "Prix (USD/t)"})
    st.plotly_chart(fig3, use_container_width=True)
    st.dataframe(tab_minerai, use_container_width=True)

# 4.3 --------------------------------------------------------------------
with tabs[2]:
    tab_site = an.analyse_par_site(df).reset_index()
    fig1 = px.bar(tab_site, x="site_minier", y="ca", title="CA par site minier")
    st.plotly_chart(fig1, use_container_width=True)
    fig2 = px.bar(tab_site, x="site_minier", y="profit", title="Profit net par site minier",
                   color="mode_dominant")
    st.plotly_chart(fig2, use_container_width=True)
    st.dataframe(tab_site, use_container_width=True)

# 4.4 --------------------------------------------------------------------
with tabs[3]:
    tab_canal = an.analyse_commerciale(df).reset_index()
    fig1 = px.bar(tab_canal, x="canal_vente", y="ca", title="CA par canal de vente")
    st.plotly_chart(fig1, use_container_width=True)
    fig2 = px.bar(tab_canal, x="canal_vente", y="roi", title="ROI par canal de vente")
    st.plotly_chart(fig2, use_container_width=True)
    st.dataframe(tab_canal, use_container_width=True)

# 4.5 --------------------------------------------------------------------
with tabs[4]:
    acheteurs = an.analyse_acheteurs(df)
    c1, c2, c3 = st.columns(3)
    c1.metric("Acheteurs actifs", acheteurs["n_acheteurs"])
    c2.metric("% récurrents", f"{acheteurs['pct_recurrents']*100:.1f} %")
    c3.metric("Part CA - top 20% acheteurs", f"{acheteurs['part_ca_top20pct_acheteurs']*100:.1f} %")

    top10 = acheteurs["top10"].reset_index()
    top10.columns = ["id_acheteur", "chiffre_affaires"]
    fig = px.bar(top10, x="id_acheteur", y="chiffre_affaires", title="Top 10 acheteurs par CA")
    st.plotly_chart(fig, use_container_width=True)

# 4.6 --------------------------------------------------------------------
with tabs[5]:
    tab_qualite = an.analyse_qualite_extractive(df).reset_index()
    fig1 = px.bar(tab_qualite, x="site_minier", y="taux_non_conformite",
                   title="Taux de non-conformité (rejet qualité) par site")
    st.plotly_chart(fig1, use_container_width=True)
    fig2 = px.box(df, x="type_minerai", y="ecart_teneur",
                   title="Écart de teneur vs référence métallurgique, par minerai")
    st.plotly_chart(fig2, use_container_width=True)
    st.dataframe(tab_qualite, use_container_width=True)

# 4.7 --------------------------------------------------------------------
with tabs[6]:
    tab_logistique = an.analyse_logistique(df).reset_index()
    fig1 = px.bar(tab_logistique, x="mode_transport", y="cout_moyen_tonne",
                   title="Coût de transport moyen par mode (USD/t)")
    st.plotly_chart(fig1, use_container_width=True)

    rep = df.groupby(["site_minier", "mode_transport"]).size().reset_index(name="n")
    rep["pct"] = rep["n"] / rep.groupby("site_minier")["n"].transform("sum") * 100
    fig2 = px.bar(rep, x="site_minier", y="pct", color="mode_transport",
                   title="Répartition des modes de transport par site (%)",
                   labels={"pct": "% des expéditions"})
    st.plotly_chart(fig2, use_container_width=True)

# 4.8 --------------------------------------------------------------------
with tabs[7]:
    esg = an.analyse_esg_hse(df)
    par_site = esg["par_site"].reset_index()
    par_mode = esg["par_mode"].reset_index()

    fig1 = px.bar(par_site, x="site_minier", y="emission_par_tonne",
                   title="Émissions CO2 moyennes par tonne, par site")
    st.plotly_chart(fig1, use_container_width=True)

    fig2 = px.bar(par_mode, x="mode_transport", y="taux_incident",
                   title="Taux d'incidents de sécurité par mode de transport")
    st.plotly_chart(fig2, use_container_width=True)

    col1, col2 = st.columns(2)
    col1.dataframe(par_site, use_container_width=True)
    col2.dataframe(par_mode, use_container_width=True)

# 4.9 --------------------------------------------------------------------
with tabs[8]:
    risque = an.analyse_risque_prix(df)
    vol = risque["volatilite_par_minerai"].reset_index()
    fig1 = px.bar(vol, x="type_minerai", y="coefficient_variation",
                   title="Volatilité du prix par minerai (coefficient de variation)")
    st.plotly_chart(fig1, use_container_width=True)

    part_canal = risque["part_ca_par_canal"].reset_index()
    part_canal.columns = ["canal_vente", "part_ca"]
    fig2 = px.pie(part_canal, names="canal_vente", values="part_ca",
                   title="Part du CA par canal de vente (exposition au risque de marché)")
    st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Simulation d'un choc de prix sur le profit net")
    st.metric("Profit net actuel (M USD)", f"{risque['profit_net_actuel']/1e6:,.1f}")
    choc_cols = st.columns(len(risque["impacts_choc_prix"]))
    for col, (k, v) in zip(choc_cols, risque["impacts_choc_prix"].items()):
        col.metric(k, f"{v/1e6:,.1f} M USD", delta=f"{v/risque['profit_net_actuel']*100:.1f} %")

st.divider()
st.caption(
    "Note méthodologique : profit net estimé après application d'une redevance minière "
    "forfaitaire de 3,5 %. Prix de référence marché et teneur cible = hypothèses documentées "
    "dans le notebook d'analyse (Analyse_Mines_AfriMines.ipynb)."
)
