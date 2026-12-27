import os, sys, time, csv
os.environ["HADOOP_HOME"] = r"C:\hadoop"
os.environ["PATH"] = r"C:\hadoop\bin;" + os.environ["PATH"]
from pyspark.sql import SparkSession, functions as F

cores, frac, parts = sys.argv[1], float(sys.argv[2]), sys.argv[3]
BASE = r"C:\electronics_project"
spark = (SparkSession.builder.master(f"local[{cores}]").appName("bench")
         .config("spark.driver.memory", "4g").config("spark.sql.shuffle.partitions", parts)
         .config("spark.local.dir", rf"{BASE}\tmp").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")

elig = (spark.read.parquet(rf"{BASE}\clean\brand_stats").filter("eligible")
        .select("product_type", "brand_clean"))
def job():
    df = spark.read.parquet(rf"{BASE}\clean\reviews_brand")
    if frac < 1: df = df.sample(frac, seed=1)
    out = (df.join(F.broadcast(elig), ["product_type", "brand_clean"])
             .groupBy("product_type", "brand_clean", "year")
             .agg(F.count("*").alias("n"), F.avg("rating").alias("stars")))
    out.write.format("noop").mode("overwrite").save()   # forces full execution, writes nothing

job()                                   # warm-up, not timed
times = []
for _ in range(3):
    t = time.time(); job(); times.append(time.time() - t)
med = sorted(times)[1]
with open(rf"{BASE}\logs\benchmark.csv", "a", newline="") as f:
    csv.writer(f).writerow([os.environ.get("COMPUTERNAME"), cores, frac, parts, round(med, 2)])
print(cores, frac, parts, "median seconds:", round(med, 2))
spark.stop()
