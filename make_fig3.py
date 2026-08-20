#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Figure 3: coherence spectrum across the fifteen sites, ranked from highest to
lowest median coherence, bars coloured by environment type. Values are from
Table 1. Dependencies: matplotlib only.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

# environment groups (same colours as the study area map, Figure 2)
GROUPS = {
    "hyper_arid":      ("Hyper arid desert",   "#D6892B"),
    "arid_semiarid":   ("Arid and semi arid",  "#9B5B33"),
    "savanna":         ("Savanna and rift",    "#C4562C"),
    "temperate_urban": ("Temperate and urban", "#35618E"),
    "tropical":        ("Tropical rainforest", "#2F8F5B"),
}

# name, median coherence, environment group  (already highest -> lowest)
DATA = [
    ("Sahara",       0.863, "hyper_arid"),
    ("Atacama",      0.847, "hyper_arid"),
    ("Saudi Arabia", 0.737, "hyper_arid"),
    ("Syria",        0.714, "arid_semiarid"),
    ("Iran",         0.518, "arid_semiarid"),
    ("Gobi",         0.463, "arid_semiarid"),
    ("East Africa",  0.443, "savanna"),
    ("London",       0.275, "temperate_urban"),
    ("New York",     0.216, "temperate_urban"),
    ("Tianshan",     0.180, "arid_semiarid"),
    ("Erfurt",       0.161, "temperate_urban"),
    ("Dhaka",        0.157, "temperate_urban"),
    ("Melbourne",    0.153, "temperate_urban"),
    ("Tokyo",        0.063, "temperate_urban"),
    ("Amazon",       0.047, "tropical"),
]

# sort defensively (highest at top)
DATA = sorted(DATA, key=lambda d: d[1], reverse=True)
names  = [d[0] for d in DATA]
vals   = [d[1] for d in DATA]
colors = [GROUPS[d[2]][1] for d in DATA]

fig, ax = plt.subplots(figsize=(9, 7.6))
y = range(len(DATA))
ax.barh(y, vals, color=colors, edgecolor="#333333", linewidth=0.6, zorder=3)

ax.set_yticks(list(y))
ax.set_yticklabels(names, fontsize=10.5)
ax.invert_yaxis()                       # highest coherence at the top
ax.set_xlabel("Median interferometric coherence", fontsize=11)
ax.set_xlim(0, 0.95)
ax.tick_params(axis="x", labelsize=9.5)

# value labels at the end of each bar
for yi, v in zip(y, vals):
    ax.text(v + 0.008, yi, f"{v:.3f}", va="center", ha="left",
            fontsize=9, color="#1b1b1b", zorder=4)

# faint reference lines at the coherence thresholds used for the metrics
for thr in (0.5, 0.7):
    ax.axvline(thr, color="#AAAAAA", linewidth=0.9, linestyle=(0, (2, 2)), zorder=1)
    ax.text(thr, -0.7, f"coherence {thr:.1f}", ha="center", va="bottom",
            fontsize=8.3, color="#888888")

ax.grid(axis="x", color="#EAEAEA", linewidth=0.6, zorder=0)
for spine in ("top", "right"):
    ax.spines[spine].set_visible(False)

# legend by environment type (only groups that appear)
present = []
for key, (label, color) in GROUPS.items():
    if any(d[2] == key for d in DATA):
        present.append(Patch(facecolor=color, edgecolor="#333333", label=label))
leg = ax.legend(handles=present, title="Environment type", loc="lower right",
                fontsize=9.5, title_fontsize=10, frameon=True, framealpha=0.95,
                edgecolor="#CCCCCC")
leg.get_frame().set_linewidth(0.6)

plt.subplots_adjust(left=0.16, right=0.98, top=0.98, bottom=0.08)
for ext, dpi in [("pdf", None), ("svg", None), ("png", 300)]:
    fig.savefig(f"Figure3_coherence_spectrum.{ext}", bbox_inches="tight",
                **({} if dpi is None else {"dpi": dpi}))
print("Figure 3 written: Figure3_coherence_spectrum.pdf / .svg / .png")
