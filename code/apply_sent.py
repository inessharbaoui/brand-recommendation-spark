import sys, pandas as pd
P = r"C:\electronics_project\clean\sentiment_labeling.csv"
a = int(sys.argv[1]); s = sys.argv[2].strip()
m = {"p": "pos", "n": "neg", "u": "neu"}
d = pd.read_csv(P, encoding="utf-8-sig", dtype=str)
print("columns:", list(d.columns))
if len(d.columns) < 4:
    d["label"] = ""
col = d.columns[3]
assert len(s) == 100 and a + 100 <= len(d), f"bad length {len(s)}"
for k, ch in enumerate(s):
    d.loc[a + k, col] = m[ch]
d.to_csv(P, index=False, encoding="utf-8")
print("labeled:", int(d[col].isin(["pos", "neg", "neu"]).sum()), "of", len(d))
