import os, sys
os.environ["HADOOP_HOME"] = r"C:\hadoop"
os.environ["PATH"] = r"C:\hadoop\bin;" + os.environ["PATH"]
from pyspark.sql import SparkSession, functions as F

BASE = r"C:\electronics_project"
ptype = sys.argv[1]
w = {a: float(x) for a, x in (p.split(":") for p in sys.argv[2].split(","))}
spark = (SparkSession.builder.master("local[*]").config("spark.driver.memory", "2g")
         .config("spark.local.dir", rf"{BASE}\tmp").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")
rows = (spark.read.parquet(rf"{BASE}\clean\brand_scores_all")
        .filter((F.col("product_type") == ptype) & F.col("aspect").isin(list(w)))
        .select("brand_clean", "aspect", "score", "n").collect())
brands = {}
for r in rows:
    brands.setdefault(r["brand_clean"], {})[r["aspect"]] = (r["score"], r["n"])
ranked = []
for b, d in brands.items():
    if all(a in d for a in w):
        total = sum(w[a] * d[a][0] for a in w) / sum(w.values())
        ranked.append((total, b, d))
ranked.sort(reverse=True)
print(f"\nProduct type: {ptype} | weights: {w}")
if not ranked:
    print("No brand has enough data for all these aspects. Check the aspect names for this type.")
for i, (t, b, d) in enumerate(ranked[:10], 1):
    parts = ", ".join(f"{a}={d[a][0]:.2f} (n={d[a][1]})" for a in w)
    print(f"{i}. {b:20s} score {t:.3f} | {parts}")
spark.stop()
