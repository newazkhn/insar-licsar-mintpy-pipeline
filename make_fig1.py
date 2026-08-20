#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Figure 1: automated pipeline flowchart, compact single-column layout."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import textwrap

STAGES = [
    dict(title="Stage 1   Data acquisition from the JASMIN archive",
         head="#33608F", fill="#E8EFF7", edge="#33608F",
         steps=["Discover the LiCSAR frame on JASMIN and list the available interferograms",
                "Filter by date and temporal baseline, then download phase, coherence, and geometry"]),
    dict(title="Stage 2   Time series processing with MintPy",
         head="#3F7D5E", fill="#E7F1EA", edge="#3F7D5E",
         steps=["Build the interferogram network and run the small baseline inversion",
                "Select a reference point, remove long wavelength ramps, and form the time series"]),
    dict(title="Stage 3   Atmospheric correction with ERA5 through PyAPS3",
         head="#B07A2E", fill="#F7EFE0", edge="#B07A2E",
         steps=["Download the ERA5 reanalysis and estimate the tropospheric delay",
                "Subtract the delay to form an ERA5 corrected time series"]),
    dict(title="Stage 4   Velocity and standardised quality measures",
         head="#5E5088", fill="#ECE8F3", edge="#5E5088",
         steps=["Estimate velocity with annual and semi annual terms, then mask on temporal coherence",
                "Compute standardised metrics: median coherence, temporal coherence, ts_rms, retained fraction",
                "Validate against GNSS in the radar line of sight"]),
]

CX = 50.0
HEAD_W, BOX_W = 90.0, 82.0
HEAD_H, BASE_BOX_H, LINE_H = 5.2, 5.4, 3.0
GAP_IN, GAP_STAGE, TOP_M, BOT_M = 2.4, 4.2, 3.0, 6.0
WRAP = 62

def wrap(s):
    return "\n".join(textwrap.wrap(s, WRAP))

for s in STAGES:
    s["wrapped"] = [wrap(t) for t in s["steps"]]
    s["heights"] = [BASE_BOX_H + (t.count("\n")) * LINE_H for t in s["wrapped"]]

def total_height():
    h = TOP_M
    for s in STAGES:
        h += HEAD_H + GAP_IN
        for i, bh in enumerate(s["heights"]):
            h += bh + (GAP_IN if i < len(s["heights"]) - 1 else 0)
        h += GAP_STAGE
    return h - GAP_STAGE + BOT_M

H = total_height()
fig_w, fig_h = 8.0, 10.6
fig, ax = plt.subplots(figsize=(fig_w, fig_h))
ax.set_xlim(0, 100); ax.set_ylim(0, H); ax.axis("off"); ax.invert_yaxis()
MA = (H / fig_h) / (100.0 / fig_w)   # keep rounded corners circular

def rounded(y_top, w, h, fill, edge, lw=1.3, r=1.2):
    ax.add_patch(FancyBboxPatch((CX - w/2, y_top), w, h,
                 boxstyle=f"round,pad=0,rounding_size={r}", mutation_aspect=MA,
                 linewidth=lw, edgecolor=edge, facecolor=fill, zorder=2))

def arrow(y0, y1, color="#555"):
    ax.add_patch(FancyArrowPatch((CX, y0), (CX, y1), arrowstyle="-|>",
                 mutation_scale=13, linewidth=1.5, color=color, zorder=1))

y = TOP_M; prev_bottom = None
for s in STAGES:
    if prev_bottom is not None:
        arrow(prev_bottom, y, color="#333")
    rounded(y, HEAD_W, HEAD_H, s["head"], s["head"], lw=0, r=1.4)
    ax.text(CX, y + HEAD_H/2, s["title"], ha="center", va="center",
            fontsize=12, fontweight="bold", color="white", zorder=3)
    y += HEAD_H + GAP_IN
    for i, txt in enumerate(s["wrapped"]):
        bh = s["heights"][i]
        rounded(y, BOX_W, bh, s["fill"], s["edge"], lw=1.3, r=1.1)
        ax.text(CX, y + bh/2, txt, ha="center", va="center",
                fontsize=10.6, color="#1b1b1b", zorder=3, linespacing=1.2)
        bottom = y + bh; y = bottom
        if i < len(s["wrapped"]) - 1:
            arrow(bottom, bottom + GAP_IN); y += GAP_IN
    prev_bottom = y; y += GAP_STAGE

plt.subplots_adjust(left=0.02, right=0.98, top=0.985, bottom=0.015)
for ext, dpi in [("pdf", None), ("svg", None), ("png", 300)]:
    fig.savefig(f"Figure1_pipeline.{ext}", bbox_inches="tight",
                **({} if dpi is None else {"dpi": dpi}))
print("Figure 1 written: Figure1_pipeline.pdf / .svg / .png")