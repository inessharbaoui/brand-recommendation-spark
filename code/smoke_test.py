from pyspark.sql import SparkSession

spark = (SparkSession.builder.master("local[*]")
         .appName("smoke").config("spark.driver.memory", "4g").getOrCreate())

df = spark.read.parquet(r"C:\electronics_project\reviews\part3")
print("rows:", df.count())
df.printSchema()
df.show(5, truncate=60)
spark.stop()
