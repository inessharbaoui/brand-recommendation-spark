import time
from pyspark.sql import SparkSession, functions as F

BASE = r"C:\electronics_project"
EXPECTED = {"part1": 2649407, "part2": 6168505, "part3": 5023351}

spark = (SparkSession.builder.master("local[*]").appName("check")
         .config("spark.driver.memory", "4g")
         .config("spark.sql.shuffle.partitions", "32")
         .getOrCreate())
spark.sparkContext.setLogLevel("ERROR")
t0 = time.time()

for p, n in EXPECTED.items():
    c = spark.read.parquet(rf"{BASE}\reviews\{p}").count()
    print(p, c, "PASS" if c == n else "FAIL")

df = spark.read.parquet(*[rf"{BASE}\reviews\{p}" for p in EXPECTED])
total = df.count()
print("total:", total)

print("null counts per column:")
df.select([F.sum(F.col(c).isNull().cast("int")).alias(c) for c in df.columns]).show()

print("bad ratings:", df.filter(~F.col("rating").between(1, 5)).count())
df.select(F.min("timestamp").alias("min_ts"), F.max("timestamp").alias("max_ts")).show()
print("empty texts:", df.filter(F.trim(F.coalesce("text", F.lit(""))) == "").count())

dedup = df.dropDuplicates(["user_id", "parent_asin", "timestamp"]).count()
print("duplicates:", total - dedup)

df.groupBy("product_type").count().orderBy(F.desc("count")).show(40, False)
print("seconds:", round(time.time() - t0))
spark.stop()
