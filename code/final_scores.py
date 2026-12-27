import os
os.environ["HADOOP_HOME"] = r"C:\hadoop"
os.environ["PATH"] = r"C:\hadoop\bin;" + os.environ["PATH"]
import numpy as np, pandas as pd
from pyspark.sql import SparkSession

BASE = r"C:\electronics_project"
K = 50
lab = pd.read_csv(rf"{BASE}\clean\aspect_labeling.csv", encoding="utf-8-sig")
lab = lab.rename(columns={lab.columns[3]: "correct"})
lab["correct"] = lab["correct"].astype(float)
prec = (lab.groupby(["product_type", "aspect"])["correct"].mean()
           .rename("precision").reset_index())

spark = (SparkSession.builder.master("local[*]").config("spark.driver.memory", "2g")
         .config("spark.local.dir", rf"{BASE}\tmp").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")
d = spark.read.parquet(rf"{BASE}\clean\brand_scores_all").toPandas()
spark.stop()

z = 1.96
ne = d["n"] + K
p = d["score"]
centre = (p + z**2 / (2 * ne)) / (1 + z**2 / ne)
half = z * np.sqrt(p * (1 - p) / ne + z**2 / (4 * ne**2)) / (1 + z**2 / ne)
d["lo"] = (centre - half).round(3)
d["hi"] = (centre + half).round(3)
d = d.merge(prec, on=["product_type", "aspect"], how="left")
d["low_confidence"] = d["precision"].fillna(0) <= 0.5
d.to_csv(rf"{BASE}\clean\brand_scores_final.csv", index=False, encoding="utf-8")

print("rows:", len(d), "| low-confidence rows:", int(d["low_confidence"].sum()),
      "| pairs without labels:", int(d["precision"].isna().sum()))
x = d[(d.product_type == "laptop") & (d.aspect == "battery")].sort_values("score", ascending=False)
top_lo = x["lo"].iloc[0]
x["tie_with_top"] = np.where(x["hi"] >= top_lo, "~tie", "")
print(x[["brand_clean", "n", "score", "lo", "hi", "precision", "tie_with_top"]].to_string(index=False))
