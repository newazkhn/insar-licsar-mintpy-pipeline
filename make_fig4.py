#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Figure 4: time series scatter (ts_rms) and retained pixel fraction for each site,
as paired bars grouped by environment.

Reads fig4_data.csv with columns:
    site, environment, ts_rms_mm, retained_fraction
ts_rms_mm is already filled from Table 1. Fill retained_fraction (fraction of
pixels above the 0.7 coherence threshold, a value between 0 and 1) from your
pipeline metric files, then run. Blank cells are left empty in the plot.

Dependencies: matplotlib only.
"""
import csv
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

GROUP_ORDER = ["hyper_arid", "arid_semiarid", "savanna", "temperate_urban", "tropical"]
GROUP_LABEL = {
    "hyper_arid": "Hyper arid desert",
    "arid_semiarid": "Arid and semi arid",
    "savanna": "Savanna and rift",
    "temperate_urban": "Temperate and urban",
    "tropical": "Tropical rainforest",
}
GROUP_BAND = {  # faint background band colour per environment
    "hyper_arid": "#F6E7D2",
    "arid_semiarid": "#EEE0D3",
    "savanna": "#F5DED4",
    "temperate_urban": "#DCE6F0",
    "tropical": "#D8ECE0",
}
C_TSRMS = "#B5451B"     # ts_rms bars (left axis)
C_FRAC  = "#2C5E8A"     # retained fraction bars (right axis)

def fnum(s):
    s = (s or "").strip()
    if s == "":
        return math.nan
    try:
        return float(s)
    except ValueError:
        return math.nan

rows = []
with open("fig4_data.csv", newline="") as fh:
    for r in csv.DictReader(fh):
        rows.append((r["site"], r["environment"],
                     fnum(r["ts_rms_mm"]), fnum(r["retained_fraction"])))

# order by environment group, then by descending ts_rms within group
order_key = {g: i for i, g in enumerate(GROUP_ORDER)}
rows.sort(key=lambda x: (order_key.get(x[1], 99),
                         -(x[2] if not math.isnan(x[2]) else -1)))

names = [r[0] for r in rows]
envs  = [r[1] for r in rows]
tsr   = [r[2] for r in rows]
frac  = [r[3] for r in rows]
x = list(range(len(rows)))
w = 0.4

fig, ax = plt.subplots(figsize=(12.5, 6.6))
ax2 = ax.twinx()

# environment background bands + group labels
i = 0
while i < len(envs):
    j = i
    while j + 1 < len(envs) and envs[j + 1] == envs[i]:
        j += 1
    ax.axvspan(i - 0.5, j + 0.5, color=GROUP_BAND.get(envs[i], "#EEEEEE"),
               alpha=0.55, zorder=0)
    ax.text((i + j) / 2, 1.02, GROUP_LABEL.get(envs[i], envs[i]),
            transform=ax.get_xaxis_transform(), ha="center", va="bottom",
            fontsize=9.5, color="#444444", fontweight="bold")
    i = j + 1

b1 = ax.bar([xi - w/2 for xi in x], tsr, width=w, color=C_TSRMS,
            edgecolor="#333", linewidth=0.5, zorder=3, label="Time series scatter (ts_rms)")
b2 = ax2.bar([xi + w/2 for xi in x], frac, width=w, color=C_FRAC,
             edgecolor="#333", linewidth=0.5, zorder=3, label="Retained pixel fraction")

ax.set_ylabel("Time series scatter, ts_rms (mm)", fontsize=11, color=C_TSRMS)
ax.tick_params(axis="y", labelcolor=C_TSRMS, labelsize=9.5)
ax2.set_ylabel("Retained pixel fraction (coherence above 0.7)", fontsize=11, color=C_FRAC)
ax2.tick_params(axis="y", labelcolor=C_FRAC, labelsize=9.5)
ax2.set_ylim(0, 1.0)

ax.set_xticks(x)
ax.set_xticklabels(names, rotation=40, ha="right", fontsize=10)
ax.set_xlim(-0.5, len(rows) - 0.5)
ax.set_axisbelow(True)
ax.grid(axis="y", color="#E8E8E8", linewidth=0.6, zorder=0)
for sp in ("top",):
    ax.spines[sp].set_visible(False); ax2.spines[sp].set_visible(False)

leg = ax.legend(handles=[Patch(facecolor=C_TSRMS, edgecolor="#333", label="Time series scatter (ts_rms), left axis"),
                         Patch(facecolor=C_FRAC, edgecolor="#333", label="Retained pixel fraction, right axis")],
                loc="upper right", fontsize=9.5, frameon=True, framealpha=0.96,
                edgecolor="#CCCCCC")
leg.get_frame().set_linewidth(0.6)

plt.subplots_adjust(left=0.07, right=0.93, top=0.92, bottom=0.16)
for ext, dpi in [("pdf", None), ("svg", None), ("png", 300)]:
    fig.savefig(f"Figure4_tsrms_retained.{ext}", bbox_inches="tight",
                **({} if dpi is None else {"dpi": dpi}))
print("Figure 4 written: Figure4_tsrms_retained.pdf / .svg / .png")
miss = [n for n, f in zip(names, frac) if math.isnan(f)]
if miss:
    print("NOTE: retained_fraction still blank for:", ", ".join(miss))
