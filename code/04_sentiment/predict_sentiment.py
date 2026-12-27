import os
os.environ['HADOOP_HOME'] = r'C:\hadoop'
os.environ['PATH'] = r'C:\hadoop\bin;' + os.environ['PATH']
import os, sys, time
from pyspark.sql import SparkSession, functions as F
from pyspark.ml import PipelineModel
from pyspark.ml.functions import vector_to_array

BASE = r"C:\electronics_project"
LO, HI = float(sys.argv[1]), float(sys.argv[2])
spark = (SparkSession.builder.master("local[*]").appName("sentiment_run")
         .config("spark.driver.memory", "4g").config("spark.sql.shuffle.partitions", "32")
         .config("spark.local.dir", rf"{BASE}\tmp").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")
m = PipelineModel.load(rf"{BASE}\models\sentiment_lr")
types = sorted(d for d in os.listdir(rf"{BASE}\clean\aspects") if os.path.isdir(rf"{BASE}\clean\aspects\{d}"))
for t in types:
    out = rf"{BASE}\clean\sentiment\{t}"
    if os.path.exists(out + r"\_SUCCESS"):
        print(t, "already done, skipped"); continue
    t0 = time.time()
    a = spark.read.parquet(rf"{BASE}\clean\aspects\{t}")
    r = (m.transform(a).withColumn("p_pos", vector_to_array("probability")[1])
          .withColumn("sentiment", F.when(F.col("p_pos") >= HI, "positive")
                                    .when(F.col("p_pos") <= LO, "negative").otherwise("neutral"))
          .select("product_type", "brand_clean", "parent_asin", "is_renewed", "rating", "year",
                  "aspect", "sentence", "p_pos", "sentiment"))
    r.write.mode("overwrite").parquet(out)
    n = spark.read.parquet(out).count()
    sec = round(time.time() - t0)
    print(t, n, "rows,", sec, "s")
    with open(rf"{BASE}\results\logs\sentiment_prediction_times.csv", "a", encoding="utf-8") as f:
        f.write(f"{t},{n},{sec}\n")
spark.stop()

