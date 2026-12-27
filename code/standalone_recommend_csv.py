import os, sys, time
os.environ["HADOOP_HOME"] = r"C:\hadoop"
os.environ["PATH"] = r"C:\hadoop\bin;" + os.environ["PATH"]
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable
import pandas as pd
from pyspark.sql import SparkSession, functions as F

PRODUCT = sys.argv[1] if len(sys.argv) > 1 else "earbuds"
RAW = sys.argv[2] if len(sys.argv) > 2 else "battery:5,sound:3,price:2"
WEIGHTS = {a: float(w) for a, w in (x.split(":") for x in RAW.split(","))}
MIN_N, TOP = 500, 10
OUT = r"C:\electronics_project\outputs"
total = sum(WEIGHTS.values())
names = list(WEIGHTS)

spark = (SparkSession.builder.master("spark://127.0.0.1:7077").appName("brand_recommendation_csv")
         .config("spark.driver.memory", "1g").config("spark.driver.host", "127.0.0.1")
         .config("spark.executor.memory", "2g").config("spark.cores.max", "4").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")
t = time.time()

d = spark.read.parquet(r"C:\electronics_project\clean\brand_scores_all")
wmap = F.create_map(*[x for a, w in WEIGHTS.items() for x in (F.lit(a), F.lit(w / total))])
sel = (d.filter((F.col("product_type") == PRODUCT) & F.col("aspect").isin(names) & (F.col("n") >= MIN_N))
        .withColumn("w", wmap[F.col("aspect")]))
agg = sel.groupBy("brand_clean").agg(F.count("*").alias("k"),
                                     F.sum(F.col("score") * F.col("w")).alias("total"),
                                     F.min("n").alias("min_n"))
piv = sel.groupBy("brand_clean").pivot("aspect", names).agg(F.first("score"))
res = (agg.join(piv, "brand_clean").filter(F.col("k") == len(names))
          .orderBy(F.col("total").desc()).limit(TOP))
rows = res.collect()
secs = round(time.time() - t, 1)

print("\n" + "=" * 62)
print(f"  BRAND RECOMMENDATION  |  product: {PRODUCT}")
print("  Your priorities: " + ", ".join(f"{a} {w / total:.0%}" for a, w in WEIGHTS.items()))
print("=" * 62)
if not rows:
    print("No brand has all these aspects with enough sentences. Try fewer aspects.")
records = []
for i, r in enumerate(rows, 1):
    parts = "  ".join(f"{a}={r[a]:.2f}" for a in names)
    print(f"{i:>2}. {r['brand_clean']:<22} score {r['total']:.3f} | {parts} | min {r['min_n']} sentences")
    rec = {"rank": i, "product_type": PRODUCT, "brand": r["brand_clean"], "weighted_score": round(r["total"], 4)}
    for a in names:
        rec["score_" + a] = round(r[a], 4)
        rec["weight_" + a] = round(WEIGHTS[a] / total, 3)
    rec["min_sentences"] = r["min_n"]
    records.append(rec)
if rows:
    print(f"\nTop pick: {rows[0]['brand_clean']} (score {rows[0]['total']:.3f}).")
    print("Brands with close scores are effectively tied.")
    print("Scores show what buyers say about each aspect, not measured product quality.")
    os.makedirs(OUT, exist_ok=True)
    df = pd.DataFrame(records)
    base = rf"{OUT}\recommendation_{PRODUCT}_" + time.strftime("%Y%m%d_%H%M%S")
    df.to_csv(base + ".csv", index=False, encoding="utf-8-sig")
    df.to_csv(base + "_excel_fr.csv", index=False, sep=";", decimal=",", encoding="utf-8-sig")
    print("\nSaved:")
    print("  " + base + ".csv")
    print("  " + base + "_excel_fr.csv   (open this one in French Excel)")
print("-" * 62)
print("Spark: master =", spark.sparkContext.master, "| parallelism =", spark.sparkContext.defaultParallelism,
      "| seconds =", secs)
input("\nCheck the master page (Running Applications), take a screenshot, then press Enter... ")
spark.stop()
