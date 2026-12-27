import sys, os, pandas as pd
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
kind = sys.argv[1]
C = r"C:\electronics_project\clean"
if kind == "aspect":
    src, out = "aspect_check_mine.csv", "aspect_check_done.csv"
    valid = {"1": "1", "0": "0"}
    ask = "Is the sentence about this topic?  1 = yes, 0 = no"
else:
    src, out = "sentiment_check_mine.csv", "sentiment_check_done.csv"
    valid = {"p": "pos", "n": "neg", "u": "neu"}
    ask = "Feeling toward this topic?  p = positive, n = negative, u = neutral"
d = pd.read_csv(rf"{C}\{src}", encoding="utf-8-sig", dtype=str)
done = {}
if os.path.exists(rf"{C}\{out}"):
    o = pd.read_csv(rf"{C}\{out}", encoding="utf-8-sig", dtype=str)
    done = dict(zip(o["row"], o["label"]))
def save():
    pd.DataFrame({"row": list(done.keys()), "label": list(done.values())}).to_csv(
        rf"{C}\{out}", index=False, encoding="utf-8-sig")
total = len(d)
for i in range(total):
    row = str(d.iloc[i, 0])
    if row in done:
        continue
    print("\n" + "-" * 60)
    print(f"[{len(done) + 1} of {total}]  type: {d.iloc[i, 1]}  |  topic: {d.iloc[i, 2]}")
    print(d.iloc[i, 3])
    while True:
        a = input(ask + "  (q = quit): ").strip().lower()
        if a == "q":
            save(); print("Saved. Run the same command later to continue."); sys.exit()
        if a in valid:
            done[row] = valid[a]; save(); break
        print("Please type one of:", ", ".join(valid))
print("\nFinished:", len(done), "of", total, "labeled. File:", out)
