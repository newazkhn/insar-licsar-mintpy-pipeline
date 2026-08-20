#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Figure 7: Tokyo validation, two panels.
  (a) InSAR line of sight velocity against GNSS line of sight velocity, for the
      retained stations (de meaned so the arbitrary InSAR reference is removed).
  (b) Double difference error against station separation, showing that the error
      does not fall for nearby pairs, which indicates short scale noise.

Reads (from the tokyo folder):
  tokyo_gnss_stations.csv : site, lat, lon, gnss_los_mmyr, insar_ERA5_mmyr, insar_noERA5_mmyr
  tokyo_gnss_pairs.csv    : i, j, dist_km, dd_insar_ERA5, dd_gnss, resid_ERA5, dd_insar_noERA5, resid_noERA5

Dependencies: matplotlib, numpy.
"""
import csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

STATIONS = "tokyo_gnss_stations.csv"
PAIRS    = "tokyo_gnss_pairs.csv"
C_PT   = "#35618E"
C_LINE = "#B5451B"

# ---- panel (a) data ----
g, ins = [], []
with open(STATIONS, newline="") as fh:
    for r in csv.DictReader(fh):
        try:
            gv = float(r["gnss_los_mmyr"]); iv = float(r["insar_ERA5_mmyr"])
        except (ValueError, KeyError):
            continue
        if np.isfinite(gv) and np.isfinite(iv):
            g.append(gv); ins.append(iv)
g = np.array(g); ins = np.array(ins)
gc, ic = g - g.mean(), ins - ins.mean()          # de mean (remove InSAR datum)
rmse = float(np.sqrt(np.mean((ic - gc) ** 2)))
corr = float(np.corrcoef(g, ins)[0, 1]) if g.size > 2 else np.nan
n_sta = g.size

# ---- panel (b) data ----
dist, resid = [], []
with open(PAIRS, newline="") as fh:
    for r in csv.DictReader(fh):
        try:
            d = float(r["dist_km"]); rr = float(r["resid_ERA5"])
        except (ValueError, KeyError):
            continue
        if np.isfinite(d) and np.isfinite(rr):
            dist.append(d); resid.append(abs(rr))
dist = np.array(dist); resid = np.array(resid)

# binned mean of |double difference residual| vs distance
if dist.size:
    edges = np.linspace(0, 50, 11)
    centers = 0.5 * (edges[:-1] + edges[1:])
    bmean = np.full(centers.size, np.nan)
    for k in range(centers.size):
        m = (dist >= edges[k]) & (dist < edges[k + 1])
        if m.sum() >= 3:
            bmean[k] = resid[m].mean()

fig, (axA, axB) = plt.subplots(1, 2, figsize=(12.4, 5.6))

# ---- panel (a): scatter InSAR vs GNSS (de meaned) ----
axA.axhline(0, color="#CCCCCC", lw=0.8, zorder=0)
axA.axvline(0, color="#CCCCCC", lw=0.8, zorder=0)
lim = max(8, np.ceil(max(np.abs(gc).max(), np.abs(ic).max()) / 5) * 5)
axA.plot([-lim, lim], [-lim, lim], color="#999999", lw=1.0,
         linestyle=(0, (4, 3)), zorder=1, label="One to one")
axA.scatter(gc, ic, s=34, color=C_PT, edgecolor="#20364A", linewidth=0.4,
            alpha=0.85, zorder=3)
axA.set_xlim(-lim, lim); axA.set_ylim(-lim, lim); axA.set_aspect("equal")
axA.set_xlabel("GNSS line of sight velocity (mm per year, de meaned)", fontsize=10.5)
axA.set_ylabel("InSAR line of sight velocity (mm per year, de meaned)", fontsize=10.5)
axA.set_title("(a) InSAR against GNSS at Tokyo", fontsize=12, fontweight="bold")
axA.text(0.04, 0.96,
         f"n = {n_sta} stations\ncorrelation = {corr:+.2f}\nRMSE = {rmse:.1f} mm per year",
         transform=axA.transAxes, va="top", ha="left", fontsize=10,
         bbox=dict(boxstyle="round,pad=0.4", facecolor="white",
                   edgecolor="#CCCCCC", alpha=0.95))
axA.legend(loc="lower right", fontsize=9, frameon=False)
for sp in ("top", "right"):
    axA.spines[sp].set_visible(False)

# ---- panel (b): double difference residual vs separation ----
axB.scatter(dist, resid, s=16, color=C_PT, edgecolor="none", alpha=0.35, zorder=2,
            label="Station pairs")
if dist.size and np.isfinite(bmean).any():
    axB.plot(centers, bmean, color=C_LINE, lw=2.2, marker="o", markersize=5,
             zorder=4, label="Binned mean")
axB.set_xlim(0, 50)
axB.set_ylim(0, np.percentile(resid, 98) * 1.05 if resid.size else 1)
axB.set_xlabel("Station separation (km)", fontsize=10.5)
axB.set_ylabel("Double difference error (mm per year)", fontsize=10.5)
axB.set_title("(b) Double difference error against distance", fontsize=12, fontweight="bold")
axB.grid(color="#EEEEEE", lw=0.6, zorder=0)
axB.legend(loc="upper right", fontsize=9, frameon=True, framealpha=0.95,
           edgecolor="#CCCCCC")
for sp in ("top", "right"):
    axB.spines[sp].set_visible(False)

plt.subplots_adjust(left=0.08, right=0.98, top=0.92, bottom=0.12, wspace=0.28)
for ext, dpi in [("pdf", None), ("svg", None), ("png", 300)]:
    fig.savefig(f"Figure7_tokyo_validation.{ext}", bbox_inches="tight",
                **({} if dpi is None else {"dpi": dpi}))
print(f"Figure 7 written. n={n_sta}, corr={corr:+.2f}, RMSE={rmse:.1f} mm/yr, pairs={dist.size}")
