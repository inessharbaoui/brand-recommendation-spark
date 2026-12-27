import time
from pyspark.sql import SparkSession, functions as F
from pyspark.ml import Pipeline
from pyspark.ml.feature import RegexTokenizer, NGram, HashingTF, VectorAssembler, IDF
from pyspark.ml.classification import LogisticRegression
from pyspark.ml.evaluation import BinaryClassificationEvaluator

BASE = r"C:\electronics_project"
spark = (SparkSession.builder.master("local[*]").appName("sentiment_train")
         .config("spark.driver.memory", "4g")
         .config("spark.sql.shuffle.partitions", "32")
         .config("spark.local.dir", rf"{BASE}\tmp").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")
t0 = time.time()

a = (spark.read.option("recursiveFileLookup", "true").option("pathGlobFilter", "*.parquet").parquet(rf"{BASE}\clean\aspects")
     .filter((F.col("year") <= 2021) & F.col("rating").isin(1.0, 2.0, 5.0))
     .dropDuplicates(["sentence", "parent_asin"])
     .withColumn("label", F.when(F.col("rating") == 5.0, 1.0).otherwise(0.0)))
data = a.sampleBy("label", {0.0: 0.15, 1.0: 0.05}, seed=42).select("sentence", "label").cache()
print("training sentences:", data.count())
data.groupBy("label").count().show()

stages = [
    RegexTokenizer(inputCol="sentence", outputCol="tok", pattern="[a-z0-9']+", gaps=False, toLowercase=True),
    NGram(n=2, inputCol="tok", outputCol="bg"),
    HashingTF(inputCol="tok", outputCol="f1", numFeatures=1 << 17),
    HashingTF(inputCol="bg", outputCol="f2", numFeatures=1 << 17),
    VectorAssembler(inputCols=["f1", "f2"], outputCol="raw"),
    IDF(inputCol="raw", outputCol="feat", minDocFreq=3),
    LogisticRegression(featuresCol="feat", labelCol="label", maxIter=30, regParam=1e-4),
]
train, test = data.randomSplit([0.9, 0.1], seed=1)
model = Pipeline(stages=stages).fit(train)
pred = model.transform(test)
auc = BinaryClassificationEvaluator(labelCol="label").evaluate(pred)
acc = pred.filter(F.col("prediction") == F.col("label")).count() / pred.count()
print(f"held-out AUC (weak labels): {auc:.3f}   accuracy at 0.5: {acc:.3f}")
print("note: this measures agreement with star labels, not real sentiment accuracy")
model.write().overwrite().save(rf"{BASE}\models\sentiment_lr")
print("seconds:", round(time.time() - t0))
spark.stop()

