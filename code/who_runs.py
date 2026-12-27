import sys
from pyspark.sql import SparkSession
host, port = sys.argv[1], int(sys.argv[2])
s = (SparkSession.builder.master("spark://172.16.14.28:7077").appName("who_runs")
     .config("spark.driver.host", host)
     .config("spark.driver.bindAddress", "0.0.0.0")
     .config("spark.driver.port", str(port))
     .config("spark.blockManager.port", str(port + 1))
     .config("spark.executor.memory", "1g")
     .config("spark.cores.max", "2")
     .getOrCreate())
df = s.range(0, 8, 1, 8).selectExpr(
    "id",
    "reflect('java.lang.System','getProperty','user.name') as pc_user",
    "reflect('java.lang.System','getProperty','java.version') as java_version")
df.show()
s.stop()
