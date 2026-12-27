import csv, random, collections
D = r"C:\electronics_project\clean"
groups = collections.defaultdict(list)
for name in ("aspect_check_v2.csv", "aspect_check_new.csv"):
    txt = open(rf"{D}\{name}", encoding="utf-8-sig").read().splitlines()
    for r in list(csv.reader(txt))[1:]:
        if len(r) >= 3:
            groups[(r[0], r[1])].append(r[:3])
random.seed(1)
rows = []
for k in sorted(groups):
    rows += random.sample(groups[k], min(4, len(groups[k])))
with open(rf"{D}\aspect_labeling.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["product_type", "aspect", "sentence", "correct (1/0)"])
    w.writerows(rows)
print("rows:", len(rows), "aspects:", len(groups))

