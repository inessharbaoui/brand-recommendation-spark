import sys, os
from datetime import datetime
from pyspark.sql import SparkSession

host, port = sys.argv[1], int(sys.argv[2])
s = (SparkSession.builder.master("spark://172.16.14.28:7077").appName("who_runs_csv")
     .config("spark.driver.host", host)
     .config("spark.driver.bindAddress", "0.0.0.0")
     .config("spark.driver.port", str(port))
     .config("spark.blockManager.port", str(port + 1))
     .config("spark.executor.memory", "1g")
     .config("spark.cores.max", "2")
     .getOrCreate())

df = s.range(0, 8, 1, 8).selectExpr(
    "id",
    "id * id as square",
    "reflect('java.lang.System','getProperty','user.name') as pc_user",
    "reflect('java.lang.System','getProperty','java.version') as java_version")

pdf = df.toPandas()
os.makedirs(r"C:\electronics_project\results", exist_ok=True)
stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
base = r"C:\electronics_project\results\cluster_test_" + stamp
pdf.to_csv(base + ".csv", index=False, encoding="utf-8-sig")
pdf.to_csv(base + "_excel_fr.csv", index=False, sep=";", decimal=",", encoding="utf-8-sig")
print(pdf)
print("Saved:", base + ".csv")
s.stop()
