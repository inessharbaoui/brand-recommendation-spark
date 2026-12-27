import csv, sys, collections
path = sys.argv[1]
txt = open(path, encoding="utf-8-sig").read().splitlines()
delim = ";" if txt[0].count(";") > txt[0].count(",") else ","
rows = list(csv.reader(txt, delimiter=delim))[1:]
ok, n, bad = collections.Counter(), collections.Counter(), collections.defaultdict(list)
for r in rows:
    if len(r) < 4 or r[3].strip() not in ("0", "1"):
        continue
    k = (r[0], r[1]); n[k] += 1; ok[k] += int(r[3].strip())
    if r[3].strip() == "0":
        bad[k].append(r[2])
print("labeled rows:", sum(n.values()), "of", len(rows))
for k in sorted(n, key=lambda k: ok[k] / n[k]):
    p = 100 * ok[k] / n[k]
    print(f"{k[0]:20s} {k[1]:20s} {ok[k]:>2}/{n[k]:<2} = {p:.0f}%")
    if p < 80:
        for s in bad[k][:3]:
            print("      wrong:", s[:140])
print(f"overall: {100*sum(ok.values())/max(sum(n.values()),1):.0f}%")
