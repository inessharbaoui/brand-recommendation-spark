import re, time
from pyspark.sql import SparkSession, functions as F

BASE = r"C:\electronics_project"
TYPES = ["laptop", "earbuds", "router", "smartwatch"]

COMMON = {
    "price": ["price", "cheap", "expensive", "worth", "value", "cost", "overpriced"],
    "durability": ["durable", "sturdy", "flimsy", "broke", "broken", "stopped working",
                   "died", "lasted", "build quality", "fell apart"],
}
SPECIFIC = {
    "laptop": {
        "battery": ["battery", "battery life", "charging"],
        "screen": ["screen", "display", "resolution", "brightness"],
        "keyboard": ["keyboard", "keys", "trackpad", "touchpad"],
        "performance": ["fast", "slow", "speed", "lag", "performance", "processor", "boot"],
    },
    "earbuds": {
        "battery": ["battery", "battery life", "charging", "charge"],
        "sound": ["sound", "bass", "audio", "treble", "volume"],
        "fit_comfort": ["fit", "comfortable", "comfort", "ear tips", "falls out"],
        "connection": ["bluetooth", "pairing", "connection", "disconnect", "latency"],
    },
    "router": {
        "range": ["range", "coverage", "signal", "dead zone"],
        "speed": ["speed", "fast", "slow", "throughput", "mbps"],
        "setup": ["setup", "set up", "install", "app", "easy to configure"],
        "stability": ["drops", "dropping", "reboot", "reset", "stable", "disconnect"],
    },
    "smartwatch": {
        "battery": ["battery", "battery life", "charging", "charge"],
        "screen": ["screen", "display", "brightness"],
        "tracking": ["tracking", "heart rate", "sleep", "steps", "gps", "accurate"],
        "app_sync": ["app", "sync", "notifications", "bluetooth"],
    },
}

def match_col(aspects):
    exprs = [F.when(F.col("s_low").rlike(r"\b(" + "|".join(re.escape(k) for k in kws) + r")\b"),
                    F.lit(a))
             for a, kws in aspects.items()]
    return F.array_compact(F.array(*exprs))

spark = (SparkSession.builder.master("local[*]").appName("aspects_test")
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
out.write.mode("overwrite").parquet(rf"{BASE}\clean\aspects_test")

a = spark.read.parquet(rf"{BASE}\clean\aspects_test")
print("\nRows per type and aspect:")
a.groupBy("product_type", "aspect").count().orderBy("product_type", F.desc("count")).show(40, False)

print("\nExample sentences (laptop):")
for asp in ["battery", "screen", "keyboard", "performance", "price", "durability"]:
    print("--", asp)
    a.filter((F.col("product_type") == "laptop") & (F.col("aspect") == asp)) \
     .select("sentence").limit(3).show(3, 120, False)
print("seconds:", round(time.time() - t0))
spark.stop()
