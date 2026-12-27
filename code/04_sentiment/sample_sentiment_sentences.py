import csv
from pyspark.sql import SparkSession, functions as F, Window
BASE = r"C:\electronics_project"
spark = (SparkSession.builder.master("local[*]").config("spark.driver.memory", "4g")
         .config("spark.local.dir", rf"{BASE}\tmp").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")
a = (spark.read.option("recursiveFileLookup", "true").option("pathGlobFilter", "*.parquet").parquet(rf"{BASE}\clean\aspects")
     .filter((F.col("year") >= 2022) & F.length("sentence").between(30, 200))
     .dropDuplicates(["sentence", "parent_asin"]))
w = Window.partitionBy("rating").orderBy(F.rand(11))
rows = (a.withColumn("rn", F.row_number().over(w)).filter("rn <= 40")
         .select("product_type", "aspect", "sentence", "parent_asin", "rating").collect())
with open(rf"{BASE}\clean\sentiment_labeling.csv", "w", newline="", encoding="utf-8-sig") as f:
    wr = csv.writer(f)
    wr.writerow(["product_type", "aspect", "sentence", "label (pos/neg/neu)", "parent_asin", "rating"])
    for r in rows:
        wr.writerow([r["product_type"], r["aspect"], r["sentence"], "", r["parent_asin"], r["rating"]])
print("rows:", len(rows))
spark.stop()

