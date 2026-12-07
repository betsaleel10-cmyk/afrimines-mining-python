# AfriMines — Analyse stratégique des opérations minières

> 🤖 **Réalisé avec l'IA.** Je ne suis pas développeur : le code Python de ce projet a été écrit avec un assistant IA (Claude), sous ma direction. Les questions métier, les choix d'analyse, la vérification des résultats et les recommandations sont les miens.

Projet portfolio d'analyse de données : audit, nettoyage, feature engineering et analyse
stratégique complète des données d'expédition d'un groupe minier panafricain fictif,
**AfriMines**, livré avec un dashboard interactif, un rapport PDF et une présentation
PowerPoint destinée à la direction.

**▶ [Voir le dashboard interactif en ligne](https://afriminespython.streamlit.app/)** — application Streamlit, 9 onglets d'analyse et filtres par site, minerai, canal de vente et période.

> ⚠️ Toutes les données sont **synthétiques** (générées par `generate_mines_dataset.py`).
> AfriMines est une entreprise fictive ; aucune donnée réelle n'est utilisée.

## Aperçu visuel

![Dashboard AfriMines — vue d'ensemble](images/dashboard_overview.png)

| CA par minerai | Profit net par site |
|---|---|
| ![CA par minerai](images/ca_minerai.png) | ![Profit net par site](images/profit_site.png) |

| Coût de transport par mode | ESG / HSE — émissions et incidents |
|---|---|
| ![Coût de transport par mode](images/cout_transport_mode.png) | ![ESG HSE](images/esg_hse.png) |

## Contexte

AfriMines extrait et exporte huit minerais (cuivre, cobalt, or, fer, bauxite, phosphate,
manganèse, calcaire) depuis 8 sites d'Afrique subsaharienne (RDC, Côte d'Ivoire, Cameroun,
Sénégal, Togo, Bénin, Gabon, Congo). Le jeu de données couvre 6 mois d'activité
(juillet–décembre 2025) et reproduit volontairement des anomalies réalistes (prix négatifs,
doublons, tonnages nuls, incohérences de libellés) pour un exercice complet de data cleaning
et d'analyse business.

## Structure du dépôt

| Fichier | Rôle |
|---|---|
| `generate_mines_dataset.py` | Génère le jeu de données brut synthétique |
| `mines_afrique_dataset_senior.csv` | Dataset brut (10 100 expéditions, avec anomalies) |
| `analysis.py` | Module partagé : audit, nettoyage, feature engineering, analyses métier |
| `df_clean.csv` | Dataset nettoyé et enrichi (généré par le notebook, régénérable) |
| `Analyse_Mines_AfriMines.ipynb` | Notebook complet (audit → cleaning → 9 volets d'analyse) |
| `app.py` | Dashboard interactif Streamlit |
| `requirements.txt` | Dépendances pour lancer/déployer le dashboard |
| `Resume_Executif_AfriMines.docx` | Résumé exécutif (5 pages) + annexe risque ESG/HSE |
| `AfriMines_Rapport.pdf` | Rapport complet illustré (8 pages) |
| `AfriMines_Presentation_Direction.pptx` | Présentation PowerPoint pour la direction (16 slides) |

## Démarche d'analyse

1. **Audit** — structure, types, valeurs manquantes, doublons, valeurs aberrantes.
2. **Data cleaning** — correction des sites/minerais mal orthographiés, redressement des
   prix négatifs, exclusion des tonnages nuls, suppression des doublons.
3. **Feature engineering** — chiffre d'affaires, marge brute, profit net, empreinte carbone,
   écarts de teneur et de prix marché.
4. **Analyse en 9 volets** — performance globale, minerai, site, commercial, acheteurs,
   qualité extractive, logistique, ESG/HSE, exposition au risque de prix.

Le détail complet (code, tables, graphiques) est dans `Analyse_Mines_AfriMines.ipynb`.

## Lancer le projet en local

```bash
pip install -r requirements.txt

# Notebook (audit, cleaning, analyses, graphiques)
jupyter notebook Analyse_Mines_AfriMines.ipynb

# Dashboard interactif
streamlit run app.py
```

Le dashboard filtre par site, minerai, canal de vente et période, et couvre les 9 volets
d'analyse via des onglets dédiés.

## Déployer le dashboard sur Streamlit Community Cloud

Le dashboard est déployé ici : https://afriminespython.streamlit.app/

1. Pousser le dépôt sur GitHub (au minimum `app.py`, `analysis.py`, `requirements.txt`,
   `mines_afrique_dataset_senior.csv`).
2. Sur [share.streamlit.io](https://share.streamlit.io), connecter le dépôt et indiquer
   `app.py` comme fichier principal.
3. `df_clean.csv` n'a pas besoin d'être committé : `app.py` le régénère automatiquement au
   démarrage s'il est absent.

## Principaux résultats

- **CA total** : 20,38 Md USD · **Profit net estimé** : 19,27 Md USD (juillet–décembre 2025)
- Le **cuivre** (site de Kolwezi) porte plus de 85 % du profit net du groupe
- Le **calcaire** est le seul minerai en marge négative
- Le **camion** est simultanément le mode de transport le plus coûteux, le plus émetteur de
  CO2 et le plus accidentogène — principal levier d'amélioration identifié
- Un choc de -20 % sur les cours mondiaux réduirait le profit net d'environ -20 %

Recommandations détaillées et conclusion business dans `Resume_Executif_AfriMines.docx`,
`AfriMines_Rapport.pdf` et `AfriMines_Presentation_Direction.pptx`.

## Stack technique

Python · pandas · numpy · matplotlib · seaborn · plotly · Streamlit · Jupyter ·
python-docx · python-pptx · reportlab
