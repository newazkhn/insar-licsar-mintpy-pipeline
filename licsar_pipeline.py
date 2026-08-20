"""
LiCSAR Automated Download + MintPy Processing Pipeline
=======================================================
Automatically downloads interferograms from JASMIN and runs
the full MintPy processing pipeline for a given frame ID.

Usage:
    python licsar_pipeline.py --frame 164D_04478_131313 --tile gobi --start 20201201 --end 20211231
    python licsar_pipeline.py --frame 114A_06590_131313 --tile dhaka

Requirements:
    pip install requests beautifulsoup4 tqdm
"""

import os
import re
import sys
import time
import argparse
import requests
import subprocess
from pathlib import Path
from bs4 import BeautifulSoup
from tqdm import tqdm
from datetime import datetime, timedelta

# ══════════════════════════════════════════════════════════════════════════════
# CONFIGURATION
# ══════════════════════════════════════════════════════════════════════════════

BASE_URL_LIST = "https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products"
BASE_URL_DOWN = "https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products.public"
DATE_START   = "20190101"
DATE_END     = "20241231"
MAX_IFG      = 200
MIN_SIZE_KB  = 0.0
BASE_DIR     = r"C:\Users\mahmu\insar\data"
SCRIPTS_DIR  = r"C:\Users\mahmu\insar\data\london"

TILE_COORDS = {
    'tokyo'      : (35.68,  139.69),
    'newyork'    : (40.71,  -74.01),
    'london'     : (51.52,   -0.10),
    'sahara'     : (30.00,    2.70),
    'atacama'    : (-23.5,  -68.50),
    'melbourne'  : (-37.8,  144.90),
    'dhaka'      : (23.80,   90.40),
    'gobi'       : (45.20,  109.00),
    'singapore'  : ( 1.29,  103.85),
    'amazon'     : (-3.10,  -60.02),
    'congo'      : ( 0.00,   15.30),
    'borneo'     : ( 3.00,  114.90),
    'sumatra'    : ( 0.50,  101.45),
    'himalaya'   : (27.98,   86.92),
    'tibet'      : (31.00,   88.00),
    'swissalps'  : (46.58,    8.00),
    'andes'      : (-32.65, -70.01),
    'iceland'    : (64.66,  -16.75),
    'netherlands': (52.00,    4.30),
    'namib'      : (-23.00,  15.00),
    'eastafrica' : (-3.00, 36.00),
    'taiwan' : (24.00, 121.00),
    'iran' : (33.00, 48.00),
    'germany' : (51.00, 10.50),
    'erfurt' : (51.00, 11.00),
    'himalaya' : (27.98, 86.92),
    'iceland' : (64.11, -18.90),
    'tianshan' : (42.17, 82.14),
    'mexico'  : (19.80, -102.65),
    'istanbul' : (40.69, 27.26),
    'saudi' : (28.00, 37.00),
    'syria' : (35.00, 38.00),
}

# ══════════════════════════════════════════════════════════════════════════════

def get_track(frame_id):
    track = frame_id.split('_')[0].rstrip('AD')
    return str(int(track))

def get_orbit(frame_id):
    part = frame_id.split('_')[0]
    if 'A' in part:
        return 'ASCENDING'
    return 'DESCENDING'

def list_remote_files(url):
    """List file/folder names at a URL."""
    try:
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, 'html.parser')
        links = []
        for a in soup.find_all('a', href=True):
            href = a['href']
            if href not in ('./', '../', '/'):
                links.append(href.rstrip('/'))
        return links
    except Exception as e:
        print(f"  ERROR listing {url}: {e}")
        return []

def list_remote_files_with_sizes(url):
    """List file/folder names with sizes at a URL. Returns list of (name, size_str)."""
    try:
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, 'html.parser')
        results = []
        for row in soup.find_all('tr'):
            cols = row.find_all('td')
            if len(cols) >= 4:
                link = cols[1].find('a') if len(cols) > 1 else None
                size_text = cols[3].get_text(strip=True) if len(cols) > 3 else ''
                if link and link.get('href') not in ('./', '../', '/'):
                    name = link['href'].rstrip('/')
                    results.append((name, size_text))
        return results
    except Exception as e:
        print(f"  ERROR listing {url}: {e}")
        return []

def parse_size_kb(size_str):
    """Parse size string like '4.0K', '2.2K' into KB float."""
    try:
        size_str = size_str.strip()
        if size_str.endswith('K'):
            return float(size_str[:-1])
        elif size_str.endswith('M'):
            return float(size_str[:-1]) * 1024
        elif size_str == '-':
            return 0
        else:
            return float(size_str) / 1024
    except:
        return 0

def filter_ifg_pairs(pairs_with_sizes, start, end, min_size_kb=0.0):
    """Filter pairs by date range, temporal baseline, and folder size."""
    filtered = []
    skipped_size = 0
    skipped_date = 0
    skipped_baseline = 0

    for pair, size_str in pairs_with_sizes:
        if '_' not in pair:
            continue
        parts = pair.split('_')
        if len(parts) != 2:
            continue

        # Skip small folders — no real tif files
        size_kb = parse_size_kb(size_str)
        if size_kb < min_size_kb:
            skipped_size += 1
            continue

        try:
            d1 = datetime.strptime(parts[0], '%Y%m%d')
            d2 = datetime.strptime(parts[1], '%Y%m%d')
            ds = datetime.strptime(start, '%Y%m%d')
            de = datetime.strptime(end, '%Y%m%d')

            if not (ds <= d1 and d2 <= de):
                skipped_date += 1
                continue

            if (d2 - d1).days > 96:
                skipped_baseline += 1
                continue

            filtered.append(pair)
        except:
            pass

    print(f"  Skipped (no data/small folder) : {skipped_size}")
    print(f"  Skipped (outside date range)   : {skipped_date}")
    print(f"  Skipped (baseline > 96 days)   : {skipped_baseline}")
    return sorted(filtered)

def download_file(url, dest_path, retries=3):
    """Download a single file with progress bar. Returns False immediately on 403."""
    for attempt in range(retries):
        try:
            r = requests.get(url, stream=True, timeout=60)
            # 403 = access forbidden, no point retrying
            if r.status_code == 403:
                return False
            r.raise_for_status()
            total = int(r.headers.get('content-length', 0))
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            with open(dest_path, 'wb') as f, tqdm(
                total=total, unit='B', unit_scale=True,
                desc=dest_path.name, leave=False
            ) as pbar:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
                    pbar.update(len(chunk))
            return True
        except Exception as e:
            if '403' in str(e):
                return False
            print(f"  Attempt {attempt+1} failed: {e}")
            time.sleep(5)
    return False

def download_ifgs(frame_id, tile_dir, max_ifg, date_start, date_end, min_size_kb=0.0):
    """Download interferogram files from JASMIN."""
    track = get_track(frame_id)
    ifg_list_url = f"{BASE_URL_LIST}/{track}/{frame_id}/interferograms"
    ifg_down_url = f"{BASE_URL_DOWN}/{track}/{frame_id}/interferograms"

    print(f"\n{'='*60}")
    print(f"Listing IFGs from : {ifg_list_url}")
    print(f"Downloading from  : {ifg_down_url}")
    print(f"Date range: {date_start} to {date_end}")

    print("  Fetching folder listing...")
    all_pairs_with_sizes = list_remote_files_with_sizes(ifg_list_url)
    print(f"  Total folders found: {len(all_pairs_with_sizes)}")

    pairs = filter_ifg_pairs(all_pairs_with_sizes, date_start, date_end, min_size_kb)
    print(f"  Valid pairs (with data, in date range): {len(pairs)}")

    if len(pairs) == 0:
        print("  ERROR: No valid pairs found!")
        print("  Try adjusting --start and --end dates, or check the frame on JASMIN.")
        return False

    if len(pairs) > max_ifg:
        pairs = pairs[:max_ifg]
        print(f"  Limiting to {max_ifg} pairs")

    ifg_dir = tile_dir / 'IFG'
    success = 0
    fail = 0

    for i, pair in enumerate(pairs):
        pair_dir = ifg_dir / pair
        pair_dir.mkdir(parents=True, exist_ok=True)

        print(f"  [{i+1}/{len(pairs)}] {pair}")

        for ext in ['.geo.unw.tif', '.geo.cc.tif']:
            filename = f"{pair}{ext}"
            file_url = f"{ifg_down_url}/{pair}/{filename}"
            dest = pair_dir / filename

            if dest.exists() and dest.stat().st_size > 10000:
                success += 1
                continue

            if download_file(file_url, dest):
                success += 1
            else:
                fail += 1
                print(f"    FAILED: {filename}")

    print(f"\n  Downloaded: {success} files, Failed: {fail} files")
    return success > 0

def download_geoc(frame_id, tile_dir):
    """Download geometry files from JASMIN metadata/ folder."""
    track = get_track(frame_id)
    metadata_list_url = f"{BASE_URL_LIST}/{track}/{frame_id}/metadata"
    metadata_down_url = f"{BASE_URL_DOWN}/{track}/{frame_id}/metadata"

    print(f"\nDownloading GEOC from: {metadata_down_url}")

    geoc_dir = tile_dir / 'GEOC'
    geoc_dir.mkdir(parents=True, exist_ok=True)

    all_files = list_remote_files(metadata_list_url)
    print(f"  Found {len(all_files)} files in metadata/")

    required = [
        f"{frame_id}.geo.hgt.tif",
        f"{frame_id}.geo.E.tif",
        f"{frame_id}.geo.N.tif",
        f"{frame_id}.geo.U.tif",
        f"{frame_id}.geo.vlos_eur.tif",
    ]

    for filename in required:
        dest = geoc_dir / filename

        if dest.exists() and dest.stat().st_size > 10000:
            print(f"  Already exists: {filename}")
            continue

        file_url = f"{metadata_down_url}/{filename}"
        print(f"  Downloading: {filename}")
        if not download_file(file_url, dest):
            print(f"  FAILED: {filename}")

    print("  GEOC download complete")

def copy_scripts(tile_dir, scripts_dir):
    """Copy processing scripts to tile directory."""
    import shutil
    scripts = [
        'make_incangle.py',
        'load_licsar.py',
        'smallbaselineApp.cfg',
        'extract_metrics.py',
        'check_empty.py',
        'patch_timefunc.py',
        'save_outputs.py',
    ]
    scripts_path = Path(scripts_dir)
    for script in scripts:
        src = scripts_path / script
        dst = tile_dir / script
        if src.exists() and not dst.exists():
            shutil.copy(src, dst)
            print(f"  Copied: {script}")

def update_scripts(tile_dir, tile_name, lat, lon, orbit):
    """Update tile-specific settings in scripts."""

    load_path = tile_dir / 'load_licsar.py'
    if load_path.exists():
        content = load_path.read_text(encoding='utf-8')
        content = re.sub(r"ORBIT_DIR\s*=\s*['\"].*?['\"]", f"ORBIT_DIR = '{orbit}'", content)
        load_path.write_text(content, encoding='utf-8')
        print(f"  Updated load_licsar.py: ORBIT_DIR = {orbit}")

    metrics_path = tile_dir / 'extract_metrics.py'
    if metrics_path.exists():
        content = metrics_path.read_text(encoding='utf-8')
        content = re.sub(r"TILE_NAME\s*=\s*['\"].*?['\"]", f"TILE_NAME  = '{tile_name}'", content)
        content = re.sub(r"LAT_CENTER\s*=\s*[-\d.]+", f"LAT_CENTER = {lat}", content)
        content = re.sub(r"LON_CENTER\s*=\s*[-\d.]+", f"LON_CENTER = {lon}", content)
        metrics_path.write_text(content, encoding='utf-8')
        print(f"  Updated extract_metrics.py: {tile_name}, {lat}, {lon}")

    save_path = tile_dir / 'save_outputs.py'
    if save_path.exists():
        content = save_path.read_text(encoding='utf-8')
        content = re.sub(r"TILE_NAME\s*=\s*['\"].*?['\"]", f"TILE_NAME = '{tile_name}'", content)
        save_path.write_text(content, encoding='utf-8')
        print(f"  Updated save_outputs.py: {tile_name}")

    cfg_path = tile_dir / 'smallbaselineApp.cfg'
    if cfg_path.exists():
        content = cfg_path.read_text(encoding='utf-8')
        content = re.sub(
            r"mintpy\.reference\.lalo\s*=\s*.*",
            f"mintpy.reference.lalo          = {lat}, {lon}",
            content
        )
        cfg_path.write_text(content, encoding='utf-8')
        print(f"  Updated smallbaselineApp.cfg: reference = {lat}, {lon}")

def run_command(cmd, cwd):
    print(f"\n  Running: {cmd}")
    result = subprocess.run(cmd, shell=True, cwd=cwd)
    return result.returncode == 0

def run_mintpy_pipeline(tile_dir):
    cwd = str(tile_dir)
    print(f"\n{'='*60}")
    print("Running MintPy pipeline...")

    steps = [
        "python make_incangle.py",
        "python load_licsar.py",
        "python check_empty.py",
        "smallbaselineApp.py smallbaselineApp.cfg --start modify_network --end deramp",
        "timeseries2velocity.py timeseries_ramp.h5",
        "temporal_average.py inputs/ifgramStack.h5 -d coherence -o avgSpatialCoh.h5",
        "python extract_metrics.py",
        "python save_outputs.py",
    ]

    for step in steps:
        print(f"\n{'─'*40}")
        run_command(step, cwd)

    print(f"\n{'='*60}")
    print("Pipeline complete!")

def main():
    parser = argparse.ArgumentParser(description='LiCSAR automated download + processing pipeline')
    parser.add_argument('--frame', required=True, help='Frame ID e.g. 164D_04478_131313')
    parser.add_argument('--tile', required=True, help='Tile name e.g. gobi')
    parser.add_argument('--start', default=DATE_START, help='Start date YYYYMMDD')
    parser.add_argument('--end', default=DATE_END, help='End date YYYYMMDD')
    parser.add_argument('--max_ifg', type=int, default=MAX_IFG, help='Max interferograms to download')
    parser.add_argument('--min_size_kb', type=float, default=0.9, help='Min folder size KB (default 3.0 filters empty folders)')
    parser.add_argument('--download_only', action='store_true', help='Download only, skip MintPy')
    parser.add_argument('--process_only', action='store_true', help='Skip download, run MintPy only')
    args = parser.parse_args()

    frame_id = args.frame
    tile_name = args.tile.lower()
    orbit = get_orbit(frame_id)

    if tile_name in TILE_COORDS:
        lat, lon = TILE_COORDS[tile_name]
    else:
        print(f"WARNING: {tile_name} not in TILE_COORDS. Using 0, 0.")
        lat, lon = 0.0, 0.0

    tile_dir = Path(BASE_DIR) / tile_name
    tile_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n{'='*60}")
    print(f"LiCSAR Pipeline")
    print(f"  Frame ID  : {frame_id}")
    print(f"  Tile      : {tile_name}")
    print(f"  Orbit     : {orbit}")
    print(f"  Coords    : {lat}, {lon}")
    print(f"  Date range: {args.start} to {args.end}")
    print(f"  Max IFGs  : {args.max_ifg}")
    print(f"  Min size  : {args.min_size_kb}K")
    print(f"  Directory : {tile_dir}")
    print(f"{'='*60}")

    if not args.process_only:
        download_ifgs(frame_id, tile_dir, args.max_ifg, args.start, args.end, args.min_size_kb)
        download_geoc(frame_id, tile_dir)

    if not args.download_only:
        print(f"\nCopying scripts from: {SCRIPTS_DIR}")
        copy_scripts(tile_dir, SCRIPTS_DIR)
        print(f"\nUpdating scripts for {tile_name}...")
        update_scripts(tile_dir, tile_name, lat, lon, orbit)
        run_mintpy_pipeline(tile_dir)

    print(f"\n✓ Done! Check results in: {tile_dir}")

if __name__ == '__main__':
    main()
