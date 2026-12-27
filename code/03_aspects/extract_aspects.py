import re, os, csv, time, argparse
from pyspark.sql import SparkSession, functions as F, Window
from aspect_keywords import COMMON, SPECIFIC
from aspect_keywords_extra import MORE

BASE = r"C:\electronics_project"
ALL = {**SPECIFIC, **MORE}
EXCLUDE = [(("durability",), r"\b(battery|batteries|charger|charge|charging)\b"),
           (("speed", "performance"), r"\b(delivery|shipping|shipped|arrived|fan speed)\b")]
def keep_expr():
    cond = F.lit(True)
    for asps, pat in EXCLUDE:
        cond = cond & ~(F.col("aspect").isin(list(asps)) & F.col("s_low").rlike(pat))
    return cond

ap = argparse.ArgumentParser()
ap.add_argument("--types", default="all")
ap.add_argument("--sample", type=float, default=0.0)
args = ap.parse_args()
TYPES = list(ALL) if args.types == "all" else list(MORE) if args.types == "new" else args.types.split(",")
SAMPLE = args.sample
OUT = rf"{BASE}\clean\aspects_sample" if SAMPLE > 0 else rf"{BASE}\clean\aspects"
MODE = "sample" if SAMPLE > 0 else "full"

def match_col(aspects):
    exprs = [F.when(F.col("s_low").rlike(r"\b(" + "|".join(re.escape(k) for k in kws) + r")\b"),
                    F.lit(a)) for a, kws in aspects.items()]
    return F.array_compact(F.array(*exprs))

spark = (SparkSession.builder.master("local[*]").appName("aspects_" + MODE)
         .config("spark.driver.memory", "4g")
         .config("spark.sql.shuffle.partitions", "32")
         .config("spark.local.dir", rf"{BASE}\tmp")
         .getOrCreate())
spark.sparkContext.setLogLevel("ERROR")

rev_all = spark.read.parquet(rf"{BASE}\clean\reviews_brand")
elig_all = (spark.read.parquet(rf"{BASE}\clean\brand_stats").filter("eligible")
            .select("product_type", "brand_clean"))

check_rows, t_all = [], time.time()
for t in TYPES:
    out_t = rf"{OUT}\{t}"
    if MODE == "full" and os.path.exists(out_t + r"\_SUCCESS"):
        print(t, "already done, skipped")
        continue
    t0 = time.time()
    elig = F.broadcast(elig_all.filter(F.col("product_type") == t).select("brand_clean"))
    rev = rev_all.filter(F.col("product_type") == t).join(elig, "brand_clean", "inner")
    if SAMPLE > 0:
        rev = rev.sample(SAMPLE, seed=42)
    rev = rev.select("product_type", "brand_clean", "parent_asin", "is_renewed", "rating", "year", "text")

    sent = (rev.withColumn("text", F.regexp_replace("text", r"<br\s*/?>", "\n"))
               .withColumn("sentence", F.explode(F.split("text", r"(?<=[.!?])\s+|\n+")))
               .withColumn("sentence", F.trim("sentence"))
               .filter(F.length("sentence").between(15, 400)).drop("text"))
    aspects = {**COMMON, **ALL[t]}
    res = (sent.withColumn("s_low", F.lower("sentence"))
               .withColumn("aspects", match_col(aspects))
               .filter(F.size("aspects") > 0)
               .withColumn("aspect", F.explode("aspects"))
               .filter(keep_expr())
               .select("product_type", "brand_clean", "parent_asin", "is_renewed",
                       "rating", "year", "sentence", "aspect"))
    res.write.mode("overwrite").parquet(out_t)
    a = spark.read.parquet(out_t)
    n = a.count()
    print(f"\n== {t}: {n} aspect rows")
    if SAMPLE > 0:
        total = sent.count()
        n_sent = a.select("sentence", "parent_asin").distinct().count()
        print(f"   sentences: {total}, matched: {n_sent} ({100*n_sent/max(total,1):.1f}%)")
        w = Window.partitionBy("aspect").orderBy(F.rand(7))
        for r in a.withColumn("rn", F.row_number().over(w)).filter("rn <= 20").select("aspect", "sentence").collect():
            check_rows.append([t, r["aspect"], r["sentence"], ""])
    a.groupBy("aspect").count().orderBy(F.desc("count")).show(20, False)
    sec = round(time.time() - t0)
    print("   seconds:", sec)
    with open(rf"{BASE}\results\logs\aspect_extraction_times.csv", "a", encoding="utf-8") as f:
        f.write(f"{MODE},{t},{n},{sec}\n")

if SAMPLE > 0 and check_rows:
    path = rf"{BASE}\clean\aspect_check_{args.types.replace(',', '_')}.csv"
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        wr = csv.writer(f)
        wr.writerow(["product_type", "aspect", "sentence", "correct (1/0)"])
        wr.writerows(check_rows)
    print("check file:", path, "rows:", len(check_rows))
print("total seconds:", round(time.time() - t_all))
spark.stop()
