import os, time
os.environ["HADOOP_HOME"] = r"C:\hadoop"
os.environ["PATH"] = r"C:\hadoop\bin;" + os.environ["PATH"]
import pandas as pd
from pyspark.sql import SparkSession, functions as F

BASE = r"C:\electronics_project"
spark = (SparkSession.builder.master("local[*]").appName("evaluate")
         .config("spark.driver.memory", "4g").config("spark.sql.shuffle.partitions", "32")
         .config("spark.local.dir", rf"{BASE}\tmp").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")
t0 = time.time()

tr = spark.read.parquet(rf"{BASE}\clean\brand_scores_train").toPandas()
te = spark.read.parquet(rf"{BASE}\clean\brand_scores_test").toPandas()
elig = (spark.read.parquet(rf"{BASE}\clean\brand_stats").filter("eligible")
        .select("product_type", "brand_clean"))
stars = (spark.read.parquet(rf"{BASE}\clean\reviews_brand")
         .join(F.broadcast(elig), ["product_type", "brand_clean"])
         .withColumn("period", F.when(F.col("year") <= 2021, "train").otherwise("test"))
         .groupBy("product_type", "brand_clean", "period")
         .agg(F.avg("rating").alias("stars")).toPandas())

def sp(x, y):
    return x.rank().corr(y.rank())

# ---- A. stability of aspect scores, train -> test ----
m = tr.merge(te, on=["product_type", "brand_clean", "aspect"], suffixes=("_tr", "_te"))
rows = []
for (t, a), g in m.groupby(["product_type", "aspect"]):
    if len(g) >= 4:
        rows.append((t, a, len(g), sp(g["score_tr"], g["score_te"])))
A = pd.DataFrame(rows, columns=["product_type", "aspect", "brands", "spearman"])
print("A. Stability of aspect scores (train 2021- vs test 2022+)")
print("   type-aspect pairs:", len(A), "| median Spearman:", round(A["spearman"].median(), 2),
      "| share > 0:", round((A["spearman"] > 0).mean(), 2))
print("   lowest 10:")
print(A.sort_values("spearman").head(10).round(2).to_string(index=False))

# ---- B. who predicts test-period star ranking better ----
st = stars.pivot(index=["product_type", "brand_clean"], columns="period", values="stars").reset_index()
agg = tr.groupby(["product_type", "brand_clean"])["score"].mean().rename("aspect_train").reset_index()
d = st.merge(agg, on=["product_type", "brand_clean"]).dropna()
rows = []
for t, g in d.groupby("product_type"):
    if len(g) >= 5:
        rows.append((t, len(g), sp(g["train"], g["test"]), sp(g["aspect_train"], g["test"])))
B = pd.DataFrame(rows, columns=["product_type", "brands", "stars_train_vs_test", "aspect_train_vs_test"])
B["aspect_better"] = B["aspect_train_vs_test"] > B["stars_train_vs_test"]
print("\nB. Predicting test-period star ranking of brands (Spearman)")
print(B.round(2).to_string(index=False))
print("   median stars-only:", round(B["stars_train_vs_test"].median(), 2),
      "| median aspect-based:", round(B["aspect_train_vs_test"].median(), 2),
      "| aspect better in", int(B["aspect_better"].sum()), "of", len(B), "types")
A.to_csv(rf"{BASE}\results\logs\score_stability.csv", index=False)
B.to_csv(rf"{BASE}\results\logs\score_prediction.csv", index=False)
print("seconds:", round(time.time() - t0))
spark.stop()
