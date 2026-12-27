import re, shutil
D = r"C:\electronics_project\code"
for f in ["aspects_dict.py", "aspects_dict_more.py", "aspects_run.py"]:
    shutil.copy(rf"{D}\{f}", rf"{D}\{f}.bak")

def rd(f): return open(rf"{D}\{f}", encoding="utf-8").read()
def wr(f, s): open(rf"{D}\{f}", "w", encoding="utf-8").write(s)

# 1. dict file: broke/broken, pair
a = rd("aspects_dict.py")
assert '"broke", "broken",' in a
a = a.replace('"broke", "broken",',
  '"broke after", "broke within", "broke down", "broken after", "broken within", "arrived broken", "came broken",')
a, n1 = re.subn(r'"pairing", "pair", "paired"', '"pairing", "paired"', a)
wr("aspects_dict.py", a)

# 2. more file: pair, external_components speed
m = rd("aspects_dict_more.py")
m, n2 = re.subn(r'"pairing", "pair", "paired"', '"pairing", "paired"', m)
m, n3 = re.subn(r'("external_components": \{\s*"speed": )\[.*?\]',
  r'\1["transfer", "transfer speed", "usb 3", "read speed", "write speed", "mb/s", "burn speed"]',
  m, count=1, flags=re.S)
wr("aspects_dict_more.py", m)

# 3. run file: exclusion rules
r = rd("aspects_run.py")
old1 = "ALL = {**SPECIFIC, **MORE}"
old2 = '.withColumn("aspect", F.explode("aspects"))'
assert old1 in r and old2 in r
r = r.replace(old1, old1 + '''
EXCLUDE = [(("durability",), r"\\b(battery|batteries|charger|charge|charging)\\b"),
           (("speed", "performance"), r"\\b(delivery|shipping|shipped|arrived|fan speed)\\b")]
def keep_expr():
    cond = F.lit(True)
    for asps, pat in EXCLUDE:
        cond = cond & ~(F.col("aspect").isin(list(asps)) & F.col("s_low").rlike(pat))
    return cond''')
r = r.replace(old2, old2 + "\n               .filter(keep_expr())")
wr("aspects_run.py", r)

print("pair replaced in dict/more:", n1, n2, "| external speed list replaced:", n3)
