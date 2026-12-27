 <div align="center">

# Recommandation de marques avec Apache Spark

**Projet Big Data · ESEN · 2026–2027**

_Analyse de millions d’avis Amazon Electronics pour comparer les marques selon les aspects des produits._

<br/>

![Pipeline du projet](.github/images/project-overview.png)

**Ines Harbaoui · Maram Joubali · Nawres Medfai**

</div>

---

## Présentation

Ce projet met en œuvre une chaîne de traitement Big Data qui transforme des avis Amazon Electronics en scores et classements de marques par type de produit et par aspect (batterie, écran, prix, durabilité, etc.).

La collecte a été réalisée avec Python dans Google Colab. Les traitements de données et l’analyse de sentiment reposent sur PySpark. Enfin, l’étape de recommandation Top 5 a été exécutée sur un cluster **Spark Standalone 3.5.1** composé de deux ordinateurs.

> **Périmètre du cluster :** seul le job de recommandation final est exécuté sur le cluster à deux machines. La collecte, le nettoyage, l’extraction des aspects, l’entraînement et le calcul des scores ont été effectués en amont, hors de ce cluster.

## Chiffres clés

| Indicateur                                         |         Valeur |
| :------------------------------------------------- | -------------: |
| Avis Amazon Electronics collectés                  | **13 841 263** |
| Avis conservés après nettoyage                     | **13 674 395** |
| Avis supprimés                                     |    **166 868** |
| Types de produits traités                          |         **20** |
| Lignes phrase–aspect                               | **10 957 442** |
| Phrases d’entraînement                             |    **457 478** |
| AUC sur étiquettes faibles                         |      **0,758** |
| Précision sur 200 phrases annotées manuellement    |     **58,5 %** |
| Scores marque–produit–aspect                       |      **1 733** |
| Lignes de recommandations produites par le cluster |        **687** |
| Lignes de score à faible confiance                 |        **406** |

## Pipeline de traitement

Le traitement est organisé en étapes successives. Les données intermédiaires sont stockées en Parquet ; les résultats de classement sont exportés en CSV.

```mermaid
flowchart TD
    A["Collecte Amazon Electronics<br/>Python · Google Colab"] --> B["Données brutes<br/>13 841 263 avis · Parquet"]
    B --> C["Nettoyage<br/>PySpark"]
    C --> D["13 674 395 avis conservés"]
    D --> E["Extraction des aspects<br/>Dictionnaires de mots-clés · PySpark"]
    E --> F["10 957 442 lignes phrase–aspect"]
    F --> G["Analyse de sentiment<br/>TF-IDF · Régression logistique"]
    G --> H["Scores par marque<br/>Lissage · Intervalles de confiance"]
    H --> I["Spark Standalone 3.5.1<br/>Top 5 par produit et aspect"]
    I --> J["Export CSV<br/>687 lignes"]
```

### 1. Collecte des avis

La collecte a été exécutée dans Google Colab à l’aide de Python. Le fichier source compressé a été lu en flux, puis les avis ont été écrits en fichiers Parquet sur Google Drive.

- **13 841 263 avis** collectés.
- **71 fichiers Parquet** générés.
- Volume stocké indiqué dans la présentation : **3,12 Go**.

![Collecte des données](.github/images/data-collection.png)

### 2. Nettoyage avec PySpark

Les données ont été lues depuis les fichiers Parquet, puis nettoyées avec PySpark :

- suppression des textes vides ou composés uniquement d’espaces ;
- suppression des doublons selon `user_id`, `parent_asin` et `timestamp` ;
- conversion du timestamp en date et ajout des colonnes `review_date` et `year`.

| Étape           | Nombre d’avis |
| :-------------- | ------------: |
| Avant nettoyage |    13 841 263 |
| Après nettoyage |    13 674 395 |
| Supprimés       |       166 868 |

![Résultat du nettoyage](.github/images/data-cleaning.png)

### 3. Extraction des aspects

Les avis sont découpés en phrases. Des dictionnaires de mots-clés permettent ensuite d’associer les phrases aux aspects pertinents pour chaque type de produit.

Exemples d’aspects : `battery`, `screen`, `keyboard`, `performance`, `heat_noise`, `portability`, `price` et `durability`.

- **20 types de produits** traités.
- **10 957 442 lignes phrase–aspect** produites.
- La détection repose sur des règles et des dictionnaires de mots-clés, **pas sur un modèle d’apprentissage**.

### 4. Analyse de sentiment

Le modèle de sentiment est construit avec PySpark ML :

1. les notes servent à construire des étiquettes faibles : 5 étoiles = positif ; 1 ou 2 étoiles = négatif ; les notes 3 et 4 sont exclues de cet entraînement ;
2. les phrases sont représentées avec TF-IDF, à partir des mots et des bigrammes ;
3. une régression logistique estime la probabilité qu’une phrase soit positive ;
4. les seuils permettent de distinguer les prédictions négatives, neutres et positives.

**457 478 phrases** ont été utilisées pour l’entraînement. L’AUC mesurée sur les étiquettes faibles est de **0,758**.

![Évaluation du sentiment](.github/images/sentiment-analysis.png)

### 5. Score par marque et confiance

Les phrases neutres sont exclues du calcul des scores. Les comptes positifs et négatifs sont agrégés par type de produit, marque et aspect. Un lissage rapproche les scores des groupes à faible volume de la moyenne du type de produit.

Les scores sont accompagnés d’intervalles de confiance. Une ligne est signalée comme étant à faible confiance lorsque la précision associée à l’aspect est inférieure ou égale à 0,5.

- **1 733 scores** calculés.
- Paramètre de lissage `K = 50`.
- Seuil minimal indiqué pour un groupe : **30 phrases**.
- **406 lignes** marquées à faible confiance.

## Architecture du cluster Spark

Le job final de recommandation a été exécuté sur un cluster **Spark Standalone 3.5.1** à deux ordinateurs.

| Machine | Rôle Spark        | Ressources indiquées dans la configuration du job                    |
| :------ | :---------------- | :------------------------------------------------------------------- |
| PC 1    | Master + Driver   | Master sur le port `7077` ; le Driver lance le job et écrit le CSV   |
| PC 2    | Worker + Executor | Worker configuré avec des cœurs et de la mémoire dédiés à l’executor |

![Architecture du cluster Spark](.github/images/spark-cluster-architecture.png)

### Déroulement d’une exécution

1. Le Master du PC 1 reçoit l’enregistrement de l’application du Driver.
2. Le Master planifie les ressources et demande au Worker du PC 2 de lancer un executor.
3. L’executor effectue le calcul du classement Top 5.
4. Le résultat revient au Driver sur le PC 1.
5. Le Driver écrit le fichier CSV final.

La présentation documente notamment un Worker configuré avec **2 cœurs et 3 Go**, ainsi qu’une relance ultérieure avec **4 cœurs et 4 Go**. Ces valeurs correspondent à des exécutions/configurations différentes et ne doivent pas être interprétées comme une configuration unique et constante.

![Journal du Worker Spark](.github/images/spark-worker.png)

## Recommandations et résultats

Le job Spark filtre les groupes avec au moins **500 avis**, classe les marques par `product_type` et `aspect`, puis conserve les **5 premières marques** de chaque groupe.

Le fichier de sortie documenté contient **687 lignes**. Les champs présentés comprennent le type de produit, l’aspect, le rang, la marque, le score, les bornes de l’intervalle et le nombre d’observations.

![Exemple de sortie de recommandation](.github/images/brand-recommendations.png)

### Exemple de classement global pour les ordinateurs portables

La présentation donne également un classement pondéré pour les ordinateurs portables, construit à partir des aspects batterie (0,5), performance (0,3) et prix (0,2).

| Rang | Marque  | Score pondéré |
| ---: | :------ | ------------: |
|    1 | Acer    |        0,6252 |
|    2 | SAMSUNG |        0,6232 |
|    3 | Toshiba |        0,6131 |
|    4 | ASUS    |        0,5960 |
|    5 | MSI     |        0,5837 |
|    6 | Apple   |        0,5750 |
|    7 | Lenovo  |        0,5705 |
|    8 | HP      |        0,5538 |
|    9 | Dell    |        0,5328 |

![Classement pondéré des marques de laptops](.github/images/brand-ranking.png)

_Ce classement pondéré est un résultat distinct du fichier de 687 lignes produit par le job Top 5 du cluster._

## Évaluation et limites

Les résultats doivent être interprétés en tenant compte de la méthode d’étiquetage et de l’évaluation disponible.

- **AUC de 0,758 :** calculée par rapport aux étiquettes faibles issues des notes, et non à une vérité terrain entièrement annotée manuellement.
- **Précision manuelle de 58,5 % :** mesurée sur un échantillon de 200 phrases annotées. La référence basée sur les étoiles seules atteint 55,0 %.
- **Classe neutre :** elle reste difficile à prédire ; dans l’évaluation présentée, le modèle ne prédit pratiquement jamais cette classe.
- **Extraction des aspects :** fondée sur des dictionnaires de mots-clés ; elle peut manquer des formulations non prévues ou produire des associations imparfaites.
- **Confiance des scores :** 406 lignes sont signalées à faible confiance.
- **Données :** les jeux de données Amazon, volumineux, ne sont pas inclus dans le dépôt.

Ces éléments constituent des limites de l’approche actuelle et des pistes d’amélioration, notamment l’enrichissement des annotations manuelles, l’amélioration de la détection des aspects et l’évaluation séparée par type de produit.

## Technologies et outils

| Domaine                    | Technologies                            |
| :------------------------- | :-------------------------------------- |
| Langage                    | Python                                  |
| Collecte                   | Google Colab, `requests`, `gzip`        |
| Stockage                   | Parquet, PyArrow, Google Drive          |
| Traitement distribué       | Apache Spark 3.5.1, PySpark             |
| Analyse de sentiment       | PySpark ML, TF-IDF, Logistic Regression |
| Calculs finaux             | pandas, NumPy                           |
| Export des recommandations | CSV                                     |
| Cluster                    | Spark Standalone                        |

## Structure du dépôt

L’arborescence ci-dessous reprend l’organisation communiquée pour le dépôt. Le contenu détaillé des fichiers n’a pas été audité à partir d’une archive du repository.

```text
brand-recommendation-spark/
├── code/
│   ├── 01_collecte/
│   ├── 02_nettoyage/
│   ├── 03_aspects/
│   ├── 04_sentiment/
│   ├── 05_scores/
│   ├── 06_cluster/
│   ├── 07_dashboard/
│   └── 08_performance/
├── output/
├── presentation/
├── .github/
│   └── images/
├── .gitignore
└── README.md
```

- `code/` : scripts et notebooks organisés par étape du pipeline.
- `output/` : résultats, journaux et graphiques générés par le projet.
- `presentation/` : présentation HTML du projet.
- `.github/images/` : illustrations utilisées dans le README.

> Les images de documentation sont rangées dans `.github/images/` afin de ne pas encombrer la racine du dépôt.

## Données

Les données brutes Amazon ne sont pas distribuées dans ce dépôt en raison de leur taille. Les chiffres et captures présentés dans ce README proviennent de la présentation HTML fournie avec la demande.

## Équipe

**École Supérieure d’Économie Numérique (ESEN)**  
Projet Big Data · Année universitaire 2026–2027

- Ines Harbaoui
- Maram Joubali
- Nawres Medfai

---

<div align="center">

**Recommandation de marques avec Apache Spark**  
_ESEN · Projet Big Data · 2026–2027_

</div>
