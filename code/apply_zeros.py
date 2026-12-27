import sys, pandas as pd
P = r"C:\electronics_project\clean\aspect_labeling.csv"
a, b = int(sys.argv[1]), int(sys.argv[2])
zeros = {int(x) for x in sys.argv[3].split(",") if x}
d = pd.read_csv(P, encoding="utf-8-sig")
col = d.columns[3]
d[col] = d[col].astype("object")
for i in range(a, b):
    d.loc[i, col] = 0 if i in zeros else 1
d.to_csv(P, index=False, encoding="utf-8")
print("labeled so far:", d[col].notna().sum(), "of", len(d))
