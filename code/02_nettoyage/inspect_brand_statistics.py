from pyspark.sql import SparkSession, functions as F
BASE = r"C:\electronics_project"
spark = (SparkSession.builder.master("local[*]").config("spark.driver.memory","4g")
         .config("spark.sql.shuffle.partitions","32").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")
s = spark.read.parquet(rf"{BASE}\clean\brand_stats").filter("eligible")

for t in ["laptop", "earbuds", "router", "smartwatch", "pc_components"]:
    print("\n==", t)
    s.filter(F.col("product_type") == t).orderBy(F.desc("reviews")).select("brand_clean", "reviews", "products").show(15, False)

print("\nSuspicious eligible brands:")
bad = r"(?i)^(new|usb|wireless|bluetooth|amazon|for|the|replacement|portable|original|universal|premium|smart|mini|pro|\d+)\b"
s.filter(F.col("brand_clean").rlike(bad)).orderBy(F.desc("reviews")).show(40, False)

print("\nTop 20 eligible brands across all types (reviews):")
(s.groupBy("brand_clean").agg(F.sum("reviews").alias("reviews"), F.count("*").alias("types"))
  .orderBy(F.desc("reviews")).show(20, False))
spark.stop()
