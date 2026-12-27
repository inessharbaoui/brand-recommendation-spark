import os, sys, time, csv
os.environ["HADOOP_HOME"] = r"C:\hadoop"
os.environ["PATH"] = r"C:\hadoop\bin;" + os.environ["PATH"]
from pyspark.sql import SparkSession, functions as F

cores, frac, parts = sys.argv[1], float(sys.argv[2]), sys.argv[3]
BASE = r"C:\electronics_project"
spark = (SparkSession.builder.master(f"local[{cores}]").appName("measure_runtime")
         .config("spark.driver.memory", "4g").config("spark.sql.shuffle.partitions", parts)
         .config("spark.local.dir", rf"{BASE}\tmp").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")

src = rf"{BASE}\clean\reviews_brand"
if "text" not in spark.read.parquet(src).columns:
    sys.exit("reviews_brand has no text column")
path = src if frac >= 1 else rf"{BASE}\bench_data\p{int(frac*100)}"
if frac < 1 and not os.path.exists(path):
    (spark.read.parquet(src).filter(F.pmod(F.hash("text"), F.lit(100)) < int(frac * 100))
          .write.parquet(path))

def job():
    df = spark.read.parquet(path).select("product_type", "brand_clean", "text")
    s = df.select("product_type", "brand_clean",
                  F.explode(F.split("text", r"(?<=[.!?])\s+")).alias("s"))
    out = (s.filter(F.lower("s").rlike("battery|charge|sound|price|screen"))
            .groupBy("product_type", "brand_clean")
            .agg(F.count("*").alias("n"), F.avg(F.length("s")).alias("len")))
    out.write.format("noop").mode("overwrite").save()

job()                                    # warm-up, not timed
times = []
for _ in range(2):
    t = time.time(); job(); times.append(time.time() - t)
avg = sum(times) / len(times)
with open(rf"{BASE}\results\logs\runtime_measurements.csv", "a", newline="") as f:
    csv.writer(f).writerow([os.environ.get("COMPUTERNAME"), cores, frac, parts,
                            round(times[0], 1), round(times[1], 1), round(avg, 1)])
print(cores, frac, parts, "runs:", [round(x, 1) for x in times], "mean:", round(avg, 1))
spark.stop()
