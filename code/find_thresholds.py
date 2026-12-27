import os
os.environ["HADOOP_HOME"] = r"C:\hadoop"
os.environ["PATH"] = r"C:\hadoop\bin;" + os.environ["PATH"]
from pyspark.sql import SparkSession, functions as F
spark = (SparkSession.builder.master("local[*]").config("spark.driver.memory", "2g")
         .config("spark.local.dir", r"C:\electronics_project\tmp").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")
for name in ["sentiment_old", "sentiment"]:
    d = spark.read.parquet(rf"C:\electronics_project\clean\{name}\laptop")
    r = d.agg(F.min(F.when(F.col("sentiment") == "positive", F.col("p_pos"))).alias("a"),
              F.max(F.when(F.col("sentiment") == "negative", F.col("p_pos"))).alias("b")).collect()[0]
    print(name, "| positive starts at", round(r["a"], 3), "| negative ends at", round(r["b"], 3))
spark.stop()
