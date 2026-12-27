from pyspark.sql import SparkSession
spark = SparkSession.builder.master("local[*]").config("spark.driver.memory","4g").config("spark.local.dir", r"C:\electronics_project\tmp").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")
p = r"C:\electronics_project\products"
a = spark.read.parquet(p + r"\meta_part1_clean.parquet")
b = spark.read.json(p + r"\meta_part2.jsonl")
c = spark.read.json(p + r"\meta_part3.jsonl")
for n, d in (("part1", a), ("part2", b), ("part3", c)):
    print(n, d.count()); d.printSchema()
b.select("parent_asin","brand","product_type","title").show(5, truncate=50)
spark.stop()
