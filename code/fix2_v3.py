p = r"C:\electronics_project\code\dashboard_v3.py"
lines = open(p, encoding="utf-8-sig").read().split("\n")
first = next(i for i, l in enumerate(lines) if l.strip() == "with t3:")
out = lines[:first + 1]
for l in lines[first + 1:]:
    if l.strip() in ("with t3:", "# ---------- tab 3 ----------"):
        continue
    out.append(l)
open(p, "w", encoding="utf-8").write("\n".join(out))
print("duplicates removed")
