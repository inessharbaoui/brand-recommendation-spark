import os, time
os.environ["HADOOP_HOME"] = r"C:\hadoop"
os.environ["PATH"] = r"C:\hadoop\bin;" + os.environ["PATH"]
from pyspark.sql import SparkSession, functions as F

BASE = r"C:\electronics_project"
K, MIN_N = 50, 30
spark = (SparkSession.builder.master("local[*]").appName("brand_scores")
         .config("spark.driver.memory", "4g").config("spark.sql.shuffle.partitions", "32")
         .config("spark.local.dir", rf"{BASE}\tmp").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")
t0 = time.time()

s = (spark.read.option("recursiveFileLookup", "true").option("pathGlobFilter", "*.parquet")
     .parquet(rf"{BASE}\clean\sentiment").filter(F.col("sentiment") != "neutral"))

def build(df, name):
    g = (df.groupBy("product_type", "brand_clean", "aspect")
           .agg(F.sum((F.col("sentiment") == "positive").cast("int")).alias("pos"),
                F.sum((F.col("sentiment") == "negative").cast("int")).alias("neg"))
           .withColumn("n", F.col("pos") + F.col("neg")))
    prior = g.groupBy("product_type", "aspect").agg((F.sum("pos") / F.sum("n")).alias("prior"))
    out = (g.join(prior, ["product_type", "aspect"])
            .withColumn("raw_share", F.col("pos") / F.col("n"))
            .withColumn("score", (F.col("pos") + K * F.col("prior")) / (F.col("n") + K))
            .filter(F.col("n") >= MIN_N))
    out.write.mode("overwrite").parquet(rf"{BASE}\clean\brand_scores_{name}")
    print(name, "rows:", spark.read.parquet(rf"{BASE}\clean\brand_scores_{name}").count())

build(s, "all")
build(s.filter(F.col("year") <= 2021), "train")
build(s.filter(F.col("year") >= 2022), "test")
build(s.filter(~F.col("is_renewed")), "norenewed")

print("\nLaptop battery, all years:")
(spark.read.parquet(rf"{BASE}\clean\brand_scores_all")
      .filter((F.col("product_type") == "laptop") & (F.col("aspect") == "battery"))
      .orderBy(F.desc("score")).select("brand_clean", "n", "raw_share", "score").show(15, False))
print("seconds:", round(time.time() - t0))
spark.stop()
