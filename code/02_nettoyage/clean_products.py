import time
from pyspark.sql import SparkSession, functions as F, Window

BASE = r"C:\electronics_project"
MIN_REVIEWS, MIN_PRODUCTS = 8000, 10

spark = (SparkSession.builder.master("local[*]").appName("clean_products")
         .config("spark.driver.memory", "4g")
         .config("spark.sql.shuffle.partitions", "32")
         .config("spark.local.dir", rf"{BASE}\tmp")
         .getOrCreate())
spark.sparkContext.setLogLevel("ERROR")
t0 = time.time()

# ---------- 1. unify the three product tables ----------
cols = ["parent_asin", "title", "price", "average_rating", "rating_number",
        "store", "brand", "product_type"]
def load(df):
    return df.select(*[F.col(c).cast("double") if c == "price" else F.col(c) for c in cols])
a = load(spark.read.parquet(rf"{BASE}\products\meta_part1_clean.parquet"))
b = load(spark.read.json(rf"{BASE}\products\meta_part2.jsonl"))
c = load(spark.read.json(rf"{BASE}\products\meta_part3.jsonl"))
p = a.unionByName(b).unionByName(c)
total = p.count()
p = p.dropDuplicates(["parent_asin", "product_type"])
print("products before/after dedup:", total, p.count())

# ---------- 2. brand cleaning ----------
GENERIC = ["generic", "unknown", "n/a", "na", "none", "unbranded", "no brand", "-", "null"]
def raw_clean(col):
    x = F.trim(F.col(col))
    x = F.regexp_replace(x, r"(?i)^visit the (.*) store$", "$1")
    x = F.regexp_replace(x, r"(?i)^brand:\s*", "")
    x = F.trim(x)
    return F.when((F.length(x) < 2) | F.lower(x).isin(GENERIC), F.lit(None)).otherwise(x)

ALIAS = {"hewlett packard": "hp", "hewlett": "hp", "asustek": "asus", "asustek computer": "asus",
         "samsung electronics": "samsung", "lg electronics": "lg", "audio technica": "audio technica",
         "beats by dr dre": "beats", "sennheiser consumer audio": "sennheiser",
         "sennheiser electronic": "sennheiser", "harman kardon": "harman kardon",
         "western digital": "wd", "sandisk": "sandisk", "tp link": "tp link"}
alias_map = F.create_map(*[x for kv in ALIAS.items() for x in (F.lit(kv[0]), F.lit(kv[1]))])

def norm_key(col):
    k = F.lower(col)
    k = F.regexp_replace(k, r"[^a-z0-9 ]", " ")
    k = F.regexp_replace(k, r"\s+", " ")
    k = F.trim(k)
    k = F.regexp_replace(k, r"( (inc|llc|ltd|corp|corporation|co|company))+$", "")
    k = F.when(F.length(k) < 2, F.lit(None)).otherwise(k)
    return F.coalesce(alias_map[k], k)

p = (p.withColumn("brand_src", F.coalesce(raw_clean("brand"), raw_clean("store")))
       .withColumn("key", norm_key(F.col("brand_src"))))

w = Window.partitionBy("key").orderBy(F.desc("n"))
spell = (p.filter(F.col("key").isNotNull()).groupBy("key", "brand_src").agg(F.count("*").alias("n"))
          .withColumn("rn", F.row_number().over(w)).filter("rn = 1")
          .select("key", F.col("brand_src").alias("spelling")))
known_keys = (p.filter(F.col("key").isNotNull()).groupBy("key").count()
               .filter("count >= 20").select("key"))
known = (spell.join(known_keys, "key")
              .select(F.col("key").alias("tok"), F.col("spelling").alias("tok_spelling")))

p = p.join(F.broadcast(spell), "key", "left")
p = p.withColumn("tok", norm_key(F.split(F.col("title"), " ").getItem(0)))
p = p.join(F.broadcast(known), "tok", "left")
p = (p.withColumn("brand_clean", F.coalesce("spelling", "tok_spelling", F.lit("Unknown")))
       .withColumn("is_renewed", F.lower(F.coalesce("title", F.lit(""))).rlike(
           "renewed|refurbished|certified refurb|open box")))
prod = p.select("parent_asin", "product_type", "brand_clean", "is_renewed",
                "price", "average_rating", "rating_number", "title")
prod.write.mode("overwrite").parquet(rf"{BASE}\clean\products")
prod = spark.read.parquet(rf"{BASE}\clean\products")

print("\nUnknown brand share by type (%):")
(prod.groupBy("product_type")
     .agg(F.round(F.avg((F.col("brand_clean") == "Unknown").cast("int")) * 100, 1).alias("unknown_pct"),
          F.count("*").alias("products"))
     .orderBy("product_type").show(40, False))

# ---------- 3. join with clean reviews ----------
rev = spark.read.parquet(rf"{BASE}\clean\reviews")
j = rev.join(F.broadcast(prod.drop("title")), ["parent_asin", "product_type"], "left")
j = j.withColumn("brand_clean", F.coalesce("brand_clean", F.lit("Unknown")))
j.write.mode("overwrite").parquet(rf"{BASE}\clean\reviews_brand")
j = spark.read.parquet(rf"{BASE}\clean\reviews_brand")
print("reviews after join:", j.count())

# ---------- 4. eligible brands per product type ----------
stats = (j.filter(F.col("brand_clean") != "Unknown")
          .groupBy("product_type", "brand_clean")
          .agg(F.count("*").alias("reviews"), F.countDistinct("parent_asin").alias("products"))
          .withColumn("eligible", (F.col("reviews") >= MIN_REVIEWS) & (F.col("products") >= MIN_PRODUCTS)))
stats.write.mode("overwrite").parquet(rf"{BASE}\clean\brand_stats")
stats = spark.read.parquet(rf"{BASE}\clean\brand_stats")

print(f"\nEligible brands (>= {MIN_REVIEWS} reviews and >= {MIN_PRODUCTS} products) per type:")
(stats.groupBy("product_type")
      .agg(F.sum(F.col("eligible").cast("int")).alias("eligible_brands"),
           F.sum(F.when(F.col("eligible"), F.col("reviews")).otherwise(0)).alias("eligible_reviews"))
      .orderBy("product_type").show(40, False))
print("seconds:", round(time.time() - t0))
spark.stop()
