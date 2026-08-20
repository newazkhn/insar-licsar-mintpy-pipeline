import glob
import numpy as np
from osgeo import gdal

# Find files
e_file = glob.glob('GEOC/*.geo.E.tif')[0]
n_file = glob.glob('GEOC/*.geo.N.tif')[0]
u_file = glob.glob('GEOC/*.geo.U.tif')[0]
out_file = 'GEOC/incAngle.tif'

print(f'E file: {e_file}')
print(f'N file: {n_file}')
print(f'U file: {u_file}')

# Read E, N, U
def read(f):
    ds = gdal.Open(f)
    return ds.GetRasterBand(1).ReadAsArray().astype(np.float32), ds

E_data, ds = read(e_file)
N_data, _  = read(n_file)
U_data, _  = read(u_file)

# Compute incidence angle = arccos(|U| / magnitude)
mag = np.sqrt(E_data**2 + N_data**2 + U_data**2)
mag[mag == 0] = np.nan
inc = np.degrees(np.arccos(np.abs(U_data) / mag)).astype(np.float32)

# Write as GeoTIFF
driver = gdal.GetDriverByName('GTiff')
out_ds = driver.Create(out_file, ds.RasterXSize, ds.RasterYSize, 1, gdal.GDT_Float32)
out_ds.SetGeoTransform(ds.GetGeoTransform())
out_ds.SetProjection(ds.GetProjection())
out_ds.GetRasterBand(1).WriteArray(inc)
out_ds.FlushCache()
out_ds = None

print(f'Created: {out_file}')
print(f'Incidence angle range: {np.nanmin(inc):.1f} - {np.nanmax(inc):.1f} degrees')
print()
print('Now run:')
print('  smallbaselineApp.py smallbaselineApp.cfg')
