"""
Direct LiCSAR GeoTIFF loader for MintPy.
Computes incidence angle from E, N, U LOS vectors.
Creates ifgramStack.h5 and geometryGeo.h5 directly.
"""

import glob, os, re, time
import numpy as np
import h5py
from osgeo import gdal

# ── configuration ─────────────────────────────────────────────────────────────
UNW_PATTERN = 'IFG/*/*.geo.unw.tif'
COR_PATTERN = 'IFG/*/*.geo.cc.tif'
DEM_FILE    = glob.glob('GEOC/*.geo.hgt.tif')[0]
E_FILE      = glob.glob('GEOC/*.geo.E.tif')[0]
N_FILE      = glob.glob('GEOC/*.geo.N.tif')[0]
U_FILE      = glob.glob('GEOC/*.geo.U.tif')[0]
AZ_FILE     = glob.glob('GEOC/*.geo.vlos_eur.tif')[0] if glob.glob('GEOC/*.geo.vlos_eur.tif') else None
OUT_STACK   = 'inputs/ifgramStack.h5'
OUT_GEOM    = 'inputs/geometryGeo.h5'
ORBIT_DIR   = 'DESCENDING'
# ─────────────────────────────────────────────────────────────────────────────

def get_dates(fpath):
    m = re.search(r'(\d{8})_(\d{8})', os.path.basename(fpath))
    if m:
        return sorted([m.group(1), m.group(2)])
    return None

def get_meta(fpath):
    ds = gdal.Open(fpath, gdal.GA_ReadOnly)
    t  = ds.GetGeoTransform()
    W, N_coord = t[0], t[3]
    E_coord = W + abs(t[1]) * ds.RasterXSize
    S_coord = N_coord - abs(t[5]) * ds.RasterYSize
    meta = {
        'WIDTH'           : ds.RasterXSize,
        'LENGTH'          : ds.RasterYSize,
        'X_FIRST'         : f'{t[0]:.9f}',
        'Y_FIRST'         : f'{t[3]:.9f}',
        'X_STEP'          : f'{abs(t[1]):.9f}',
        'Y_STEP'          : f'{-abs(t[5]):.9f}',
        'X_UNIT'          : 'degrees',
        'Y_UNIT'          : 'degrees',
        'WAVELENGTH'      : '0.05546576',
        'EARTH_RADIUS'    : '6337286.638938101',
        'HEIGHT'          : '693000.0',
        'STARTING_RANGE'  : '800000.0',
        'RANGE_PIXEL_SIZE': str(2.329562 * 19),
        'ALOOKS'          : '7',
        'RLOOKS'          : '19',
        'PLATFORM'        : 'Sen',
        'PROCESSOR'       : 'isce',
        'ORBIT_DIRECTION' : ORBIT_DIR,
        'HEADING'         : '-168' if ORBIT_DIR == 'DESCENDING' else '-12',
        'ANTENNA_SIDE'    : '-1',
        'CENTER_LINE_UTC' : '63960.0',
        'FILE_LENGTH'     : str(ds.RasterYSize),
        'NCORRLOOKS'      : '49.0',
        'LAT_REF1': str(N_coord), 'LAT_REF2': str(N_coord),
        'LAT_REF3': str(S_coord), 'LAT_REF4': str(S_coord),
        'LON_REF1': str(E_coord), 'LON_REF2': str(W),
        'LON_REF3': str(E_coord), 'LON_REF4': str(W),
    }
    ds = None
    return meta

def read_band(fpath, width, length):
    ds   = gdal.Open(fpath, gdal.GA_ReadOnly)
    bnd  = ds.GetRasterBand(1)
    w    = min(ds.RasterXSize, width)
    h    = min(ds.RasterYSize, length)
    data = bnd.ReadAsArray(0, 0, w, h).astype(np.float32)
    if data.shape != (length, width):
        padded = np.zeros((length, width), dtype=np.float32)
        padded[:data.shape[0], :data.shape[1]] = data
        data = padded
    ndv = bnd.GetNoDataValue()
    if ndv is not None:
        data[data == ndv] = 0
    ds = None
    return data

# ── gather files ──────────────────────────────────────────────────────────────
unw_files = sorted(glob.glob(UNW_PATTERN))
cor_files = sorted(glob.glob(COR_PATTERN))
print(f'Found {len(unw_files)} unw, {len(cor_files)} cor files')

pairs = []
for uf in unw_files:
    dates = get_dates(uf)
    if dates:
        cf = uf.replace('.geo.unw.tif', '.geo.cc.tif')
        if os.path.exists(cf):
            pairs.append((dates[0], dates[1], uf, cf))
pairs.sort()
print(f'Valid pairs: {len(pairs)}')

meta   = get_meta(pairs[0][2])
width  = int(meta['WIDTH'])
length = int(meta['LENGTH'])
nPairs = len(pairs)
print(f'Grid: {width} x {length}, pairs: {nPairs}')

# ── write ifgramStack.h5 ──────────────────────────────────────────────────────
os.makedirs('inputs', exist_ok=True)
print(f'\nWriting {OUT_STACK} ...')
with h5py.File(OUT_STACK, 'w') as f:
    for k, v in meta.items():
        f.attrs[k] = v
    f.attrs['FILE_TYPE'] = 'ifgramStack'

    f.create_dataset('date',             shape=(nPairs, 2),              dtype='S8')
    f.create_dataset('dropIfgram',       shape=(nPairs,),                dtype=np.bool_)
    f.create_dataset('bperp',            shape=(nPairs,),                dtype=np.float32)
    f.create_dataset('unwrapPhase',      shape=(nPairs, length, width),  dtype=np.float32)
    f.create_dataset('coherence',        shape=(nPairs, length, width),  dtype=np.float32)
    f.create_dataset('connectComponent', shape=(nPairs, length, width),  dtype=np.int16)

    for ii, (d1, d2, uf, cf) in enumerate(pairs):
        print(f'  [{ii+1:3d}/{nPairs}] {d1}_{d2}')
        f['date'][ii, 0]      = d1.encode()
        f['date'][ii, 1]      = d2.encode()
        f['dropIfgram'][ii]   = True
        f['bperp'][ii]        = 0.0
        unw = read_band(uf, width, length)
        # Do NOT flip sign - LiCSAR convention matches MintPy
        f['unwrapPhase'][ii]      = unw
        coh = read_band(cf, width, length)
        # LiCSAR coherence is stored as 0-255, scale to 0-1
        if coh.max() > 1.5:
            coh = coh / 255.0
        f['coherence'][ii]        = coh
        f['connectComponent'][ii] = 0

    for ds in ['unwrapPhase', 'coherence', 'connectComponent']:
        f[ds].attrs['MODIFICATION_TIME'] = str(time.time())

print(f'Done: {OUT_STACK}')

# ── write geometryGeo.h5 ──────────────────────────────────────────────────────
print(f'\nWriting {OUT_GEOM} ...')
with h5py.File(OUT_GEOM, 'w') as f:
    for k, v in meta.items():
        f.attrs[k] = v
    f.attrs['FILE_TYPE'] = 'geometry'

    f.create_dataset('height',             shape=(length, width), dtype=np.float32)
    f.create_dataset('incidenceAngle',     shape=(length, width), dtype=np.float32)
    f.create_dataset('slantRangeDistance', shape=(length, width), dtype=np.float32)
    f.create_dataset('azimuthAngle',       shape=(length, width), dtype=np.float32)

    print('  Reading DEM ...')
    dem = read_band(DEM_FILE, width, length)
    dem[dem == 0] = np.nan
    f['height'][:] = dem

    print('  Computing incidence angle from E, N, U ...')
    E = read_band(E_FILE, width, length)
    N = read_band(N_FILE, width, length)
    U = read_band(U_FILE, width, length)

    # Incidence angle = angle from vertical = arccos(|U| / |LOS|)
    los_mag = np.sqrt(E**2 + N**2 + U**2)
    los_mag[los_mag == 0] = np.nan
    inc = np.degrees(np.arccos(np.abs(U) / los_mag)).astype(np.float32)
    inc[~np.isfinite(inc)] = np.nan
    f['incidenceAngle'][:] = inc
    print(f'  Incidence angle range: {np.nanmin(inc):.1f} - {np.nanmax(inc):.1f} degrees')

    f['slantRangeDistance'][:] = float(meta['STARTING_RANGE'])

    if AZ_FILE:
        print('  Reading azimuth angle ...')
        az = read_band(AZ_FILE, width, length)
        az[az == 0] = np.nan
        az -= 90
        f['azimuthAngle'][:] = az

print(f'Done: {OUT_GEOM}')

print(f'\n=== Complete! Loaded {nPairs} interferograms ===')
print('Now run:')
print('  smallbaselineApp.py smallbaselineApp.cfg')
