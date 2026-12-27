import os
os.environ["HADOOP_HOME"] = r"C:\hadoop"
os.environ["PATH"] = r"C:\hadoop\bin;" + os.environ["PATH"]
import numpy as np, pandas as pd
from pyspark.sql import SparkSession, functions as F

BASE = r"C:\electronics_project"
spark = (SparkSession.builder.master("local[*]").config("spark.driver.memory", "4g")
         .config("spark.local.dir", rf"{BASE}\tmp").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")
tr = spark.read.parquet(rf"{BASE}\clean\brand_scores_train").toPandas()
elig = (spark.read.parquet(rf"{BASE}\clean\brand_stats").filter("eligible")
        .select("product_type", "brand_clean"))
stars = (spark.read.parquet(rf"{BASE}\clean\reviews_brand")
         .join(F.broadcast(elig), ["product_type", "brand_clean"])
         .withColumn("period", F.when(F.col("year") <= 2021, "train").otherwise("test"))
         .groupBy("product_type", "brand_clean", "period")
         .agg(F.avg("rating").alias("stars")).toPandas())
st = stars.pivot(index=["product_type", "brand_clean"], columns="period", values="stars").reset_index()
agg = tr.groupby(["product_type", "brand_clean"])["score"].mean().rename("aspect_train").reset_index()
d = st.merge(agg, on=["product_type", "brand_clean"]).dropna()
d = d[d.groupby("product_type")["brand_clean"].transform("count") >= 5].copy()
for c in ["train", "test", "aspect_train"]:
    d[c + "_z"] = d.groupby("product_type")[c].transform(lambda s: (s - s.mean()) / s.std(ddof=0))
d = d.dropna(subset=["train_z", "test_z", "aspect_train_z"])
X = np.column_stack([np.ones(len(d)), d["train_z"], d["aspect_train_z"]])
y = d["test_z"].to_numpy()
def fit(i, cols):
    return np.linalg.lstsq(X[i][:, cols], y[i], rcond=None)[0]
def r2(cols):
    b = fit(np.arange(len(d)), cols); res = y - X[:, cols] @ b
    return 1 - res.var() / y.var()
print("brand-type pairs:", len(d), "| types:", d["product_type"].nunique())
print("R2 stars only      :", round(r2([0, 1]), 3))
print("R2 stars + aspects :", round(r2([0, 1, 2]), 3))
rng = np.random.default_rng(0)
B = np.array([fit(rng.integers(0, len(d), len(d)), [0, 1, 2]) for _ in range(2000)])
b = fit(np.arange(len(d)), [0, 1, 2])
for j, n in [(1, "past stars"), (2, "aspect score")]:
    lo, hi = np.percentile(B[:, j], [2.5, 97.5])
    print(f"coef {n:13s}: {b[j]:.3f}  95% CI [{lo:.3f}, {hi:.3f}]")
spark.stop()
