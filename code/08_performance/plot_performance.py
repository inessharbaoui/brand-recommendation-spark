import pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = r"C:\electronics_project"
d = pd.read_csv(rf"{BASE}\results\logs\runtime_measurements.csv", header=None,
                names=["pc", "cores", "frac", "parts", "r1", "r2", "mean"])
d = d[d["r2"] < 1000]                      # drop the run where the PC slept

# 1. Speedup vs cores
c = d[(d.frac == 1.0) & (d.parts == 32)].groupby("cores")["mean"].mean()
sp = c.loc[1] / c
fig, ax = plt.subplots(figsize=(6, 4))
ax.plot(c.index, sp, "o-", label="measured")
ax.plot(c.index, c.index, "--", color="gray", label="ideal")
for k, v in sp.items():
    ax.annotate(f"{v:.1f}x ({v / k:.0%})", (k, v), textcoords="offset points", xytext=(-10, 10))
ax.set_xlim(0.5, 9); ax.set_xlabel("cores (local[n])"); ax.set_ylabel("speedup vs 1 core")
ax.set_title("Speedup and efficiency"); ax.legend(); fig.tight_layout()
fig.savefig(rf"{BASE}\results\figures\speedup.png", dpi=200)

# 2. Runtime vs data size
s = d[(d.cores == 8) & (d.parts == 32)].groupby("frac")["mean"].agg(["mean", "min", "max"])
fig, ax = plt.subplots(figsize=(6, 4))
ax.errorbar(s.index * 100, s["mean"], yerr=[s["mean"] - s["min"], s["max"] - s["mean"]],
            fmt="o-", capsize=4)
ax.set_xlabel("share of data (%)"); ax.set_ylabel("seconds")
ax.set_title("Runtime grows linearly with data"); fig.tight_layout()
fig.savefig(rf"{BASE}\results\figures\data_size.png", dpi=200)

# 3. Runtime vs shuffle partitions
p = d[(d.cores == 8) & (d.frac == 1.0)].groupby("parts")["mean"].agg(["mean", "min", "max"])
fig, ax = plt.subplots(figsize=(6, 4))
ax.errorbar(range(len(p)), p["mean"], yerr=[p["mean"] - p["min"], p["max"] - p["mean"]],
            fmt="o", capsize=4)
ax.set_xticks(range(len(p))); ax.set_xticklabels(p.index)
ax.set_ylim(0, 100)
ax.set_xlabel("shuffle partitions"); ax.set_ylabel("seconds")
ax.set_title("Partitions: no measurable effect"); fig.tight_layout()
fig.savefig(rf"{BASE}\results\figures\partitions.png", dpi=200)
print(c.round(1).to_dict(), "\n", s.round(1), "\n", p.round(1))

