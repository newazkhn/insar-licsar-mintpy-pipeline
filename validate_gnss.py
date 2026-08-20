#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
validate_gnss.py  (Tokyo, robust downloader)
============================================
Validates InSAR LOS velocity against NGL/UNR GNSS and decides whether ERA5
tropospheric correction helps or hurts -- by comparing both solutions to
ground truth instead of to the internal ts_rms metric.

Fixes vs. previous version
--------------------------
MintPy's built-in station downloader (a) tries to grab a per-station plot PNG
that 404s for many GEONET sites, and (b) wraps the .tenv3 data download in a
bare `except:` that fails SILENTLY, so a bad URL leaves no file and no error --
then crashes later at "file not found". This version downloads each .tenv3
directly with an IGS20 -> IGS14 fallback, skips stations that genuinely fail,
caches the projected GNSS LOS velocities to CSV (instant reruns), and lets
MintPy do only the ENU->LOS projection via geometryGeo.h5.

Run from the tokyo folder (needs internet on first run):
    python validate_gnss.py
"""

import os
import sys
import ssl
import urllib.request
import numpy as np
import socket
socket.setdefaulttimeout(300)

# ---- silence MintPy's plot-PNG download (belt-and-suspenders; we pre-fetch data) ----
from mintpy.objects import gnss as _g
def _dload_no_plot(self, overwrite=False, total_tries=5, print_msg=True):
    return self.file            # file is pre-downloaded by this script
_g.GNSS_UNR.dload_site = _dload_no_plot
# -------------------------------------------------------------------------------------

from mintpy.objects import gnss
from mintpy.objects.gnss import GNSS_UNR
from mintpy.utils import readfile, utils as ut

# --------------------------------------------------------------------------- #
# CONFIG
# --------------------------------------------------------------------------- #
TILE_DIR   = r"C:\Users\mahmu\insar\data\tokyo"
VEL_ERA5   = os.path.join(TILE_DIR, "velocity_ERA5.h5")
VEL_NOERA5 = os.path.join(TILE_DIR, "velocity_noERA5.h5")
GEOM_FILE  = os.path.join(TILE_DIR, "inputs", "geometryGeo.h5")
TCOH_FILE  = os.path.join(TILE_DIR, "temporalCoherence.h5")
GNSS_DIR   = os.path.join(TILE_DIR, "GNSS-UNR")
CACHE_CSV  = os.path.join(TILE_DIR, "tokyo_gnss_los_cache.csv")

START_DATE = "20191205"
END_DATE   = "20210727"

MIN_SOLUTIONS  = 200
PAIR_MAX_KM    = 50.0
SAMPLE_HALFWIN = 2
COH_THRESH     = 0.7      # only sample InSAR pixels with temporalCoherence >= this
MAX_ABS_VEL    = 150.0    # mm/yr; reject physically implausible sampled velocities (unwrap errors)
OUT_STATIONS   = os.path.join(TILE_DIR, "tokyo_gnss_stations.csv")
OUT_PAIRS      = os.path.join(TILE_DIR, "tokyo_gnss_pairs.csv")
# --------------------------------------------------------------------------- #

# don't let one weird SSL setup abort everything
try:
    _SSL_CTX = ssl.create_default_context()
except Exception:
    _SSL_CTX = None


def download_tenv3(site, data_dir):
    """Download {site}.tenv3 (IGS20 archive) by streaming to disk. Returns path or None."""
    os.makedirs(data_dir, exist_ok=True)
    out = os.path.join(data_dir, f"{site}.tenv3")
    if os.path.isfile(out) and os.path.getsize(out) > 1000:
        return out
    urls = [
        f"https://geodesy.unr.edu/gps_timeseries/IGS20/tenv3/IGS20/{site}.tenv3",
        f"https://geodesy.unr.edu/gps_timeseries/IGS14/tenv3/IGS14/{site}.tenv3",
    ]
    for url in urls:
        try:
            tmp, _ = urllib.request.urlretrieve(url)   # streams to a temp file, no in-memory read
            if os.path.getsize(tmp) > 1000:
                import shutil
                shutil.move(tmp, out)
                return out
        except Exception:
            continue
    return None


def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi = np.radians(lat2 - lat1)
    dlmb = np.radians(lon2 - lon1)
    a = np.sin(dphi/2)**2 + np.cos(p1)*np.cos(p2)*np.sin(dlmb/2)**2
    return 2 * R * np.arcsin(np.sqrt(a))


def sample_insar_at(lat, lon, vel, tcoh, meta, halfwin=2, coh_thresh=0.7, max_abs=0.150):
    """NaN-aware mean of InSAR velocity over a small window, keeping ONLY pixels
    with temporalCoherence >= coh_thresh. vel/max_abs in native m/yr; returns m/yr or NaN."""
    coord = ut.coordinate(meta)
    try:
        y, x = coord.lalo2yx(lat, lon)
    except Exception:
        return np.nan
    ny, nx = vel.shape
    if not (0 <= y < ny and 0 <= x < nx):
        return np.nan
    y0, y1 = max(0, y - halfwin), min(ny, y + halfwin + 1)
    x0, x1 = max(0, x - halfwin), min(nx, x + halfwin + 1)
    vpatch = vel[y0:y1, x0:x1]
    cpatch = tcoh[y0:y1, x0:x1]
    good = np.isfinite(vpatch) & np.isfinite(cpatch) & (cpatch >= coh_thresh)
    if good.sum() == 0:
        return np.nan
    val = float(np.mean(vpatch[good]))
    if abs(val) > max_abs:          # safety net: residual unwrap-error pixels
        return np.nan
    return val


def metrics_single_diff(insar, gnss_los):
    m = np.isfinite(insar) & np.isfinite(gnss_los)
    i, g = insar[m], gnss_los[m]
    n = i.size
    if n < 2:
        return dict(n=n, rmse=np.nan, bias=np.nan, slope=np.nan, r2=np.nan)
    ic, gc = i - i.mean(), g - g.mean()
    resid = ic - gc
    rmse = float(np.sqrt(np.mean(resid**2)))
    bias = float(np.mean(i - g))
    A = np.vstack([g, np.ones_like(g)]).T
    coef = np.linalg.lstsq(A, i, rcond=None)[0]
    ss_res = np.sum((i - (A @ coef))**2)
    ss_tot = np.sum((i - i.mean())**2)
    r2 = float(1 - ss_res/ss_tot) if ss_tot > 0 else np.nan
    return dict(n=n, rmse=rmse, bias=bias, slope=float(coef[0]), r2=r2)


def metrics_double_diff(lats, lons, insar, gnss_los, max_km=50.0):
    m = np.isfinite(insar) & np.isfinite(gnss_los)
    idx = np.where(m)[0]
    resids, rows = [], []
    for a in range(len(idx)):
        for b in range(a + 1, len(idx)):
            i, j = idx[a], idx[b]
            d = haversine_km(lats[i], lons[i], lats[j], lons[j])
            if d > max_km:
                continue
            dd_i = insar[i] - insar[j]
            dd_g = gnss_los[i] - gnss_los[j]
            r = dd_i - dd_g
            resids.append(r)
            rows.append((i, j, d, dd_i, dd_g, r))
    if not resids:
        return np.nan, 0, rows
    return float(np.sqrt(np.mean(np.array(resids)**2))), len(resids), rows


def load_cache():
    if not os.path.isfile(CACHE_CSV):
        return {}
    out = {}
    with open(CACHE_CSV) as fh:
        next(fh, None)
        for ln in fh:
            p = ln.strip().split(",")
            if len(p) >= 4:
                out[p[0]] = (float(p[1]), float(p[2]), float(p[3]))  # lat, lon, gnss_los mm/yr
    return out


def main():
    for f in (VEL_ERA5, VEL_NOERA5, GEOM_FILE):
        if not os.path.isfile(f):
            sys.exit(f"ERROR: missing required file: {f}")

    vel_era5,  meta = readfile.read(VEL_ERA5,  datasetName='velocity')
    vel_noera5, _   = readfile.read(VEL_NOERA5, datasetName='velocity')
    if not os.path.isfile(TCOH_FILE):
        sys.exit(f"ERROR: missing {TCOH_FILE} (needed for coherence masking).")
    tcoh, _ = readfile.read(TCOH_FILE, datasetName='temporalCoherence')

    SNWE = ut.four_corners(meta)
    print(f"Frame footprint S,N,W,E = {SNWE}")
    site_names, site_lats, site_lons = gnss.search_gnss(
        SNWE, start_date=START_DATE, end_date=END_DATE,
        source='UNR', min_num_solution=MIN_SOLUTIONS, print_msg=True)
    site_names = list(site_names)
    site_lats  = np.asarray(site_lats, float)
    site_lons  = np.asarray(site_lons, float)
    N = len(site_names)
    print(f"\n{N} GNSS sites in frame.")

    # --- GNSS LOS velocity per station (cached) ---
    cache = load_cache()
    gnss_los = np.full(N, np.nan)
    n_dl, n_fail, n_cache = 0, 0, 0
    print("Computing GNSS LOS velocities (IGS20->IGS14 download, then project)...")
    for k, s in enumerate(site_names):
        if s in cache:
            gnss_los[k] = cache[s][2]; n_cache += 1
            continue
        path = download_tenv3(s, GNSS_DIR)
        if path is None:
            n_fail += 1
            continue
        try:
            obj = GNSS_UNR(s, data_dir=GNSS_DIR, version='IGS14')
            obj.file = path
            v, _ = obj.get_los_velocity(GEOM_FILE, start_date=START_DATE,
                                        end_date=END_DATE, print_msg=False)
            gnss_los[k] = float(v) * 1000.0   # m/yr -> mm/yr
            n_dl += 1
        except Exception:
            n_fail += 1
        if (k + 1) % 25 == 0:
            print(f"  {k+1}/{N}  (ok={n_dl+n_cache}, failed={n_fail})")

    # write/update cache
    with open(CACHE_CSV, 'w') as fh:
        fh.write("site,lat,lon,gnss_los_mmyr\n")
        for k, s in enumerate(site_names):
            if np.isfinite(gnss_los[k]):
                fh.write(f"{s},{site_lats[k]:.5f},{site_lons[k]:.5f},{gnss_los[k]:.4f}\n")
    print(f"GNSS LOS ready: {int(np.sum(np.isfinite(gnss_los)))} sites "
          f"(new={n_dl}, cached={n_cache}, failed/skipped={n_fail})")

    # --- sample InSAR velocity at each station (-> mm/yr) ---
    ins_era5   = np.array([sample_insar_at(la, lo, vel_era5,   tcoh, meta, SAMPLE_HALFWIN, COH_THRESH, MAX_ABS_VEL/1000.0)
                           for la, lo in zip(site_lats, site_lons)]) * 1000.0
    ins_noera5 = np.array([sample_insar_at(la, lo, vel_noera5, tcoh, meta, SAMPLE_HALFWIN, COH_THRESH, MAX_ABS_VEL/1000.0)
                           for la, lo in zip(site_lats, site_lons)]) * 1000.0

    with open(OUT_STATIONS, 'w') as fh:
        fh.write("site,lat,lon,gnss_los_mmyr,insar_ERA5_mmyr,insar_noERA5_mmyr\n")
        for k, s in enumerate(site_names):
            fh.write(f"{s},{site_lats[k]:.5f},{site_lons[k]:.5f},"
                     f"{gnss_los[k]:.3f},{ins_era5[k]:.3f},{ins_noera5[k]:.3f}\n")

    n_valid = int(np.sum(np.isfinite(ins_era5) & np.isfinite(gnss_los)))
    print(f"Stations passing coherence gate (temp_coh>={COH_THRESH}) with valid GNSS: {n_valid} / {N}")
    mm = np.isfinite(ins_era5) & np.isfinite(gnss_los)
    if mm.sum() > 3:
        cc = np.corrcoef(gnss_los[mm], ins_era5[mm])[0,1]
        print(f"corr(GNSS, InSAR_ERA5) after masking = {cc:+.3f}   "
              f"(std InSAR={ins_era5[mm].std():.1f}, std GNSS={gnss_los[mm].std():.1f} mm/yr)")

    sd_e = metrics_single_diff(ins_era5,   gnss_los)
    sd_n = metrics_single_diff(ins_noera5, gnss_los)
    dd_e, dd_en, rows_e = metrics_double_diff(site_lats, site_lons, ins_era5,   gnss_los, PAIR_MAX_KM)
    dd_n, dd_nn, rows_n = metrics_double_diff(site_lats, site_lons, ins_noera5, gnss_los, PAIR_MAX_KM)

    with open(OUT_PAIRS, 'w') as fh:
        fh.write("i,j,dist_km,dd_insar_ERA5,dd_gnss,resid_ERA5,dd_insar_noERA5,resid_noERA5\n")
        de = {(a, b): (ddi, ddg, r) for (a, b, d, ddi, ddg, r) in rows_e}
        for (a, b, d, ddi_n, ddg, r_n) in rows_n:
            ddi_e, _, r_e = de.get((a, b), (np.nan, np.nan, np.nan))
            fh.write(f"{a},{b},{d:.1f},{ddi_e:.3f},{ddg:.3f},{r_e:.3f},{ddi_n:.3f},{r_n:.3f}\n")

    def line(tag, sd, ddr, ddn):
        print(f"  {tag:<8} n={sd['n']:<4d} single-diff RMSE={sd['rmse']:.2f} mm/yr "
              f"bias={sd['bias']:+.2f} slope={sd['slope']:.2f} R2={sd['r2']:.2f} | "
              f"double-diff RMSE={ddr:.2f} mm/yr (pairs<{PAIR_MAX_KM:.0f}km: {ddn})")

    print("\n" + "="*84)
    print("TOKYO: InSAR-vs-GNSS accuracy  (lower RMSE = closer to ground truth)")
    print("="*84)
    line("ERA5",    sd_e, dd_e, dd_en)
    line("no-ERA5", sd_n, dd_n, dd_nn)
    print("-"*84)
    e = dd_e if np.isfinite(dd_e) else sd_e['rmse']
    n = dd_n if np.isfinite(dd_n) else sd_n['rmse']
    metric = "double-difference" if np.isfinite(dd_e) else "single-difference"
    if not (np.isfinite(e) and np.isfinite(n)):
        print("  VERDICT: too few collocated stations to decide.")
    else:
        diff = abs(e - n)
        floor = min(e, n)
        if diff < 0.1 * floor or diff < 1.0:
            print(f"  VERDICT: ERA5 and no-ERA5 are INDISTINGUISHABLE here "
                  f"({metric} RMSE {e:.2f} vs {n:.2f} mm/yr; diff {diff:.2f} < noise floor).")
            print("           -> GNSS cannot adjudicate the ERA5 effect on VELOCITY at this tile/span.")
            print("              Evaluate ERA5 on time-series scatter / interferogram phase STD instead.")
        elif n < e:
            print(f"  VERDICT: no-ERA5 closer ({metric} RMSE {n:.2f} vs {e:.2f} mm/yr, diff {diff:.2f}).")
        else:
            print(f"  VERDICT: ERA5 closer ({metric} RMSE {e:.2f} vs {n:.2f} mm/yr, diff {diff:.2f}).")
    print("="*84)
    print(f"\nWrote: {OUT_STATIONS}\n       {OUT_PAIRS}\n       {CACHE_CSV}")


if __name__ == "__main__":
    main()
