# Recommandation de marques avec Apache Spark

Projet Big Data, ESEN (2026–2027), réalisé par Ines Harbaoui, Maram Joubali et Nawres Medfai.

## Objectif

Analyser des avis Amazon Electronics pour classer les marques selon les caractéristiques des produits (batterie, écran, prix, etc.).

## Pipeline

1. **Collecte** (Python, Google Colab) : 13 841 263 avis, enregistrés au format Parquet.
2. **Nettoyage** (PySpark) : suppression des textes vides et des doublons ; 13 674 395 avis conservés.
3. **Extraction des aspects** (PySpark) : détection par mots-clés dans les phrases, pour 20 types de produit (10 957 442 lignes).
4. **Analyse de sentiment** (PySpark ML) : TF-IDF (mots et bigrammes) et régression logistique, entraînée avec les notes en étoiles comme étiquettes faibles.
5. **Score par marque** : score lissé avec intervalle de confiance (1 733 scores).
6. **Recommandation** : top 5 des marques par type de produit et par aspect (687 lignes).

## Cluster Spark

L'étape de recommandation a été exécutée sur un cluster Spark Standalone (3.5.1) de deux PC : Master et Driver sur le premier, Worker et Executor sur le second. Les étapes de traitement précédentes ont été réalisées hors de ce cluster.

## Résultats et limites

- AUC du modèle : 0,758 (mesurée sur les étiquettes faibles).
- Précision sur 200 phrases étiquetées à la main : 58,5 % (55,0 % avec les étoiles seules).
- La classe « neutre » est difficile à prédire.
- 406 lignes de score sont marquées à faible confiance.
- La détection des aspects repose sur des mots-clés, sans modèle d'apprentissage.

## Organisation du dépôt

| Dossier | Contenu |
|---|---|
| `code/01_collecte/` | Collecte des avis (Google Colab) |
| `code/02_nettoyage/` | Nettoyage et vérification des données |
| `code/03_aspects/` | Extraction des aspects |
| `code/04_sentiment/` | Analyse de sentiment |
| `code/05_scores/` | Scores par marque et recommandation |
| `code/06_cluster/` | Exécution Spark Standalone |
| `code/07_dashboard/` | Tableau de bord |
| `code/08_performance/` | Mesures de performance |
| `results/` | Résultats, journaux et graphiques |
| `presentation/` | Présentation HTML (à télécharger puis ouvrir dans un navigateur) |

## Données

Les données ne sont pas incluses dans ce dépôt en raison de leur taille.
