import re, time, csv
from pyspark.sql import SparkSession, functions as F, Window
from aspects_dict import COMMON, SPECIFIC

BASE = r"C:\electronics_project"
TYPES = list(SPECIFIC.keys())

def match_col(aspects):
    exprs = [F.when(F.col("s_low").rlike(r"\b(" + "|".join(re.escape(k) for k in kws) + r")\b"),
                    F.lit(a))
             for a, kws in aspects.items()]
    return F.array_compact(F.array(*exprs))

spark = (SparkSession.builder.master("local[*]").appName("aspects_test_v2")
         .config("spark.driver.memory", "4g")
         .config("spark.sql.shuffle.partitions", "32")
         .config("spark.local.dir", rf"{BASE}\tmp")
         .getOrCreate())
spark.sparkContext.setLogLevel("ERROR")
t0 = time.time()

rev = spark.read.parquet(rf"{BASE}\clean\reviews_brand").filter(F.col("product_type").isin(TYPES))
elig = (spark.read.parquet(rf"{BASE}\clean\brand_stats").filter("eligible")
        .select("product_type", "brand_clean"))
rev = (rev.join(F.broadcast(elig), ["product_type", "brand_clean"], "inner")
          .sample(0.02, seed=42)
          .select("product_type", "brand_clean", "parent_asin", "rating", "year", "text"))

sent = (rev.withColumn("text", F.regexp_replace("text", r"<br\s*/?>", "\n"))
           .withColumn("sentence", F.explode(F.split("text", r"(?<=[.!?])\s+|\n+")))
           .withColumn("sentence", F.trim("sentence"))
           .filter(F.length("sentence").between(15, 400))
           .drop("text"))

parts = []
for t in TYPES:
    aspects = {**COMMON, **SPECIFIC[t]}
    s = (sent.filter(F.col("product_type") == t)
             .withColumn("s_low", F.lower("sentence"))
             .withColumn("aspects", match_col(aspects)))
    matched = s.filter(F.size("aspects") > 0)
    n_all, n_match = s.count(), matched.count()
    print(f"{t}: {n_all} sentences, {n_match} matched ({100*n_match/max(n_all,1):.1f}%)")
    parts.append(matched.withColumn("aspect", F.explode("aspects")).drop("aspects", "s_low"))

out = parts[0]
for p in parts[1:]:
    out = out.unionByName(p)
out.write.mode("overwrite").parquet(rf"{BASE}\clean\aspects_test_v2")

a = spark.read.parquet(rf"{BASE}\clean\aspects_test_v2")
print("\nRows per type and aspect:")
a.groupBy("product_type", "aspect").count().orderBy("product_type", F.desc("count")).show(60, False)

# 20 random sentences per type and aspect, for manual checking
w = Window.partitionBy("product_type", "aspect").orderBy(F.rand(7))
chk = (a.withColumn("rn", F.row_number().over(w)).filter("rn <= 20")
        .select("product_type", "aspect", "sentence").orderBy("product_type", "aspect"))
rows = chk.collect()
path = rf"{BASE}\clean\aspect_check_v2.csv"
with open(path, "w", newline="", encoding="utf-8-sig") as f:
    wr = csv.writer(f)
    wr.writerow(["product_type", "aspect", "sentence", "correct (1/0)"])
    for r in rows:
        wr.writerow([r["product_type"], r["aspect"], r["sentence"], ""])
print("check file:", path, "rows:", len(rows))
print("seconds:", round(time.time() - t0))
spark.stop()
