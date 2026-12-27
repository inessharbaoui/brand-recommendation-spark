import sys, pandas as pd
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
kind = sys.argv[1]
C = r"C:\electronics_project\clean"
mine = pd.read_csv(rf"{C}\{kind}_check_done.csv", encoding="utf-8-sig", dtype=str)
ai = pd.read_csv(rf"{C}\{kind}_check_idx.csv", encoding="utf-8-sig", dtype=str)
ai = ai.rename(columns={ai.columns[0]: "row", ai.columns[4]: "ai_label"})[["row", "product_type", "aspect", "sentence", "ai_label"]]
d = ai.merge(mine.rename(columns={"label": "my_label"}), on="row", how="inner")
if kind == "aspect":
    d["ai_label"] = d["ai_label"].map(lambda v: str(int(float(v))))
n = len(d)
agree = int((d.ai_label == d.my_label).sum())
po = agree / n
cats = sorted(set(d.ai_label) | set(d.my_label))
pe = sum((d.ai_label == c).mean() * (d.my_label == c).mean() for c in cats)
kappa = (po - pe) / (1 - pe) if pe < 1 else float("nan")
print(f"rows compared: {n}")
print(f"agreement: {agree} of {n} = {po:.1%}")
print(f"Cohen's kappa: {kappa:.2f}")
print("AI label counts:", d.ai_label.value_counts().to_dict())
print("My label counts:", d.my_label.value_counts().to_dict())
print("\nDisagreements:")
for _, r in d[d.ai_label != d.my_label].iterrows():
    print(f"- {r.product_type} | {r.aspect} | AI={r.ai_label} me={r.my_label} | {r.sentence[:150]}")
