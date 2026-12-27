import time
from pyspark.sql import SparkSession, functions as F

BASE = r"C:\electronics_project"
spark = (SparkSession.builder.master("local[*]").appName("clean_reviews")
         .config("spark.driver.memory", "4g")
         .config("spark.sql.shuffle.partitions", "32")
         .getOrCreate())
spark.sparkContext.setLogLevel("ERROR")
t0 = time.time()

df = spark.read.parquet(*[rf"{BASE}\reviews\{p}" for p in ("part1", "part2", "part3")])
raw = df.count()

# 1. remove empty / whitespace-only texts
df = df.filter(F.length(F.trim(F.col("text"))) > 0)

# 2. remove duplicates (same user, product, timestamp)
df = df.dropDuplicates(["user_id", "parent_asin", "timestamp"])

# 3. convert timestamp (ms) and add year
df = (df.withColumn("review_date", F.to_date(F.from_unixtime(F.col("timestamp") / 1000)))
        .withColumn("year", F.year("review_date")))

# 4. write, one folder per product type
(df.repartition(32).write.mode("overwrite")
   .parquet(rf"{BASE}\clean\reviews"))

clean = spark.read.parquet(rf"{BASE}\clean\reviews")
n = clean.count()
print("raw rows:   ", raw)
print("clean rows: ", n)
print("removed:    ", raw - n)
clean.groupBy("year").count().orderBy("year").show(30)
print("seconds:", round(time.time() - t0))
spark.stop()
