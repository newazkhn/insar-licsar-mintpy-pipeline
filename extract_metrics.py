"""
InSAR Reliability Metrics Extractor - Updated
===============================================
Extracts all benchmark metrics from MintPy outputs for one tile.
Fixes: coherence scaling (0-255 -> 0-1), RMS from valid pixels only.
Uses avgSpatialCoh.h5 for continuous spatial coherence metrics.
"""

import os
import numpy as np
import h5py
import json
from datetime import datetime

# ══════════════════════════════════════════════════════════════════════════════
TILE_NAME  = 'london'
LAT_CENTER = 51.51
LON_CENTER = -0.13
# ══════════════════════════════════════════════════════════════════════════════

results = {
    'tile'       : TILE_NAME,
    'lat'        : LAT_CENTER,
    'lon'        : LON_CENTER,
    'date'       : datetime.now().strftime('%Y-%m-%d'),
}

# ── 1. Coherence from ifgramStack ────────────────────────────────────────────
print('=== 1. Coherence metrics ===')
try:
    with h5py.File('inputs/ifgramStack.h5', 'r') as f:
        coh = f['coherence'][:].astype(np.float32)
        results['n_pairs'] = int(coh.shape[0])

    if coh.max() > 1.5:
        print(f'  Scaling coherence 0-255 -> 0-1')
        coh = coh / 255.0

    coh_flat = coh[coh > 0.001]
    results['coh_median']        = float(np.median(coh_flat))
    results['coh_mean']          = float(np.mean(coh_flat))
    results['coh_std']           = float(np.std(coh_flat))
    results['coh_p25']           = float(np.percentile(coh_flat, 25))
    results['coh_p75']           = float(np.percentile(coh_flat, 75))
    results['coh_frac_above_06'] = float(np.mean(coh_flat > 0.6))
    results['coh_frac_above_03'] = float(np.mean(coh_flat > 0.3))

    print(f'  Median coherence     : {results["coh_median"]:.3f}')
    print(f'  Mean coherence       : {results["coh_mean"]:.3f}')
    print(f'  Fraction > 0.6       : {results["coh_frac_above_06"]:.3f}')
    print(f'  Fraction > 0.3       : {results["coh_frac_above_03"]:.3f}')
    print(f'  Number of pairs      : {results["n_pairs"]}')
except Exception as e:
    print(f'  ERROR: {e}')
    results['coh_median'] = np.nan

# ── 2. Average Spatial Coherence (continuous, from avgSpatialCoh.h5) ─────────
print()
print('=== 2. Average Spatial Coherence ===')

if not os.path.exists('avgSpatialCoh.h5'):
    print('  avgSpatialCoh.h5 not found, generating...')
    os.system('temporal_average.py inputs/ifgramStack.h5 -d coherence -o avgSpatialCoh.h5')

try:
    with h5py.File('avgSpatialCoh.h5', 'r') as f:
        key = list(f.keys())[0]
        avg_coh = f[key][:].astype(np.float32)

    avg_valid = avg_coh[(avg_coh > 0.001)]
    results['temp_coh_median']   = float(np.median(avg_valid))
    results['temp_coh_mean']     = float(np.mean(avg_valid))
    results['temp_coh_std']      = float(np.std(avg_valid))
    results['frac_high_tc_07']   = float(np.mean(avg_valid > 0.7))
    results['frac_high_tc_05']   = float(np.mean(avg_valid > 0.5))
    results['n_reliable_pixels'] = int(np.sum(avg_coh > 0.3))

    print(f'  Median avg spatial coh : {results["temp_coh_median"]:.3f}')
    print(f'  Fraction > 0.7         : {results["frac_high_tc_07"]:.3f}')
    print(f'  Fraction > 0.5         : {results["frac_high_tc_05"]:.3f}')
    print(f'  Reliable pixels (>0.3) : {results["n_reliable_pixels"]:,}')
except Exception as e:
    print(f'  ERROR: {e}')
    results['temp_coh_median'] = np.nan

# ── 3. Velocity ───────────────────────────────────────────────────────────────
print()
print('=== 3. Velocity metrics ===')
try:
    with h5py.File('velocity.h5', 'r') as f:
        vel = f['velocity'][:].astype(np.float32)
        has_std = 'velocityStd' in f
        if has_std:
            vstd = f['velocityStd'][:].astype(np.float32)

    vel_mm = vel * 1000.0
    vel_mm[vel_mm == 0] = np.nan
    vel_valid = vel_mm[np.isfinite(vel_mm)]

    if len(vel_valid) > 0:
        results['vel_median_mm'] = float(np.median(vel_valid))
        results['vel_mean_mm']   = float(np.mean(vel_valid))
        results['vel_std_mm']    = float(np.std(vel_valid))
        results['vel_range_mm']  = float(np.nanmax(vel_mm) - np.nanmin(vel_mm))
        results['n_vel_pixels']  = int(len(vel_valid))
        print(f'  Median velocity      : {results["vel_median_mm"]:.2f} mm/yr')
        print(f'  Velocity std         : {results["vel_std_mm"]:.2f} mm/yr')
        print(f'  Valid pixels         : {results["n_vel_pixels"]:,}')
    else:
        results['vel_median_mm'] = np.nan
        print('  No valid velocity pixels')

    if has_std:
        vstd_mm = vstd * 1000.0
        vstd_mm[vstd_mm == 0] = np.nan
        vstd_valid = vstd_mm[np.isfinite(vstd_mm)]
        if len(vstd_valid) > 0:
            results['vel_unc_median_mm'] = float(np.median(vstd_valid))
            results['vel_unc_mean_mm']   = float(np.mean(vstd_valid))
            print(f'  Median uncertainty   : {results["vel_unc_median_mm"]:.2f} mm/yr')
        else:
            results['vel_unc_median_mm'] = np.nan
    else:
        results['vel_unc_median_mm'] = np.nan

except Exception as e:
    print(f'  ERROR: {e}')
    results['vel_median_mm'] = np.nan

# ── 4. Time-series residual RMS ───────────────────────────────────────────────
print()
print('=== 4. Time-series residual RMS ===')

ts_candidates = [
    'timeseries_ramp_demErr.h5',
    'timeseries_ramp.h5',
    'timeseries_demErr.h5',
    'timeseries.h5',
]
ts_path = None
for candidate in ts_candidates:
    if os.path.exists(candidate):
        ts_path = candidate
        print(f'  Using timeseries file: {ts_path}')
        break

if ts_path is None:
    print('  ERROR: No timeseries .h5 file found')
    results['ts_rms_median_mm'] = np.nan
else:
    try:
        with h5py.File(ts_path, 'r') as f:
            ts    = f['timeseries'][:].astype(np.float32)
            dates = [d.decode() for d in f['date'][:]]

        results['n_dates']    = len(dates)
        results['date_start'] = dates[0]
        results['date_end']   = dates[-1]
        print(f'  Dates: {dates[0]} to {dates[-1]} ({len(dates)} epochs)')

        ts_mm = ts * 1000.0
        nD, nL, nW = ts_mm.shape
        ts_flat = ts_mm.reshape(nD, -1)
        valid = np.sum(np.abs(ts_flat) > 0.001, axis=0) > (nD * 0.5)
        print(f'  Valid pixels: {valid.sum():,}')

        if valid.sum() > 10:
            from datetime import datetime as dt
            t = np.array([(dt.strptime(d,'%Y%m%d') - dt.strptime(dates[0],'%Y%m%d')).days
                          for d in dates], dtype=np.float32) / 365.25
            G = np.column_stack([np.ones(len(t)), t])
            ts_v = ts_flat[:, valid]
            m, _, _, _ = np.linalg.lstsq(G, ts_v, rcond=None)
            residuals = ts_v - G @ m
            rms_per_pixel = np.sqrt(np.mean(residuals**2, axis=0))
            results['ts_rms_median_mm'] = float(np.median(rms_per_pixel))
            results['ts_rms_mean_mm']   = float(np.mean(rms_per_pixel))
            results['ts_rms_std_mm']    = float(np.std(rms_per_pixel))
            print(f'  Median residual RMS  : {results["ts_rms_median_mm"]:.2f} mm')
        else:
            results['ts_rms_median_mm'] = np.nan
            print('  Not enough valid pixels for RMS')

    except Exception as e:
        print(f'  ERROR: {e}')
        results['ts_rms_median_mm'] = np.nan

# ── 5. Save ───────────────────────────────────────────────────────────────────
print()
print('=== 5. Saving results ===')

def clean(d):
    return {k: (None if isinstance(v, float) and np.isnan(v) else v)
            for k, v in d.items()}

json_out = f'{TILE_NAME}_metrics.json'
with open(json_out, 'w') as f:
    json.dump(clean(results), f, indent=2)
print(f'  Saved: {json_out}')

csv_out = f'{TILE_NAME}_metrics.csv'
keys = list(results.keys())
with open(csv_out, 'w') as f:
    f.write(','.join(keys) + '\n')
    f.write(','.join(str(results[k]) for k in keys) + '\n')
print(f'  Saved: {csv_out}')

print()
print('=' * 55)
print(f'SUMMARY: {TILE_NAME}')
print('=' * 55)
for k, v in results.items():
    if k not in ['tile','lat','lon','date','date_start','date_end']:
        print(f'  {k:<28} : {v}')
