import os
os.environ['HADOOP_HOME'] = r'C:\hadoop'
os.environ['PATH'] = r'C:\hadoop\bin;' + os.environ['PATH']
import csv, itertools, collections, sys
from pyspark.sql import SparkSession, functions as F
from pyspark.ml import PipelineModel
from pyspark.ml.functions import vector_to_array

BASE = r"C:\electronics_project"
txt = open(rf"{BASE}\clean\sentiment_labeling.csv", encoding="utf-8-sig").read().splitlines()
delim = ";" if txt[0].count(";") > txt[0].count(",") else ","
rows = [r for r in list(csv.reader(txt, delimiter=delim))[1:] if len(r) >= 6 and r[3].strip() in ("pos", "neg", "neu")]
print("labeled rows:", len(rows), "of", len(txt) - 1, "| classes:", collections.Counter(r[3].strip() for r in rows))
if len(rows) < 50:
    sys.exit("label more rows first")

spark = (SparkSession.builder.master("local[*]").config("spark.driver.memory", "4g")
         .config("spark.local.dir", rf"{BASE}\tmp").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")
df = spark.createDataFrame([(r[2], r[3].strip(), float(r[5])) for r in rows], ["sentence", "gold", "rating"])
m = PipelineModel.load(rf"{BASE}\models\sentiment_lr")
res = m.transform(df).withColumn("p", vector_to_array("probability")[1]).select("gold", "rating", "p").collect()

def lab(p, lo, hi):
    return "pos" if p >= hi else "neg" if p <= lo else "neu"
best = None
for lo, hi in itertools.product([0.2, 0.3, 0.35, 0.4, 0.45], [0.55, 0.6, 0.65, 0.7, 0.8]):
    acc = sum(lab(r["p"], lo, hi) == r["gold"] for r in res) / len(res)
    print(f"neg<={lo:.2f} pos>={hi:.2f}  accuracy {acc:.3f}")
    if best is None or acc > best[0]:
        best = (acc, lo, hi)
star = sum(("pos" if r["rating"] >= 4 else "neg" if r["rating"] <= 2 else "neu") == r["gold"] for r in res) / len(res)
print(f"\nstars-only baseline accuracy: {star:.3f}")
print(f"best model thresholds: neg<={best[1]} pos>={best[2]}  accuracy {best[0]:.3f}")
cm = collections.Counter((r["gold"], lab(r["p"], best[1], best[2])) for r in res)
print("confusion (gold, predicted): count")
for k in sorted(cm):
    print("  ", k, cm[k])
spark.stop()

