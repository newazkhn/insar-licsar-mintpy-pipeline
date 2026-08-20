#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Figure 2: world study area map of the fifteen InSAR sites, coloured by environment.

Dependencies: matplotlib only. Country outlines are downloaded once (Natural Earth
110m, from a public GitHub mirror) and cached locally as world_countries.geojson,
so the script needs internet only on the first run.
"""
import os
import json
import urllib.request
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MplPolygon
from matplotlib.collections import PatchCollection
import matplotlib.patheffects as pe

# --------------------------------------------------------------------------- #
# 1. World country outlines (download once, then cache)
# --------------------------------------------------------------------------- #
GEOJSON_URL = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/"
               "master/geojson/ne_110m_admin_0_countries.geojson")
CACHE = "world_countries.geojson"

if not os.path.isfile(CACHE):
    print("Downloading country outlines (first run only) ...")
    urllib.request.urlretrieve(GEOJSON_URL, CACHE)

with open(CACHE, "r", encoding="utf-8") as fh:
    world = json.load(fh)

def iter_polys(geom):
    """Yield lists of (lon, lat) rings for Polygon / MultiPolygon geometries."""
    if geom["type"] == "Polygon":
        for ring in geom["coordinates"]:
            yield ring
    elif geom["type"] == "MultiPolygon":
        for poly in geom["coordinates"]:
            for ring in poly:
                yield ring

# --------------------------------------------------------------------------- #
# 2. Study sites: name, lat, lon, environment group, and label offset
#    offset = (dlon, dlat, horizontal-align)
# --------------------------------------------------------------------------- #
GROUPS = {
    "hyper_arid":      ("Hyper arid desert", "#D6892B"),
    "arid_semiarid":   ("Arid and semi arid", "#9B5B33"),
    "savanna":         ("Savanna and rift",  "#C4562C"),
    "temperate_urban": ("Temperate and urban", "#35618E"),
    "tropical":        ("Tropical rainforest", "#2F8F5B"),
}

SITES = [
    # name,          lat,     lon,     group,             (dlon, dlat, ha)
    ("Sahara",        30.00,    2.70, "hyper_arid",      ( 3,  3, "left")),
    ("Atacama",      -23.50,  -68.50, "hyper_arid",      (-3,  0, "right")),
    ("Saudi Arabia",  28.00,   37.00, "hyper_arid",      ( 2, -4, "left")),
    ("Syria",         35.00,   38.00, "arid_semiarid",   (-3,  3, "right")),
    ("Iran",          33.00,   48.00, "arid_semiarid",   ( 3,  1, "left")),
    ("Gobi",          45.20,  109.00, "arid_semiarid",   ( 3,  2, "left")),
    ("Tianshan",      42.17,   82.14, "arid_semiarid",   (-3,  3, "right")),
    ("East Africa",   -3.00,   36.00, "savanna",         ( 3, -2, "left")),
    ("London",        51.52,   -0.10, "temperate_urban", (-3,  2, "right")),
    ("New York",      40.71,  -74.01, "temperate_urban", (-3, -1, "right")),
    ("Erfurt",        51.00,   11.00, "temperate_urban", ( 3,  4, "left")),
    ("Melbourne",    -37.80,  144.90, "temperate_urban", ( 3, -2, "left")),
    ("Tokyo",         35.68,  139.69, "temperate_urban", ( 3,  1, "left")),
    ("Dhaka",         23.80,   90.40, "temperate_urban", ( 3, -3, "left")),
    ("Amazon",        -3.10,  -60.02, "tropical",        (-3,  0, "right")),
]

# --------------------------------------------------------------------------- #
# 3. Draw
# --------------------------------------------------------------------------- #
fig, ax = plt.subplots(figsize=(13, 6.6))

patches = []
for feat in world["features"]:
    for ring in iter_polys(feat["geometry"]):
        patches.append(MplPolygon(ring, closed=True))
ax.add_collection(PatchCollection(patches, facecolor="#ECECE7",
                                  edgecolor="#FFFFFF", linewidths=0.4, zorder=1))

# plot sites grouped so the legend has one entry per environment
for key, (label, color) in GROUPS.items():
    lons = [s[2] for s in SITES if s[3] == key]
    lats = [s[1] for s in SITES if s[3] == key]
    ax.scatter(lons, lats, s=95, color=color, edgecolor="#222222",
               linewidth=0.7, zorder=3, label=label)

# labels with a white halo for legibility
for name, lat, lon, key, (dlon, dlat, ha) in SITES:
    ax.text(lon + dlon, lat + dlat, name, fontsize=9.5, ha=ha, va="center",
            color="#1b1b1b", zorder=4,
            path_effects=[pe.withStroke(linewidth=2.4, foreground="white")])

ax.set_xlim(-100, 165)
ax.set_ylim(-50, 76)
ax.set_aspect("equal")
ax.set_xlabel("Longitude (degrees)", fontsize=10)
ax.set_ylabel("Latitude (degrees)", fontsize=10)
ax.tick_params(labelsize=9)
for spine in ["top", "right"]:
    ax.spines[spine].set_visible(False)
ax.grid(True, color="#DDDDDD", linewidth=0.5, zorder=0)

leg = ax.legend(title="Environment type", loc="center left",
                bbox_to_anchor=(1.01, 0.5), fontsize=9,
                title_fontsize=10, frameon=True, framealpha=0.95,
                edgecolor="#CCCCCC", scatterpoints=1)
leg.get_frame().set_linewidth(0.6)

plt.subplots_adjust(left=0.05, right=0.86, top=0.99, bottom=0.09)
for ext, dpi in [("pdf", None), ("svg", None), ("png", 300)]:
    fig.savefig(f"Figure2_study_area.{ext}", bbox_inches="tight",
                **({} if dpi is None else {"dpi": dpi}))
print("Figure 2 written: Figure2_study_area.pdf / .svg / .png")
