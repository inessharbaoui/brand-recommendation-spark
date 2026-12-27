import sys, pandas as pd
P = r"C:\electronics_project\clean\aspect_labeling.csv"
start = int(sys.argv[1]); labels = [int(x) for x in sys.argv[2].split(",")]
d = pd.read_csv(P, encoding="utf-8-sig")
col = d.columns[3]
d[col] = d[col].astype("object")
for k, v in enumerate(labels):
    d.loc[start + k, col] = v
d.to_csv(P, index=False, encoding="utf-8")
print("labeled so far:", d[col].notna().sum(), "of", len(d))
