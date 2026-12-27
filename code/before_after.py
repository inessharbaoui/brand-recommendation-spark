import re, pandas as pd
from aspects_dict import COMMON, SPECIFIC
from aspects_dict_more import MORE
ALL = {**SPECIFIC, **MORE}
EXCL = [(("durability",), r"\b(battery|batteries|charger|charge|charging)\b"),
        (("speed", "performance"), r"\b(delivery|shipping|shipped|arrived|fan speed)\b")]
d = pd.read_csv(r"C:\electronics_project\clean\aspect_labeling.csv", encoding="utf-8-sig")
c = d.columns[3]
d[c] = d[c].astype(float)
def still(r):
    kws = {**COMMON, **ALL[r.product_type]}[r.aspect]
    s = str(r.sentence).lower()
    if not re.search(r"\b(" + "|".join(re.escape(k) for k in kws) + r")\b", s):
        return False
    return not any(r.aspect in a and re.search(p, s) for a, p in EXCL)
d["kept"] = d.apply(still, axis=1)
k = d[d.kept]
print("before: rows", len(d), "| precision", round(d[c].mean(), 3))
print("removed:", int((~d.kept).sum()), "| of which labeled 0:", int(((~d.kept) & (d[c] == 0)).sum()),
      "| labeled 1:", int(((~d.kept) & (d[c] == 1)).sum()))
print("after : rows", len(k), "| precision", round(k[c].mean(), 3))
