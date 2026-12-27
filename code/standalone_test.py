import os, sys, time
os.environ["HADOOP_HOME"] = r"C:\hadoop"
os.environ["PATH"] = r"C:\hadoop\bin;" + os.environ["PATH"]
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable
from pyspark.sql import SparkSession
spark = (SparkSession.builder.master("spark://127.0.0.1:7077").appName("standalone_test")
         .config("spark.driver.memory", "1g").config("spark.driver.host", "127.0.0.1")
         .config("spark.executor.memory", "2g").config("spark.cores.max", "4").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")
t = time.time()
d = spark.read.parquet(r"C:\electronics_project\clean\brand_scores_all")
print("rows:", d.count())
print("seconds:", round(time.time() - t, 1))
print("master:", spark.sparkContext.master)
input("Check http://127.0.0.1:8080 and the application page, then press Enter to stop... ")
spark.stop()
