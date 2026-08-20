#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Figure 5: time series scatter before and after the ERA5 correction, for the
sites where the correction was tested. Paired bars per site, with the percent
change labelled and coloured green for improvement, red for degradation.

Reads fig5_data.csv with columns:
    site, ts_rms_no_era5, ts_rms_era5   (both in mm)

The provided values were reconstructed from the Table 1 baseline and the
reported ERA5 effect percentages. Replace them with the true before and after
ts_rms from your ERA5 and no ERA5 metric files if they differ.

Dependencies: matplotlib only.
"""
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

C_BEFORE = "#9AA6B2"   # no ERA5 (baseline)
C_BETTER = "#2F8F5B"   # ERA5 improved
C_WORSE  = "#B5451B"   # ERA5 degraded

rows = []
with open("fig5_data.csv", newline="") as fh:
    for r in csv.DictReader(fh):
        rows.append((r["site"], float(r["ts_rms_no_era5"]), float(r["ts_rms_era5"])))

# order by percent change (improvement first, then increasing degradation)
def pct(b, a): return (a - b) / b * 100.0
rows.sort(key=lambda r: pct(r[1], r[2]))

names  = [r[0] for r in rows]
before = [r[1] for r in rows]
after  = [r[2] for r in rows]
x = list(range(len(rows)))
w = 0.38

fig, ax = plt.subplots(figsize=(9.5, 6.2))
ax.bar([xi - w/2 for xi in x], before, width=w, color=C_BEFORE,
       edgecolor="#333", linewidth=0.5, zorder=3, label="No ERA5 correction")
after_colors = [C_BETTER if a < b else C_WORSE for b, a in zip(before, after)]
ax.bar([xi + w/2 for xi in x], after, width=w, color=after_colors,
       edgecolor="#333", linewidth=0.5, zorder=3)

# percent-change labels above each pair
ymax = max(max(before), max(after))
for xi, b, a in zip(x, before, after):
    p = pct(b, a)
    col = C_BETTER if a < b else C_WORSE
    sign = "" if p < 0 else "+"
    ax.text(xi, max(a, b) + ymax * 0.02, f"{sign}{p:.0f}%",
            ha="center", va="bottom", fontsize=10, fontweight="bold", color=col)

ax.set_xticks(x)
ax.set_xticklabels(names, fontsize=11)
ax.set_ylabel("Time series scatter, ts_rms (mm)", fontsize=11)
ax.set_ylim(0, ymax * 1.16)
ax.set_axisbelow(True)
ax.grid(axis="y", color="#EAEAEA", linewidth=0.6, zorder=0)
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)

legend_items = [
    Patch(facecolor=C_BEFORE, edgecolor="#333", label="No ERA5 correction"),
    Patch(facecolor=C_BETTER, edgecolor="#333", label="With ERA5, result improved"),
    Patch(facecolor=C_WORSE, edgecolor="#333", label="With ERA5, result degraded"),
]
leg = ax.legend(handles=legend_items, loc="upper left", fontsize=9.5,
                frameon=True, framealpha=0.96, edgecolor="#CCCCCC")
leg.get_frame().set_linewidth(0.6)

plt.subplots_adjust(left=0.10, right=0.98, top=0.97, bottom=0.09)
for ext, dpi in [("pdf", None), ("svg", None), ("png", 300)]:
    fig.savefig(f"Figure5_era5_before_after.{ext}", bbox_inches="tight",
                **({} if dpi is None else {"dpi": dpi}))
print("Figure 5 written: Figure5_era5_before_after.pdf / .svg / .png")
