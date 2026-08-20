"""
Save all figures and data for paper.
Usage: python save_outputs.py
Update TILE_NAME before running.
"""

import os
import shutil

# ══════════════════════════════════════════════════════
TILE_NAME = 'saudi'
# ══════════════════════════════════════════════════════

print(f'Saving outputs for: {TILE_NAME}')

# Save velocity map
os.system(f'view.py velocity.h5 --save --nodisplay --outfile {TILE_NAME}_velocity.png')

# Save average spatial coherence map
os.system(f'view.py avgSpatialCoh.h5 --save --nodisplay --outfile {TILE_NAME}_avgCoh.png')

# Save temporal coherence map
os.system(f'view.py temporalCoherence.h5 --save --nodisplay --outfile {TILE_NAME}_tempCoh.png')

# Save timeseries (use whichever exists)
for ts_file in ['timeseries_ramp.h5', 'timeseries.h5']:
    if os.path.exists(ts_file):
        os.system(f'view.py {ts_file} --save --nodisplay --outfile {TILE_NAME}_timeseries.png')
        break

# Save network plot
os.system('plot_network.py inputs/ifgramStack.h5 --nodisplay --save')
if os.path.exists('network.pdf'):
    os.rename('network.pdf', f'{TILE_NAME}_network.pdf')

# Copy cfg
if os.path.exists('smallbaselineApp.cfg'):
    shutil.copy('smallbaselineApp.cfg', f'{TILE_NAME}_smallbaselineApp.cfg')

print(f'Done! All outputs saved for {TILE_NAME}')
